# Reproduction & Diagnostic Cookbook (Reference)

> **[Hardware / Hobbyist Track]**
> This cookbook gives sanitized, reproducible commands for building, testing, and diagnosing the dual-SoC OpenWrt + Asterisk + Modem telephony stack. All hostnames, IPs (`192.0.2.x`), and phone numbers (`0771234567`, `+1-555-0100`) are documentation placeholders.

---

## Phase A — Host Verification & Sanitizer Gate (Laptop)

Before cross-compiling anything for target hardware, run the full host test suite under AddressSanitizer (`ASan`) and UndefinedBehaviorSanitizer (`UBSan`):

```bash
# Compile and run pure-core unit tests + PTY / fake-audio harnesses
make -C /path/to/repo/trunk test
```

Key compiler flags enforced on every C target:
```text
-std=gnu11 -Wall -Wextra -Werror -O1 -g \
-fsanitize=address,undefined -fno-sanitize-recover=undefined
```

---

## Phase B — Cross-Compiling for Both SoCs

### 1. Modem Audio Daemon (`armv7l`, Linux 4.4, Static `glibc`)
Because modern host GCC defaults to 64-bit `time_t` (`_TIME_BITS=64`), which breaks 32-bit `ioctl()` struct sizes on Linux 4.4, explicitly undefine both 64-bit macros:

```bash
arm-linux-gnueabihf-gcc -std=gnu11 -Wall -Wextra -Werror -Os -s -static \
    -U_TIME_BITS -U_FILE_OFFSET_BITS \
    -o modemaudio modemaudio.c dtmf.c tinyalsa/pcm.c tinyalsa/mixer.c -lm

# Verify ELF architecture and static linkage
file modemaudio
# Expected: ELF 32-bit LSB executable, ARM, EABI5 version 1 (GNU/Linux), statically linked
```

### 2. Router Daemons (`mipsel_24kc`, OpenWrt 25.12+, `musl`)
Build the OpenWrt `.apk` package inside the OpenWrt SDK:

```bash
# Inside /path/to/openwrt-sdk-ramips-mt7621
make package/mobiletrunk/compile V=s
```

---

## Phase C — Network & Firewall Validation (OpenWrt)

Always dry-run and syntax-check before reloading live router services:

```sh
# 1. Verify there are no uncommitted UCI edits before automated provisioning
uci changes

# 2. Validate nftables firewall4 syntax without applying
fw4 check

# 3. Validate nginx reverse-proxy syntax (if used for LuCI)
nginx -t

# 4. Inspect active routing table metrics (Fibre metric 10 vs. LTE metric 20)
ip route show default

# 5. Inspect reverse-path filtering (must be 2 = loose for dual-WAN)
sysctl net.ipv4.conf.all.rp_filter

# 6. Check conntrack count during failover/failback
wc -l /proc/net/nf_conntrack
```

---

## Phase D — Live Telephony & Modem Diagnostics

### 1. Check Modem USB Enumeration & Serial Ports (Router)
```sh
# Confirm all 5 ttyUSB ports and CDC-NCM usb0 are present
ls -l /dev/ttyUSB* /sys/class/net/usb0

# Check which process holds each serial port (avoid contention!)
for p in /proc/[0-9]*/fd/*; do
    t=$(readlink "$p" 2>/dev/null)
    case "$t" in /dev/ttyUSB*) echo "$p -> $t" ;; esac
done
```

### 2. Check Modem ALSA Identity & SIPC Ring Health (via `adb shell`)
```sh
# Verify which card index currently owns "saudiolte" (may be card2 or card3!)
for c in /proc/asound/card[0-7]/id; do
    [ -f "$c" ] && printf '%s: %s\n' "$c" "$(cat "$c")"
done

# Inspect SIPC sblock free slot pools (5-10 and 5-12 must show txpool_count: 4 when idle)
cat /sys/kernel/debug/sipc/sblock | grep -E 'sblock 5-1[02]'
```

### 3. Check Asterisk ARI, PJSIP & AudioSocket Health (Router)
```sh
# Verify Asterisk is running and ARI WebSocket is registered
asterisk -rx "ari show apps"
asterisk -rx "pjsip show endpoints"
asterisk -rx "module show like audiosocket"

# Verify PJSIP has free module slots if enabling HEP/sngrep
asterisk -rx "module show like pjsip"
```

### 4. Safe Dry-Run Testing (No Live Emergency or Toll Calls!)
```sh
# Create a root-owned dry-run flag (never use a world-writable /tmp file owned by another user)
touch /tmp/mobiletrunk-dryrun

# Watch sanitized daemon logs
# (logread keeps only the last -e filter, so filter with grep instead)
logread -f | grep -E 'mobiled|trunkd'
```

---

## Phase E — Recovery Checklist

| Symptom | First Diagnostic Command | Fix |
| :--- | :--- | :--- |
| Modem audio silent after reboot | `cat /proc/asound/card*/id` | Ensure daemon resolves `"saudiolte"` by ID, not hardcoded index `2` |
| `sblock 5-12` `txpool_count: 0` | `cat /sys/kernel/debug/sipc/sblock` | Reboot modem (`adb reboot`); verify teardown stops PCM before pacing mixer writes |
| `ENOTTY` / `EINVAL` on ALSA `ioctl` | `arm-linux-gnueabihf-readelf -A modemaudio` | Recompile with `-U_TIME_BITS -U_FILE_OFFSET_BITS` |
| SIP phones vanish after LuCI edit | `ls -l /etc/asterisk/pjsip_accounts.conf` | Fix `umask 077` fallout: `chgrp asterisk && chmod 0640` |
| `smsd` stops working after modem reboot | Check `/proc/<pid>/fd/*` for `(deleted)` `ttyUSB4` | Restart `smsd` after USB re-enumeration settles |

---

## Phase F — Reading Logs (Read-Only)

Nothing here changes a setting. **Logs hold private data** (phone numbers, and the keys that callers press, which may be PINs): keep recordings out of Git and delete them afterwards.

### 1. The Router's System Log
```sh
# The last lines, and only the two phone programs (-e keeps just one filter, so use grep)
logread | tail -n 20
logread | grep -E 'mobiled|trunkd' | tail -n 40

# One minute only: put the time of your call here
logread | grep ' 10:11:'
```
`logread` shows a buffer in memory. It's empty after a restart, and old lines drop out. If `uci get system.@system[0].log_file` prints a path, the log is kept in that file as well (and the previous one in the same name with `.old`).

### 2. The Radio Chip's Log During a Call (Your Own Modem Only)
```sh
# On the router: read for 10 seconds while a test call is running.
# This modem's old BusyBox wants "timeout -t 10". Newer ones want "timeout 10".
adb shell "timeout -t 10 cat /dev/slog_lte" > /tmp/chip.raw
```
At about 2 MB/s that makes a 20 MB file. Check first that `/tmp` has room (`df -h /tmp`), because it's in the router's memory.

`adb shell` turns each `\n` into `\r\n`. Undo that before you read the records:
```bash
python3 -c "import sys; d=open(sys.argv[1],'rb').read(); open(sys.argv[2],'wb').write(d.replace(b'\r\n', b'\n'))" chip.raw chip.bin
```
Then try your [Lab 05](../labs/lab-05-chip-log-detective/README.md) program on `chip.bin`. Two things to know:
- The lab's program has been tested on synthetic logs and on real key *lines*, not on a complete real recording.
- `QUIET_TICKS = 200` fits the made-up speed of the synthetic log. Measure how fast your chip's counter runs, and change it.

### 3. Does a Counter Show Losses?
Before you trust a counter, make it fail: pause the reader for a second during a call, and see whether a gap appears. In this chip's log, the counter of kind `9c` shows gaps and the counter of kind `9d` never does.

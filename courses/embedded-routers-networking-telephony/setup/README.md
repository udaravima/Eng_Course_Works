# Environment Setup — Embedded Linux Routers, Networking & Real-Time Telephony

All six hands-on labs and the capstone project run cleanly on a standard **Linux, macOS, or Windows (WSL2)** laptop—no router or SIM card is required for the core track.

---

## 1. Required Tools (Undergraduate Core Track)

| Tool | Minimum Version | Why We Need It |
| :--- | :--- | :--- |
| **Python 3** | `3.9+` | Labs 01, 05 and 06, binary fixture generation, and mock protocols. **Labs 05 and 06 need nothing else.** |
| **GCC or Clang** | GCC `11+` / Clang `14+` | Compiling C labs (`-std=gnu11 -Wall -Wextra -Werror`) with AddressSanitizer & UBSan |
| **GNU Make** | `4.0+` | Running automated build and sanitizer test targets |

### Installing on Ubuntu / Debian / WSL2
```bash
sudo apt update
sudo apt install -y build-essential python3 make
```

### Installing on macOS
```bash
xcode-select --install
brew install python3
```
*(Note: On Apple Silicon / macOS, `clang` supports `-fsanitize=address,undefined` out of the box.)*

---

## 2. One-Line Verification Command

Run this command in your terminal to confirm your compiler, sanitizers, and Python 3 are ready:

```bash
python3 -c 'import sys; assert sys.version_info >= (3, 9), sys.version; print("Python OK:", sys.version.split()[0])' && \
printf '#include <stdio.h>\nint main(void){puts("C + Sanitizers OK");return 0;}\n' | \
cc -x c - -std=gnu11 -Wall -Wextra -Werror -fsanitize=address,undefined -o /tmp/ecw_check && \
/tmp/ecw_check && rm -f /tmp/ecw_check
```

**Expected output:**
```text
Python OK: 3.12.3
C + Sanitizers OK
```

If `cc` complains about `libasan` missing on Linux, install `libasan8` (or `gcc` matching your distro's default version).

---

## 3. Optional Tools (Hardware / Hobbyist & Reproduction Track)

> **[Hardware / Hobbyist Track]**
> You only need these if you want to cross-compile binaries for a real OpenWrt router (`mipsel_24kc`) or an ARMv7l embedded Linux modem (`armv7l`), or experiment with virtual Linux audio/network interfaces on your own machine.

| Optional Tool | Purpose | Install Hint (Debian/Ubuntu) |
| :--- | :--- | :--- |
| `gcc-arm-linux-gnueabihf` | Static cross-compile for 32-bit ARMv7l Linux (`-static -U_TIME_BITS`) | `sudo apt install -y gcc-arm-linux-gnueabihf` |
| `OpenWrt SDK` | Build `.apk` / `.ipk` packages for `ramips/mt7621` routers | Download matching `openwrt-sdk-*` from `downloads.openwrt.org` |
| `adb` (`android-tools-adb`) | USB shell and TCP port forwarding to Linux/Android modems | `sudo apt install -y adb` |
| `asterisk` + `sngrep` | Run a local SIP/ARI PBX on your laptop to test telephony live | `sudo apt install -y asterisk sngrep` |
| `wireshark` | See real key-press packets in a public sample recording ([Reading Plan](../READING_PLAN.md), Session 7) | `sudo apt install -y wireshark` |
| `snd-aloop` (Linux kernel module) | Virtual loopback ALSA sound card on a Linux laptop | `sudo modprobe snd-aloop` |

---

## 4. Real Hardware Options & Safety Guardrails

If you want to practice on real hardware alongside this course, here are safe, affordable options:

| Practice Hardware | Typical Cost | What You Can Practice Safely |
| :--- | :--- | :--- |
| **Any OpenWrt-supported MT7621 router** (e.g., Xiaomi Mi Router 4A Gigabit, TP-Link ER605, ZLT S12 Pro) | \$20–\$60 | Flash partitions (`MTD`), `OverlayFS`, `nftables` zones, SQM/CAKE, `musl` cross-compilation |
| **Raspberry Pi / Orange Pi + USB Sound Card** | \$15–\$45 | Real ALSA `/proc/asound/card*/id` discovery, TinyALSA PCM, Asterisk ARI + AudioSocket |
| **Dual-SoC LTE Router (MT7621 + UNISOC/Qualcomm modem)** | \$40–\$90 | USB gadget multiplexing, AT serial ports, dual-WAN failover, cellular voice bridging |

### Mandatory Safety Guardrails (Real Hardware)
1. **Never place a real emergency call (`112`, `911`, `119`, `999`) during testing.** Always test emergency-routing paths using an explicit dry-run flag or a simulated PTY modem.
2. **Never test toll-fraud or international-call blocking with a live SIM containing real credit.** Use a dry-run mode or a mock AT serial port (`pty`).
3. **Never disable USB gadget services on a cellular modem without checking host `ttyUSB*` enumeration first**—removing an interface can renumber serial ports and cut off LTE management.
4. **Always keep a serial console or backup admin path** before applying firewall or SSH key-only changes to a router, and validate configs (`fw4 check`, `nginx -t`) before reloading.
5. **Respect high voltages on FXS / RJ11 ports:** An active analog phone port generates **48 V DC** idle and **60–90 V RMS AC** when ringing. Do not probe live Tip/Ring pins with unprotected 3.3 V logic analyzers.

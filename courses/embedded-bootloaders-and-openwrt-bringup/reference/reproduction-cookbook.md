# Reproduction Cookbook — Non-Destructive `EN7528` Preservation, Gated XMODEM RAM-Boot & OpenWrt `kexec` Workflow

> **Purpose:** Step-by-step bench procedure for preserving factory partitions, unlocking the `0x5a`-gated XMODEM RAM loader at `0x80080000`, capturing live PCIe/eFuse/GPIO hardware data, and setting up a zero-wear remote SSH + `kexec` kernel test loop.

---

## 1. Prerequisites & Bench Safety Checklist

- [ ] Host environment verified ([setup/README.md](../setup/README.md)) plus `python3-serial` installed for real UART work
- [ ] Full raw SPI-NAND dump taken and verified (see companion course `spi-flash-memory-and-embedded-extraction`)
- [ ] Multimeter continuity & voltage check completed on 3-pin UART header (`J431`):
  - Power **OFF**: verify `GND` pin (`0 Ω` to RF shield) and `~1 kΩ` continuity across the SMD series resistors on both `TX` and `RX` (`middle pin = RX`).
  - Power **ON**: verify idle `TX` sits at **`~3.3 V`** (`never` wire `VCC` from the USB-UART adapter!).

---

## 2. Phase A: Carve & Verify Factory Identity / Calibration Vault

Before sending a single write command to the board, extract all non-OS partitions from your stripped `256 MiB` NAND dump into an **untracked** local vault and verify every mirror and checksum (you will build this exact tool in [Lab 01](../labs/lab-01-partition-carver-and-cal-auditor/README.md)):

```bash
# 1. Carve mtd0, mtd1, mtd6 (extfs + sub-entries), mtd7 (bosa), mtd8/9 (flag), mtd10/11 (ri)
python3 preserve_hw_identity.py --image /path/to/nand_stripped_256m.bin --out /path/to/preserved/

# 2. Verify SHA-256 integrity across all carved files
(cd /path/to/preserved && sha256sum -c SHA256SUMS)
```

**Mandatory Check Before Proceeding:**
- Confirm `mtd8_flag == mtd9_flagback`, `mtd10_ri == mtd11_riback`, and `extfs` primary (`0x000000..0x300000`) `==` backup (`0x300000..0x600000`).
- Inspect `manifest.json`: if `WIFI_2GCAL` and `WIFI_5GCAL` show `non_ff_bytes: 0` (`all_ff: true`), **do not** erase the vendor OS until you capture live radio eFuse/EEPROM data in Phase C!

---

## 3. Phase B: 4-Step Gated XMODEM RAM-Boot Verification (`0x80080000`)

Never jump straight to uploading a multi-kilobyte binary over an untested serial link. Run the 4-step diagnostic ladder (implemented in [Lab 02](../labs/lab-02-gated-xmodem-and-bootloader-sim/README.md)) so every layer is proven independently:

```bash
# Step 1: Passive prompt wait -> 1 clean 'Zx' trigger -> verify 0.99s 'C' heartbeat
python3 en7528_xmodem.py --port /dev/ttyUSB0 --probe-idle

# Step 2: Send 1 clean EOT (0x5a 0x04) -> verify 0x06 ACK + "received len=0x00000000" at +1.01s
python3 en7528_xmodem.py --port /dev/ttyUSB0 --probe-eot

# Step 3: Upload 64 KiB padded MIPS32 LE UART hello stub via XMODEM-1K + 8-byte FIFO shadow tracker (~10 s @ 0ms delay!)
#         (64 KiB padding evicts the 32 KiB 4-way write-back L1 D-Cache into unified 256 KiB L2 so L1 I-Cache fetches our code!)
python3 en7528_xmodem.py --port /dev/ttyUSB0 --test-hello --1k --pad 65536 --byte-delay 0
```

**Expected Milestone Output (Live-Verified on EN7528 Silicon):**
```text
[+] Bootloader entered XMODEM-CRC receive mode ('C' received after 1 trigger)!
[*] Sending 65536 bytes in 64 packet(s) (1024B, prefix=0x5a, fifo_shadow=8, byte_delay=0.00ms)...
    [pkt1] 1029 logical B -> 1852 wire B (skipped 206 stale-0x5a prefixes)
    ...
    sent 64/64 packets
[*] Sending EOT (Block B calls flushinput() for 1.0s before ACK)...
    [eot rx @+1.00s] 0x06 ('.')
[+] EOT ACKed! Transfer complete.
received len=0x00010000

*** HELLO FROM UNSIGNED RAM @0x80080000 (EN7528) ***
```
*(Why `--pad 65536`? Without padding, a `128 B` stub stays dirty in the `32 KiB` L1 D-Cache while L1 I-Cache fetches uninitialized DRAM at `0x00080000`, triggers a `BEV=0` exception to `0x80000180`, slides down 64 `nop`s, and restarts Block B at `0x80000280`. See [Module 03](../modules/03-computer-architecture-fifos-caches-and-exceptions/lesson.md) and [CS-04](../case-studies/cs-04-fifo-wrap-false-rc-hypothesis-and-l1-cache-incoherency.md).)*

---

## 4. Phase C: Stage-1 Fast Bootstrapper & Live Hardware Capture

1. **Escape `20 ms` `0x5a` XMODEM:** Upload a 1-packet (`128 B`, `0x5a`-free) MIPS32 **Stage-1 raw-UART loader** to `0x80080000` (takes `~3 s`). Stage 1 polls `(LSR & 0x01)` directly at full UART speed (`115200`–`460800` baud, no `0x5a` prefix), reads `[uint32_le len][uint32_le crc32][payload]` into `0x80100000`, flushes L1 caches (`synci`), and jumps to Stage 2 (RAM **U-Boot** or OpenWrt `econet/en7528` `initramfs`).
2. **Capture the Live Board Port Kit (Read-Only):** Once on a live root shell, copy these artifacts to your untracked offline vault:
   ```sh
   cat /proc/mtd > /tmp/mtd.txt
   cat /proc/bus/pci/devices > /tmp/pci_devices.txt
   cat /sys/kernel/debug/gpio > /tmp/gpio_map.txt 2>/dev/null
   # Save vendor board GPIO/LED/switch config & live Wi-Fi eFuse/EEPROM blobs:
   cp /usr/cfg/hcfg/*.cfg /tmp/ 2>/dev/null
   hexdump -C /sys/bus/pci/devices/0000:01:00.0/config > /tmp/pcie_rc0.txt
   hexdump -C /sys/bus/pci/devices/0000:02:00.0/config > /tmp/pcie_rc1.txt
   ```

---

## 5. Phase D: Stage-2 Remote SSH + `kexec` Loop & Recovery Plan

1. **Build OpenWrt `econet/en7528` Recovery `initramfs`** (`mipsel`, `MIPS32r2`) including `econet-eth`, `mt7530` DSA, `kmod-mt76` (`mt7603e` + `mt7615e`), `dropbear`, `kexec-tools`, and `mtd-utils`.
2. **Test 100% in RAM first** via Phase C before touching flash.
3. **Optional Single-Bank Install:** Once Ethernet + SSH + `kexec` are rock-solid in RAM, write the recovery image **only** to the secondary OS bank (`linux`), leaving `mtd0` (`bootloader`), `image0` (golden stock OS bank), and `mtd6`–`mtd11` (factory vault) completely untouched.
4. **Daily Zero-Flash-Wear Development Loop:**
   ```bash
   scp openwrt-econet-en7528-initramfs-kernel.bin root@192.0.2.1:/tmp/next-kernel.bin
   ssh root@192.0.2.1 'kexec -l /tmp/next-kernel.bin --command-line="console=ttyS0,115200" && kexec -e'
   ```
5. **2-Minute Recovery Backstop:** Because `mtd0` is never modified, any bad `kexec` kernel clears on a simple power cycle — and `'x'` (`Zx` at boot) remains available on `J431` at every cold boot.

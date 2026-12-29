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

# Step 3: Verify 20ms pair pacing returns clean NAK (0x15) at +1.98s on a 2-byte partial packet
python3 en7528_xmodem.py --port /dev/ttyUSB0 --probe-step

# Step 4: Upload 121-byte 0x5a-free MIPS32 LE UART hello stub (2.7s) & execute @ 0x80080000!
python3 en7528_xmodem.py --port /dev/ttyUSB0 --byte-delay 0.020 --test-hello
```

**Expected Milestone Output (Step 4):**
```text
[+] Bootloader entered XMODEM-CRC receive mode ('C' received after 1 trigger)!
[*] Sending 121 bytes in 1 packet(s) (128B, prefix=0x5a, byte_delay=20.00ms)...
    [rx @+0.02s] 0x06 ('.')
[*] Sending EOT (Block B calls flushinput() for 1.0s before ACK)...
    [eot rx @+1.01s] 0x06 ('.')
[+] EOT ACKed! Transfer complete.
received len=0x00000080

*** HELLO FROM UNSIGNED RAM @0x80080000 (EN7528) ***
```
*(If `received len=0x00000080` prints without the banner on a write-back cached board revision, re-run with a Stage-1 cache-flushing or `64 KiB`-padded payload to evict the `32 KiB` L1 D-cache into L2/DRAM.)*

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

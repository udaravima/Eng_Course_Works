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

## 4. Phase C: Stage-1 Fast-UART Loader (`576,000` Baud) & Mainline Linux RAM Boot

1. **Upload Stage-1 (`~10 s`, zero flash writes):** Pad the `1,484 B` MIPS32r2 `stage1_loader.bin` to `64 KiB` and upload via `FifoShadowEncoder(depth=8)` XMODEM-1K to `0x80080000`.
2. **Self-Relocate & Boost UART0 `5×`:** Stage-1 copies itself to `0x83f00000` (63 MiB mark — safely clear of `vmlinuz.bin` at `0x80020000` and uncompressed Linux at `0x81000000..0x81ff8550`), flushes L1 D/I caches (`cache 0x19` + `cache 0x10` + `jr.hb`), prints `S1 OK 24=00000000 28=00000004 2c=ea00fde8`, and exposes raw LSR-polled commands (`'P'` ping, `'R'`/`'W'` read32/write32, `'C'` live CP0 dump, `'L'` raw stream + 32-bit FNV-1a checksum, `'G'` cache flush + GIC/CP0 cleanup + jump).
3. **Stream a 7.18 MiB OpenWrt `initramfs` in `~128 s`:** Writing `XINCLKDR = 1` (`0xbfbf0028`) switches UART0 cleanly from `115,200` to **`576,000` baud (`54.5 KiB/s`)**; after FNV-1a verification, writing `XINCLKDR = 4` restores `115,200` baud cleanly for the Linux console.
4. **Clean GIC EIC + Shadow Register Sets Before Jumping to Linux (`'G'`):** Loop `vpe = 0..3` via `GIC_VL_OTHER` (`0xbf8c8080`) to clear `GIC_VO_CTL.EIC` (bit 0 at `0xbf8cc000`), mask stale GIC IRQs, and zero all 64 `GIC_VO_EIC_SHADOW_SET` entries (`0xbf8cc100..0xbf8cc1fc`), then clear `CP0.SRSCtl`/`SRSMap`/`Cause`/`Status` and `eret` to `CSS = 0` before `jr.hb 0x80020000` (see [CS-05](../case-studies/cs-05-gic-eic-shadow-register-set-first-irq-crash.md)).
5. **Verify Live OpenWrt 6.18.x Root Shell & Capture Board Facts (Read-Only):**
   ```sh
   lspci -nn
   cat /proc/mtd
   ip link
   iw phy | grep -E "Wiphy|Band"
   ls -la /sys/kernel/debug/ieee80211/phy*/mt76/
   cat /sys/kernel/debug/gpio
   ```
   *(Confirmed live on first boot: all 4 MIPS 1004Kc CPUs, 432 MiB RAM, all 13 read-only SPI-NAND MTD partitions with Micron BMT/BBT `163`, USB 3.1 xHCI, and both PCIe Wi-Fi radios `14c3:7603` + `14c3:7663` with firmware loaded.)*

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

## 6. Check a start from saved storage

The earlier steps run code in temporary memory. For a start from storage, the first program must also find the saved file, read its layout and pass control to the next program. [Case 8](../case-studies/cs-08-three-stage-bootram-trx-and-cache-flush-traps.md) shows how a file layout error can break this path.

From the course folder, run these offline checks. They make no changes to a board.

```sh
python3 labs/lab-09-restart/solution/test_lab.py
python3 labs/lab-10-final-check/solution/test_lab.py
```

1. Find the change from `trial` to `old` at three failures. Three is a teaching example. Case 8 describes a different limit.
2. Compare the rows for versions A and B. Record the version that actually ran alongside the one you expected.
3. Find a row where the right version ran but the wire check failed. Use [the switch lab](../labs/lab-07-switch/README.md) to test a possible reason.
4. Complete the [restart report](../capstone/README.md#restart-report). Keep the result marked as simulated. A laptop run cannot certify a board.

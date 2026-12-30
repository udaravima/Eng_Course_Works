# Case Study 06 — The Silent Ethernet Timeout (`SCU_958`) and the 2-Plane SPI-NAND Aliasing Trap

> **Domain:** SoC Power/Reset Gating, Ethernet Bring-Up & Multi-Plane SPI-NAND Geometry
> **Related Modules:** [Module 01](../modules/01-flash-partitions-and-identity-preservation/lesson.md), [Module 03](../modules/03-computer-architecture-fifos-caches-and-exceptions/lesson.md)

---

## 1. Two Connected Bring-Up Mysteries

After solving the MIPS GIC EIC first-interrupt crash ([CS-05](./cs-05-gic-eic-shadow-register-set-first-irq-crash.md)) and booting mainline OpenWrt Linux `6.18.x` into a live root shell on our `EN7528` router, **two** hardware mysteries collided in the very first hour:

### Symptom A — Ethernet Driver Dead on Arrival (`-ETIMEDOUT`)
Both Wi-Fi PCIe radios (`MT7603E` and `MT7663`) enumerated cleanly, SPI-NAND mounted, and all 4 CPU cores ran smoothly — **but Ethernet refused to probe:**
```text
econet_eth 1fb50000.ethernet: Error -ETIMEDOUT waiting for HW forwarding engine to start
econet_eth 1fb50000.ethernet: probe with driver econet_eth failed with error -145
platform 1fb58000.ethernet-switch: deferred probe pending: (reason unknown)
```
No `eth0`, no `lan1`–`lan4`, and no network link!

### Symptom B — "Blank" Wi-Fi Calibration Slots That Suddenly Came Alive
Earlier, when we inspected an off-chip SPI-NAND dump of the 256 MiB Micron `MT29F2G01` flash chip ([CS-03](./cs-03-erased-wifi-cal-and-kv-parser-leak.md)), the `extfs` Wi-Fi calibration slots (`WIFI_2GCAL` and `WIFI_5GCAL`) were **100% `0xFF` erased bytes**. We assumed the router's radios were calibrated from internal PCIe eFuse instead of flash.

Yet when we read `mtd6` (`extfs`) **live from running Linux 6.18**, both calibration blocks were suddenly **populated with valid MediaTek EEPROM data** (`0x400` bytes at `extfs+0xa0044` for 2.4 GHz `MT7603E`, and `0x4da8` bytes at `extfs+0xe0044` for 5 GHz `MT7663`) — and the stock `mtd3` OS bank, which previously looked corrupted/encrypted, unzipped cleanly into a valid 2024 SquashFS rootfs!

---

## 2. Misleading Hypotheses

| Mystery | Plausible Wrong Guess | Why It Felt Convincing |
| :--- | :--- | :--- |
| **Ethernet `-ETIMEDOUT`** | "Our Device Tree (`DTS`) has the wrong MMIO base address, IRQ number, or `mt7530` switch PHY address." | The driver timed out polling a register right at startup, and the switch driver reported `deferred probe pending`. |
| **Blank `WIFI_*CAL` & unreadable `mtd3`** | "The vendor locked `mtd3` with flash encryption and stored Wi-Fi calibration in chip eFuse instead of `extfs`." | `extfs` had valid `KV` headers in some offsets, while `WIFI_2GCAL` / `WIFI_5GCAL` were clean `0xFF` blocks and `mtd3` failed `sasquatch` decompression. |

---

## 3. Ground-Truth Evidence

### Evidence A — Comparing Live SoC System Control (`SCU`) Registers Against Stock Boot
In `econet_eth`, the timeout happened inside a tight loop polling the Frame Engine (FE) readiness bit after releasing the standard reset line. Checking the stock Linux 3.18 Ethernet initialization (`fe_core.ko` / `eth.ko`) against the live `EN7528` System Control Unit (`SCU`) registers revealed an **extra, undocumented reset/gating bit** at `SCU + 0x958` (`0x1fb00958` / `0xbfb00958`):

- After a cold boot via Block B's `'x'` XMODEM-to-RAM path, the vendor Stage-2 bootloader (`boot.img`) **never ran**.
- On a normal boot, Stage-2 or stock `fe_core.ko` clears **`BIT(0)` of `SCU_958`**, releasing the Hardware Forwarding Engine from reset/isolation.
- Because our RAM-boot bypassed Stage-2, `SCU_958` stayed asserted, so the Frame Engine block never woke up — no matter how right the Device Tree was!

Clearing `BIT(0)` of `SCU_958` before probing `econet_eth` instantly brought up:
```text
mt7530-mmio 1fb58000.ethernet-switch: Link is Up - 1Gbps/Full - flow control rx/tx
mt7530-mmio 1fb58000.ethernet-switch lan1..lan4: PHY [mt7530-0:09..0c] driver [EcoNet EN7528 PHY]
```

### Evidence B — Multi-Plane Addressing on Micron `MT29F2G01` SPI-NAND
Why did our earlier off-chip SPI-NAND dump have valid data in *some* eraseblocks and `0xFF` or duplicates in *others*?

Check the Micron **`MT29F2G01`** (2 Gbit = 256 MiB) datasheet:
- The chip is internally organized as **two interleaved planes** (Plane 0 = even block numbers, Plane 1 = odd block numbers).
- When issuing the `READ FROM CACHE` (`0x03` / `0x0B`) command, **bit 12 of the 16-bit column address is the Plane Select bit (`block_number & 1`)**!
- A simple off-chip SPI-NAND dumper that always sends column address `0x0000` (leaving bit 12 = `0`) **silently reads Plane 0 twice** — returning Plane 0's cache buffer for every odd-numbered eraseblock!
- In `extfs`, the `WIFI_2GCAL` (`+0xa0000`, block 5 — **odd!**) and `WIFI_5GCAL` (`+0xe0000`, block 7 — **odd!**) calibration headers happened to live in **odd-numbered eraseblocks**, while their paired Plane-0 blocks were blank `0xFF`! And in `mtd3`, every odd 128 KiB eraseblock of the SquashFS image was replaced by the preceding even block's data, which looked just like "encrypted/corrupted LZMA" to `binwalk` and `sasquatch`!

Once mainline Linux `6.18`'s `spi-nand` micron driver read the chip live (properly setting the Plane Select bit on every odd block), **all 13/13 partitions dumped cleanly** — unlocking both calibrated dual-band Wi-Fi APs (`20 dBm`) and the complete, unencrypted 2024 `mtd3` SquashFS rootfs!

---

## 4. Root Causes & Generalizable Engineering Principles

1. **RAM-booting skips Stage-2 hardware initialization ("hidden bootloader contracts"):**
   Whenever a kernel boots straight from an early Stage-1 stub instead of the vendor's full Stage-2 bootloader, any peripheral whose clock gate, power domain, or secondary reset register (`SCU_958`) was previously initialized by Stage-2 will silently hang or time out. Always diff live SoC `SCU` / clock / reset registers between a stock boot and a custom RAM boot.
2. **Every odd-block anomaly on 2 Gbit+ SPI-NAND screams "missing plane-select bit":**
   Before concluding a firmware bank is encrypted or a calibration slot is empty in an off-chip dump, compare **even vs. odd 128 KiB eraseblocks** (e.g., check whether block `2k+1` repeats block `2k` or drops to `0xFF`). Multi-plane SPI-NAND chips (`MT29F2G01`, `GD5F2G`, `W25N02KV`) encode the plane bit inside the `READ FROM CACHE` column address — and omitting it produces *silent* data corruption with zero SPI bus errors!

---

## 5. Reproducible Mini-Drill (Try It on Your Laptop)

Test the 2-plane aliasing math yourself in 10 lines of Python:

```python
# Simulate a 2-plane SPI-NAND with 128 KiB eraseblocks (64 pages x 2048 B)
PAGE_SIZE = 2048
PAGES_PER_BLOCK = 64

def read_from_cache_col(block_num: int, byte_offset: int, bug_ignore_plane: bool) -> int:
    plane_bit = 0 if bug_ignore_plane else ((block_num & 1) << 12)
    return plane_bit | (byte_offset & 0x0FFF)

for blk in range(4, 8):
    good = read_from_cache_col(blk, 0x0044, bug_ignore_plane=False)
    bad  = read_from_cache_col(blk, 0x0044, bug_ignore_plane=True)
    print(f"block {blk} (plane {blk & 1}): correct col=0x{good:04x}, buggy col=0x{bad:04x}")
```

Notice how for blocks `5` (`0xa0000`) and `7` (`0xe0000`), the buggy dumper drops bit 12 (`0x1044 -> 0x0044`) and silently reads Plane 0 instead of Plane 1!

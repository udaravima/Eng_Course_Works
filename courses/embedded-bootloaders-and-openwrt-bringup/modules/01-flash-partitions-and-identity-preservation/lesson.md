# Module 01: Boot Chains, A/B Flash Layouts & Factory Calibration Preservation

> **Prerequisites:** [Environment Setup](../../setup/README.md)
> **Estimated Reading Time:** 45–50 minutes
> **Paired Lab:** [Lab 01: Flash Partition Carver & Calibration Vault Auditor](../../labs/lab-01-partition-carver-and-cal-auditor/README.md)
> **Reference Blueprint:** [Hardware & Register Blueprint](../../reference/hardware-blueprint.md)

---

## 1. The Problem & Stakes (Why This Exists)

Imagine you have an old internet gateway sitting in a drawer. Inside it is a fast 4-core processor, 512 MB of RAM, four Gigabit Ethernet ports, and dual-band Wi-Fi. You decide to replace its locked vendor software with open-source **OpenWrt Linux**.

If you treat that router like a desktop PC and wipe the whole storage chip, **you will break it permanently in under ten seconds** — even if your new OpenWrt image is 100% valid! Here is why:

1. **No BIOS setup screen:** A desktop PC has a separate BIOS chip that initializes DDR RAM automatically. On an embedded router, the first 256 KiB of the main flash chip (`mtd0`, called `bootloader`) holds the exact electrical timing code needed to turn on the board's RAM. Erase `mtd0`, and the processor cannot even use RAM.
2. **Unique per-board analog tuning ("calibration"):** No two radio chips or fiber-optic lasers come off a factory line identical. At the factory, a test rig measures each individual board's radio amplifiers and laser diodes, then writes tiny correction tables into dedicated flash partitions (`extfs`, `bosa`, `ri`). If you lose those bytes, no generic download from the internet can replace them — Wi-Fi range collapses or transmits illegally out of band.
3. **The "Blank Backup" illusion:** Even careful engineers get tricked when they carve out a partition named `WIFI_5GCAL.bin`, see a 1,604-byte file on disk, check off "Wi-Fi calibration backed up!", and only discover later that **every single byte inside that file was `0xFF` (erased flash)** because this board revision kept its real radio calibration inside the Wi-Fi chip's internal fuses (`eFuse`) or a live runtime partition!

**Law #1 of Embedded Bring-Up:** Before you change a single bit on a board, map every partition, carve and checksum every non-OS region, verify redundant backup mirrors, inspect the *actual bytes* inside every calibration slot, and store a redacted manifest (recording key names and hashes without leaking device passwords or serials into Git).

---

## 2. Core Mental Model & Causal Chain

### How an Embedded Router Wakes Up

Unlike a laptop with a fast NVMe SSD, a typical router boots from a **SPI-NAND flash chip** — a small 8-pin memory chip (such as the 256 MiB Micron `MT29F2G01`) connected over a 4-wire or 6-wire Serial Peripheral Interface (`SPI`). Because the processor cannot execute a huge compressed Linux kernel directly off SPI-NAND, startup happens in a chain of small hand-offs:

```mermaid
flowchart LR
    ROM["1. On-Die Boot ROM\n(inside SoC silicon)"] --> BlockA["2. mtd0 Block A\n(trains 512 MB DDR3 RAM)"]
    BlockA --> BlockB["3. mtd0 Block B\n(bootbase @ 0x80000000)"]
    BlockB -->|"Normal flash boot\n(RSA/AES/HMAC check)"| AB["4. Dual OS Banks\nimage0 (A) or linux (B)"]
    BlockB -.->|"1-sec UART recovery\n('x' -> RAM @ 0x80080000)"| RAM["Volatile RAM Test\n(zero flash writes!)"]
    AB --> Kernel["5. Linux Kernel + Rootfs\nmounts /configs & drivers"]
```

Let's trace each link in this chain:

1. **On-Die Boot ROM:** Tiny read-only code etched permanently into the **SoC** (*System on a Chip* — the main processor silicon, here an EcoNet/Airoha `EN7528`). At power-on, main DDR3 RAM is still asleep, so the Boot ROM copies the start of `mtd0` into tiny on-chip SRAM.
2. **`mtd0` Block A (DDR3 Init):** Tunes the DDR3 memory controller (`7528DRAMC`) so all 512 MB of external RAM work reliably at 900 MHz, then unpacks Block B into RAM at virtual address `0x80000000`.
3. **`mtd0` Block B (`bootbase`):** Initializes the serial console (`UART`), sets up **BMT/BBT** (*Bad-Block Management Table* — a lookup table at the tail of NAND flash that remaps worn-out erase blocks to spare healthy blocks), reads the boot-selection flags (`flag` / `flagback`), and verifies + boots one of the two OS banks.
4. **Dual A/B OS Banks (`image0` and `linux`):** Why waste 83 MiB holding *two* copies of the operating system? **Power-cut survival.** When an internet provider pushes a remote update, the router writes the new firmware into the *inactive* bank and flips a boot counter in `flag`. If power fails mid-update or the new kernel crashes (`watchdog reset`), the bootloader automatically falls back to the untouched working bank.

### Dividing Flash into Partitions (`MTD`)

Linux divides raw flash chips into fixed byte ranges called **MTD** (*Memory Technology Device*) partitions. Look at how our 256 MiB (`0x10000000` bytes, after stripping spare/OOB bytes) flash chip is organized into four distinct safety zones:

| Zone | Partitions (`Name @ Offset, Size`) | What Lives Inside | Bring-Up Rule |
| :--- | :--- | :--- | :--- |
| **1. Early Boot** | `mtd0 bootloader` (`0x0000000`, 256 KiB)<br>`mtd1 romfile` (`0x0040000`, 256 KiB) | DDR3 RAM training + `bootbase` recovery prompt | **Never touch** during OS porting; it is your recovery lifeline |
| **2. Dual A/B OS** | `mtd2 image0` (`0x0080000`, 41.5 MiB)<br>`mtd3 linux` (`0x2a00000`, 41.5 MiB) | Kernel + read-only **SquashFS** root filesystem (`image0` = older plaintext bank; `linux` = encrypted/locked active bank) | Keep one bank 100% stock as a golden fallback; install new OS in the other bank only *after* RAM-boot works |
| **3. Mutable Runtime** | `mtd4 config` (`0x5380000`, 8 MiB)<br>`mtd5 log` (`0x5b80000`, 12 MiB)<br>`mtd12 data` (`0x6ec0000`, 110 MiB) | **UBI** (*Unsorted Block Images* — wear-leveled writable flash volumes) for user settings and logs | Back up if inspecting vendor configs; safe to re-use later |
| **4. Factory Vault** | `mtd6 extfs` (`0x6780000`, 6 MiB)<br>`mtd7 bosa` (`0x6d80000`, 256 KiB)<br>`mtd8/9 flag/flagback` (`0x6dc0000`, 2×256 KiB)<br>`mtd10/11 ri/riback` (`0x6e40000`, 2×256 KiB) | Per-device serials, MAC addresses, security keys (`extfs`), optical laser calibration (`bosa`), boot flags (`flag`), and board identity (`ri`) | **Carve, checksum, mirror-verify, and archive offline forever — NEVER overwrite** |

### How Factory Vault Containers Protect Against Bit Rot

Raw NAND flash bits can flip over years of heat and read disturbs, and a power loss during factory provisioning could corrupt a single copy. Embedded vendors use three simple, rock-solid defenses inside partitions like `extfs`, `flag`, and `ri`:

1. **Primary + Backup Mirrors:**
   - Separate partitions come in twin pairs (`flag` at `0x6dc0000` + `flagback` at `0x6e00000`; `ri` at `0x6e40000` + `riback` at `0x6e80000`).
   - Inside the 6 MiB `extfs` partition, the first 3 MiB (`+0x000000`) is the primary image and the second 3 MiB (`+0x300000`) is a byte-for-byte backup mirror.
2. **Directory Table with `valid == 1` Sentinel & CRC-32:**
   - An erased NAND flash chip is filled with **`0xFF`** bytes (not `0x00`!).
   - If a parser checks `if entry.valid in (0, 1):` or `if entry.valid != 0:`, an erased `0xFF` slot (`-1` signed, `255` unsigned) looks "non-zero" and tricks a sloppy parser into reading garbage filenames like `\xff\xff\xff.bin`! A strict parser checks **`entry.valid == 1`** and verifies that the payload's offset and length stay inside the container bounds.
   - Each payload is guarded by a 32-bit **CRC-32** (*Cyclic Redundancy Check* — a mathematical fingerprint that catches accidental bit flips). Note the exact variant: many embedded containers store the **bitwise-inverted IEEE CRC-32** (`(~zlib.crc32(data)) & 0xFFFFFFFF`). Always check both standard IEEE CRC-32 and inverted IEEE CRC-32 against a known-good entry before flagging corruption!
3. **Fixed-Width `KV` (Key-Value) Records & Privacy Redaction:**
   - Inside `extfs/SECURITY.bin`, device keys and bootloader passwords are stored as packed ASCII-header records:
     ```text
     "KV"  +  2-digit type  +  2-digit key_len  +  4-digit val_len  +  key  +  value
     (2 B)       (2 B)             (2 B)               (4 B)          (klen)  (vlen)
     ```
   - When auditing a board dump in a Git repository, you want to prove *which* keys exist (`EXT_OPID`, `EXT_BOOT_PWD`, `EXT_SHA256_VAR`) and verify their CRC-32 **without ever writing secret values or unique serial numbers into tracked files**.

---

## 3. Worked Example: Auditing an `extfs` Directory & `KV` Record Byte by Byte

Suppose our carver slices out `mtd6_extfs.bin` (6 MiB = `6,291,456` bytes) and inspects two items:

### Part A — Catching a Blank (`0xFF`) Calibration Slot

Suppose the `extfs` directory at offset `0x000000` lists four entries (each entry has `valid`, `name`, `data_offset`, `data_len`, `stored_crc32`):

| Slot | `valid` | `name` | `data_offset` | `data_len` | Actual Payload Bytes | `stored_crc32` | Standard `crc32` | Inverted `~crc32` | Verdict |
| :---: | :---: | :--- | :---: | :---: | :--- | :---: | :---: | :---: | :--- |
| 0 | `1` | `SECURITY` | `0x080000` | `8192 B` | `KV01080004...` (`241` non-`0xFF` B) | `0x6a91c412` | `0x956e3bed` | **`0x6a91c412`** | **VALID** (populated, inverted IEEE CRC-32 matches!) |
| 1 | `1` | `WIFI_2GCAL` | `0x0a0000` | `580 B` | **`0xFF` × 580** (`0` non-`0xFF` B!) | `0x00000000` | `0x9b5a7c11` | `0x64a583ee` | **BLANK (`0xFF`)!** Directory slot exists, but no calibration was ever written here! |
| 2 | `1` | `WIFI_5GCAL` | `0x0e0000` | `1604 B` | **`0xFF` × 1604** (`0` non-`0xFF` B!) | `0x00000000` | `0x31d0e2a4` | `0xce2f1d5b` | **BLANK (`0xFF`)!** Must dump live PCIe radio `eFuse` before flashing OpenWrt! |
| 3 | `0xFF` | `\xff\xff...` | `0xFFFFFFFF` | `0xFFFFFFFF` | — | `0xFFFFFFFF` | — | — | **END OF TABLE** (`valid != 1` → stop parsing!) |

Look at how much trouble that one table saves:
- Comparing `[0x000000 : 0x300000]` against `[0x300000 : 0x600000]` confirms `primary == backup` (`True`), proving zero NAND bit-rot in `extfs`.
- Counting **non-`0xFF` bytes** immediately warns us that `WIFI_2GCAL` and `WIFI_5GCAL` are empty placeholders — so we **must not** wipe the vendor OS until we boot a live shell and read calibration directly from the two MediaTek Wi-Fi chips!

### Part B — Why Field Widths Matter in `KV` Parsing

Now trace the first record inside `SECURITY` (`22` bytes total):

```text
Offset:  0  1 | 2  3 | 4  5 | 6  7  8  9 | 10 11 12 13 14 15 16 17 | 18 19 20 21
ASCII:   K  V | 0  1 | 0  8 | 0  0  0  4 |  E  X  T  _  O  P  I  D |  D  E  M  O
         magic  type   klen     vlen               key (8 B)          val (4 B)
```

- **Correct parse (`2-digit type` + `2-digit klen` + `4-digit vlen`):**
  - `type = "01"`, `klen = int("08") = 8`, `vlen = int("0004") = 4`.
  - `key = bytes[10:18] = "EXT_OPID"` (safe metadata to record in `manifest.json`).
  - `val = bytes[18:22] = "DEMO"` (secret/per-unit value — **discarded** from `manifest.json`!).
  - Next record starts cleanly at `10 + 8 + 4 = 22`.
- **Broken parse (guessing a `4-digit klen` across bytes `2..6`):**
  - Reads `klen = int("0108") = 108` bytes!
  - Slices `108` bytes straight across `"EXT_OPID"`, `"DEMO"`, and the *next three secret password values*, dumping raw device secrets into `manifest.json` under `"kv_keys"`!
  - **Lesson:** Always validate binary/ASCII field boundaries (and enforce an identifier allowlist like `^[A-Z0-9_]+$` on exported key names) before writing any manifest to disk.

---

## 4. Common Traps & Counterintuitive Behavior

| Trap | What It Looks Like | What Actually Happens | How to Avoid It |
| :--- | :--- | :--- | :--- |
| **Checking file size instead of non-`0xFF` count** | `WIFI_5GCAL.bin` is `1,604` bytes on disk, so calibration looks backed up. | Erased flash reads as `0xFF`; all `1,604` bytes are `0xFF` because calibration lives in on-chip radio `eFuse`. | Always report `non_ff_bytes` and CRC validity for every carved partition and sub-entry. |
| **Treating `valid != 0` as a valid flash entry** | Parser extracts a mysterious 5th file named `\ufffd\ufffd\ufffd.bin` or crashes with `MemoryError`. | Unwritten NAND flash defaults to `0xFF` (`255`), not `0x00`. | Test the positive sentinel (`valid == 1`) and clamp/validate `offset + length <= container_size`. |
| **Trusting marketing specs or board strings blindly** | Spec sheet or early notes say "Wi-Fi 6 single chip"; kernel machine string says `econet,en751221` (typically 34Kc big-endian). | Kernel boot log + module list prove **dual PCIe radios** (`MT7603E` 2.4 GHz `b/g/n` + `MT7663` 5 GHz `ac`) and `ELF 32-bit LSB MIPS32r2` (**little-endian** `1004Kc`). | Cross-check `dmesg`/`ramoops`, `ELF` headers (`e_ident[EI_DATA]`), and PCIe IDs — tag every claim `[VERIFIED]` vs. `[INFERRED]`. |
| **Trying to port closed ISP subsystems first** | Weeks lost trying to make fiber `GPON` (`xpon.ko`) or telephone `FXS` (`drv_dxs.ko`) work on mainline Linux. | GPON MAC and VoIP DSP drivers are proprietary binary blobs tied to vendor Linux `3.18` with zero upstream drivers. | Separate hardware into **Mainline Ready** (`mt76`, `mt7530`, `xhci`), **Out-of-Tree Port** (`econet-eth`), and **Drop + Preserve Cal** (`GPON` `mtd7_bosa`, `VoIP`). |

---

> **[Hardware / Hobbyist Track] Mapping an Unknown Router Board to Mainline OpenWrt**
>
> Before compiling a custom OpenWrt image for a real `EN7528` board, build a **Hardware-to-Driver Matrix** from three read-only sources: (1) early serial boot logs / `pstore/console-ramoops-0`, (2) the unpacked backup SquashFS module list (`lib/modules/.../*.ko`), and (3) your carved calibration dump (`extfs`, `bosa`, `ri`).
>
> | Board Block | Verified Silicon Evidence | Mainline OpenWrt Driver | Port Verdict |
> | :--- | :--- | :--- | :--- |
> | **CPU / Clocks / SMP** | `EcoNet EN7528`, 4× `MIPS 1004Kc` LE @ 900 MHz | `econet` target (`en7528` subtarget) | **Ready** (`mipsel_24kc` / `MIPS32r2` LE) |
> | **256 MiB SPI-NAND** | Micron `MT29F2G01` (`mfr=0x2c, dev=0x24`, BMT pool 163) | `airoha-snfi` + EcoNet `bmt` | **Ready** (keep BMT tail + 1 OS bank read-only) |
> | **4-Port GbE Switch** | `macMT7530Setqosparam(): port 1..4` | Mainline `mt7530` DSA | **Ready** (assign 1 LAN port as Ethernet WAN in `.dts`) |
> | **SoC Ethernet DMA** | Vendor `fe_core.ko` + `qdma_lan.ko` / `qdma_wan.ko` | Out-of-tree `econet-eth` (`econet,en7528-eth`) | **Integrate** in OpenWrt build tree |
> | **2.4 GHz + 5 GHz Wi-Fi** | PCIe RC0 `mt7603eap.ko` (`MT7603E`) + RC1 `ChipID=0x7663` (`MT7663`) | Mainline `kmod-mt76` (`mt7603e` + `mt7615e`/`mt7663e`) | **Ready** after dumping live PCIe `eFuse`/cal |
> | **USB 3.0 / 2.0** | `xhci-hcd` @ `0x1fb90000`, IRQ 10 | Mainline `xhci-plat` + EN7528 USB PHY | **Ready** |
> | **GPON Fiber + VoIP** | `xpon.ko` + `UX3320S0` BOSA; Lantiq `drv_dxs.ko` | Closed blobs only | **Drop** in mainline OpenWrt (preserve `mtd7_bosa.bin` for stock rollback!) |
>
> Full partition offsets and `extfs` structures are preserved in [reference/hardware-blueprint.md](../../reference/hardware-blueprint.md).

---

> **[Grad / Honors Extension] Endianness Traps, BMT Tail Remapping & Vendor-Mutated LZMA1**
>
> Three low-level storage details frequently trip up experienced systems engineers on telecom MIPS SoCs:
>
> 1. **Endianness Drift Behind Legacy Machine Strings:** Older EcoNet `EN751221` (`MIPS 34Kc`) designs ran **big-endian** (`mips`), so vendors kept `compatible = "econet,en751221"` in their `3.18` board code even after moving to the newer 4-core `EN7528` (`MIPS 1004Kc`) configured in **little-endian** (`mipsel`). Always inspect actual ELF headers (`e_ident[5] == 1` → `ELFDATA2LSB`, `e_flags` → `mips32r2`) from the unpacked rootfs before selecting a cross-compiler; a big-endian kernel handed to a little-endian bootloader fails silently with zero console output.
> 2. **EcoNet BMT v30Logical-to-Physical Remapping:** Notice in the boot log `bmt pool size: 163` (~20.4 MiB reserved at the top of the 256 MiB NAND). When `airoha-snfi` uses EcoNet's Bad-Block Management Table, logical MTD offsets remain contiguous, *unless* a physical block in `mtd0`–`mtd12` went bad and was remapped into those top 163 blocks. An offline raw chip dump reads *physical* block order, so your offline carver must check both OOB bad-block markers (see the companion `spi-flash-memory-and-embedded-extraction` course) and mirror consistency (`flag == flagback`, `ri == riback`, `extfs` primary == backup).
> 3. **Vendor-Modified SquashFS / LZMA1 Streams:** Standard `sasquatch` may unpack the directory tree and small files of `image0`'s SquashFS yet leave `90%+` of larger binaries (`cfgmgr`, `vtysh`, board `.cfg`) at `0` bytes due to tweaked LZMA1 dictionary/lc/lp/pb header bytes — while the active bank (`linux`) is fully encrypted on flash. That is why unlocking a **non-destructive live RAM-boot / root shell** (Module 02) beats spending weeks reverse-engineering custom compression wrappers offline.

---

## Next Steps

1. Test your mental model with [check-yourself.md](./check-yourself.md).
2. Build and verify your own partition carver and calibration vault auditor in [Lab 01](../../labs/lab-01-partition-carver-and-cal-auditor/README.md).

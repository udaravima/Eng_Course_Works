# Module 01: Flash Memory Organization & SPI Buses

> **Prerequisites:** [Foundations (Module 00)](../../../../foundations/README.md)  
> **Next:** [Module 02 — On-Die ECC, Bad Blocks & Vendor Profiles](../02-ecc-bad-blocks-and-vendor-profiles/lesson.md)  
> **Companion Lab:** [Lab 01 — NAND Addressing & Multi-Plane Simulator](../../labs/lab-01-nand-addressing-and-multiplane-sim/README.md)

---

## 1. Why This Matters (Concrete Stakes)

Imagine you connect a microcontroller to a **256 MB (2 Gbit)** flash chip from an embedded router. You want to read every single byte cleanly.

If you treat the chip like a flat array of bytes — like RAM or a hard drive — two things go wrong immediately:
1. **Half the chip quietly disappears:** If you pack a page address into a 16-bit integer (`uint16_t`), addresses above `65,535` wrap around to `0`. Every read in the second half of the chip silently returns the first half instead.
2. **Every odd block turns into a clone:** On a **2-plane** SPI NAND chip, reading a page is a two-step dance. If you forget a single **plane-select bit** in step 2, every page of odd block `2k+1` returns the last page of even block `2k` instead — even when every checksum and retry check reports **OK**.

To avoid these traps, we need a clear mental model of how flash chips talk on the wire and how their storage is organized inside.

---

## 2. How It Works (Mental Model & Causal Chain)

### A. Talking on the Wire: SPI x1 vs. Quad x4

**SPI (Serial Peripheral Interface)** is a simple digital bus — a set of shared wires that lets a controller chip (like an ESP32) send commands to a memory chip and read bytes back.

| Signal | Direction | Plain-English Job |
| :--- | :--- | :--- |
| `CS#` | Controller → Chip | **Chip Select.** Pull LOW (`0 V`) to start talking to the chip. Pull HIGH (`3.3 V`) to finish. The `#` means "active when LOW." |
| `CLK` | Controller → Chip | **Clock.** Every tick pushes one bit (or four bits in quad mode) across the data wires. |
| `SIO0` (`MOSI` / `DI`) | Bidirectional | In **Single (x1)** mode: sends commands, addresses, and data *into* the chip. |
| `SIO1` (`MISO` / `DO`) | Bidirectional | In **Single (x1)** mode: sends data *out of* the chip. |
| `SIO2` (`WP#`) | Bidirectional | **Write Protect** in x1 mode. Becomes data bit 2 in **Quad (x4)** mode. |
| `SIO3` (`HOLD#`) | Bidirectional | **Hold/Pause** in x1 mode. Becomes data bit 3 in **Quad (x4)** mode. |

In **Single (x1)** mode, the chip sends **1 bit per clock tick**. In **Quad (x4)** `1-1-4` read mode (`6Bh`):
- The **1-byte command** goes out on `1` wire (`SIO0`).
- The **address** goes out on `1` wire (`SIO0`).
- The **data comes back** on `4` wires (`SIO0..SIO3`) — **4 bits per clock tick**, roughly 4× faster!

```text
SPI x1 Read (0Bh):  [CMD 1-wire] -> [ADDR 1-wire] -> [DUMMY] -> [DATA on SIO1]
SPI x4 Read (6Bh):  [CMD 1-wire] -> [ADDR 1-wire] -> [DUMMY] -> [DATA on SIO0..SIO3]
```

> **Note:** A **dummy byte** (or dummy clock cycles) is a short pause where neither side puts real data on the wire. It gives the flash chip time to switch its internal circuits from "listening to address" to "driving data out."

---

### B. Inside the Chip: Pages, Spare/OOB, and Blocks

Unlike RAM, **NAND flash** cannot read or erase one single byte directly. It groups storage into three nested layers:

```text
Chip (e.g. 2048 Blocks = 256 MB usable)
 └── Block (64 Pages = 128 KB usable)          <-- smallest unit you can ERASE
      └── Page (2048 B main + 128 B spare)     <-- smallest unit you can READ/WRITE
           ├── Main Area (2048 bytes)          <-- your firmware, files, kernel
           └── Spare / OOB Area (128 bytes)    <-- metadata: bad-block marker + ECC parity
```

- **OOB (Out-Of-Band) / Spare Area:** Extra bytes bolted onto the end of every page. They store housekeeping information: **ECC parity bytes** (math that detects/fixes flipped bits) and **factory bad-block markers** (tags placed by the factory when a block is defective).
- **Why boot logs say "OOB size: 64" when the physical spare is 128 bytes:** The chip physically stores `128` spare bytes per page. When a Linux kernel MTD driver uses the chip's built-in ECC engine, that engine *reserves* `64` bytes for parity math and exposes only the remaining `64` bytes as "free OOB" to software. A raw firmware dumper captures **all `2176` bytes** (`2048 + 128`).

---

### C. Linear Row Addressing (Why Width Matters)

To read a page on SPI NAND, you give the chip a **row address** — a single integer that glues the block number and the page number together:

```text
row = (block << page_addr_bits) | (page & ((1 << page_addr_bits) - 1))
```

where `page_addr_bits = log2(pages_per_block)`.

- For `64` pages per block, `page_addr_bits = 6` (because $2^6 = 64$).
- Shifting `block` left by 6 bits makes room for the 6-bit page index (`0..63`) in the bottom bits.
- **Crucial rule:** Always compute and store `row` as an unsigned **32-bit integer** (`uint32_t`). A `uint16_t` holds only 16 bits (`0..65,535`), which overflows on chips with more than 65,536 pages!

---

### D. Multi-Plane Dies & Per-Plane Cache Registers

Think of a large SPI NAND chip like a warehouse with **two separate loading docks** (called **planes**): Plane 0 and Plane 1. Each plane has its own internal staging buffer called a **cache register**.

Reading one page on SPI NAND always takes **two commands**:
1. **`PAGE READ` (`13h`)**: You send the **row address**. The chip copies that page from slow flash storage into the **cache register of that row's plane**.
   - On a 2-plane chip, the lowest bit of the block number selects the plane: `plane = (row >> page_addr_bits) & (planes - 1)`.
   - Even blocks (`0, 2, 4, ...`) go to **Plane 0**. Odd blocks (`1, 3, 5, ...`) go to **Plane 1**.
2. **`READ FROM CACHE` (`0Bh` single / `6Bh` quad)**: You send a **column address** (where inside the page to start reading). The chip streams bytes out over SPI.

```mermaid
flowchart LR
    A["1. PAGE READ (13h) of Block 3, Page 5"] --> B{"Plane = block & 1 = 1"}
    B -->|"Loads"| C["Plane 1 Cache Register"]
    D["2a. READ FROM CACHE (col = 0x0000)"] -.->|"BUG! Reads Plane 0"| E["Plane 0 Cache (stale data!)"]
    F["2b. READ FROM CACHE (col = 0x1000)"] -->|"OK! Bit 12 = 1 selects Plane 1"| C
```

**Causal Chain of the Two-Plane Trap:**
If `READ FROM CACHE` always sends column `0x0000` (plane bit = `0`):
- When you read **even block 2**, `PAGE READ` fills **Plane 0's cache**. `READ FROM CACHE` reads **Plane 0** → *correct data!*
- When you read **odd block 3**, `PAGE READ` fills **Plane 1's cache**. `READ FROM CACHE` still reads **Plane 0** → *returns the stale last page of block 2 over and over for every single page of block 3!*

Where does the plane-select bit live in the column address? Right above the main-area column bits:
```text
plane_bit = fls(main_size)   # count of bits needed to represent main_size
col = (plane << plane_bit)
```
For a `2048`-byte main area, `2048 = 0x800` (12 bits: `1000_0000_0000` in binary), so **`plane_bit = 12`** (`1 << 12 = 0x1000`).

---

### E. Detecting Three Memory Families on One Clip

A universal flash dumper often encounters three different memory families on the same 8-pin clip:

| Family | Typical Part | How It Identifies Itself | Addressing |
| :--- | :--- | :--- | :--- |
| **SPI NAND** | `MT29F2G01`, `DS35Q1GA` | `9Fh` + **1 dummy byte** → returns Manufacturer + Device ID | 2-step: `13h` (row) + `0Bh`/`6Bh` (column + plane bit) |
| **SPI NOR** | `W25Q64`, `MX25L256` | Plain `9Fh` (**no dummy byte**) → returns Mfr, Type, Capacity. If unknown, read **SFDP (`5Ah`)** table! | 1-step byte address: 3 bytes (≤ 16 MiB) or **4 bytes** (> 16 MiB) |
| **Serial EEPROM** | `AT24C256` (I2C), `M95256` (SPI) | **No JEDEC ID!** User picks part by name; firmware checks presence via I2C ACK scan (`0x50..0x57`) or SPI status (`RDSR`) | Small linear byte address; I2C lends `SDA` onto `MOSI` and `SCL` onto `CLK` |

> **What is SFDP?** *Serial Flash Discoverable Parameters* (standard **JESD216**). Modern SPI NOR chips carry a tiny self-describing table at command `5Ah` that tells the reader their exact capacity, erase/read commands, and dummy cycles — even if the chip isn't in your lookup table!

---

## 3. Worked Example (Exact Numbers: Micron `MT29F2G01ABAGD`)

Let's trace the numbers for **Block `1025`, Page `7`**:
- **Geometry:** `main = 2048 B`, `spare = 128 B`, `page_size = 2176 B`, `pages_per_block = 64`, `total_blocks = 2048`, `planes = 2`.
- **Total pages:** $2048 \times 64 = 131{,}072$ pages.
- **Bits needed for row address:** $\log_2(131{,}072) = \mathbf{17\text{ bits}}$ (`uint16_t` max is `65,535` — too small!).
- **Linear `row` address:**
  - `page_addr_bits = 6`
  - `row = (1025 << 6) | (7 & 63) = 65600 + 7 = 65607` (`0x010047`).
  - Notice `65,607 > 65,535`! A `uint16_t` would silently wrap `65,607` down to **`71` (Block 1, Page 7)**!
- **Plane number:**
  - `plane = (65607 >> 6) & (2 - 1) = 1025 & 1 = 1` (odd block → Plane 1).
- **Plane-select bit & column address:**
  - `main_size = 2048` → `plane_bit = 12`.
  - `col = 1 << 12 = 4096` (`0x1000`).
- **SPI wire command sequence:**
  1. `PAGE READ`: opcode `0x13`, 24-bit address `0x010047`.
  2. Wait until chip status `OIP` (Operation In Progress) bit clears.
  3. `READ FROM CACHE` (x1): opcode `0x0B`, 24-bit phase = `(0x1000 << 8) | 0x00` = `0x100000` (16-bit column + 8-bit dummy), then read `2176` bytes.
- **Total raw dump size:** $131{,}072 \times 2176 = 285{,}212{,}672\text{ bytes}$ (~272 MiB).
- **Total main-only usable size:** $131{,}072 \times 2048 = 268{,}435{,}456\text{ bytes}$ (256 MiB = 2 Gbit).

---

## 4. Common Traps & Deep Dives

- **Trap 1: Thinking `9Fh` works the same on NAND and NOR.** SPI NAND expects a dummy byte after `9Fh`; SPI NOR starts shifting ID bytes immediately. Reading a NOR chip with the NAND sequence shifts every ID byte right by 1 byte!
- **Trap 2: Assuming a chip that matches both families can be guessed.** If a device's ID bytes happen to match one entry in the NAND table and another in the NOR table, **refuse to guess** — flag it as ambiguous and ask the user.
- **Trap 3: Trusting read-back verify alone for addressing bugs.** Reading Block 1025 twice *with the wrong plane bit* returns the exact same stale bytes twice, so double-read verification passes 100%.

> **[Hardware / Hobbyist Track]**  
> When probing an unknown chip on a real ESP32, read `9Fh` twice at boot (at a safe `1 MHz` SPI clock): first with 1 dummy byte (NAND view), then plain after wake-up `ABh` (NOR view). For an I2C 24xx EEPROM in the same SOIC-8 clip, the ESP32 lends its SPI pins (`MOSI` → `SDA`, `CLK` → `SCL`) and weakly pulls `WP` high. See the exact pin tables in [reference/hardware-blueprint.md](../../reference/hardware-blueprint.md).

> **[Grad / Honors Extension]**  
> **4-Byte Addressing & Read-Only Safety on SPI NOR (> 16 MiB):**  
> A 24-bit byte address spans at most $2^{24} = 16{,}777{,}216$ bytes (16 MiB). Chips like 32 MiB (`256 Mbit`) NOR parts require 4-byte addressing via either:
> 1. **Native 4-byte opcodes** (`13h` read, `6Ch` quad read) — stateless, preferred because a reset never leaves the chip in a surprising mode.
> 2. **Volatile enter-4-byte mode** (`B7h`, optionally preceded by `WREN 06h`).  
> Never write a NOR chip's non-volatile status/configuration register to force Quad Enable (`QE`) during forensic extraction: if `QE` is not already set, stay in single x1 mode so the extraction stays strictly **read-only**.
>
> **Suggested Reading:** JEDEC **JESD216** (SFDP Specification); Linux kernel MTD `spinand` driver (`drivers/mtd/nand/spi/core.c` — compare `spinand_read_from_cache_op()` plane handling).

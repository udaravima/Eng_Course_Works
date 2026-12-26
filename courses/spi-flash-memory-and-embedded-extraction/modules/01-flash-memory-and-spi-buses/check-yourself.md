# Module 01: Check Yourself

Answer each question in your own words before clicking to reveal the answer.

---

### Question 1
A SPI NAND chip has `2048` blocks, `64` pages per block, and a `2048`-byte main area (+ `128`-byte spare). What happens if your firmware stores the row address in a `uint16_t` and asks for Block `1024`, Page `0`?

<details>
<summary>Show Answer</summary>

`page_addr_bits = log2(64) = 6`. The true row address is `(1024 << 6) | 0 = 65536` (`0x10000`). A `uint16_t` only holds 16 bits (`0..65535`), so `65536` wraps around to **`0` (Block 0, Page 0)**. The upper half of the chip silently aliases onto the lower half. Always use `uint32_t`.
</details>

---

### Question 2
On a 2-plane `MT29F2G01` chip (`main_size = 2048`, `pages_per_block = 64`), your firmware sends `PAGE READ (13h)` for Block `3`, Page `10`, and then `READ FROM CACHE (0Bh)` with column address `0x0000`. What data comes back over SPI?

<details>
<summary>Show Answer</summary>

Because Block `3` is odd (`3 & 1 = 1`), `PAGE READ` loads **Plane 1's** cache register. However, column `0x0000` has plane-select bit 12 equal to `0`, so `READ FROM CACHE` reads **Plane 0's** cache register instead — returning whatever stale page was last loaded into Plane 0 (typically the last page of Block `2`). To read Plane 1, the column address must be `1 << 12 = 0x1000`.
</details>

---

### Question 3
Why does a Linux boot log sometimes report `OOB size: 64` on a chip whose datasheet lists `128` spare bytes per page?

<details>
<summary>Show Answer</summary>

The physical spare area really is `128` bytes. When the chip's on-die ECC engine is active, it reserves `64` of those bytes to store ECC parity data and exposes only the remaining `64` bytes as "free OOB" to software via MTD. A raw dumper reads all `2176` bytes (`2048 + 128`).
</details>

---

### Question 4
Why must a universal dumper send `9Fh` differently when probing SPI NAND versus SPI NOR, and how does it handle a serial EEPROM that has no JEDEC ID?

<details>
<summary>Show Answer</summary>

- **SPI NAND** expects **1 dummy/address byte** after `9Fh` before sending ID bytes.
- **SPI NOR** sends ID bytes **immediately** after `9Fh` (and if unknown, supports **SFDP `5Ah`** to describe itself).
- **Serial EEPROMs** (I2C 24xx / SPI 25xx) have **no JEDEC ID**, so the user selects the part by name and the firmware verifies presence (an I2C ACK scan on `0x50..0x57` or reading the SPI `RDSR` status register).
</details>

---

### Question 5
Does double-read verification (reading the same page twice and checking they match) catch the missing plane-select bug? Why or why not?

<details>
<summary>Show Answer</summary>

**No.** Both reads execute with the exact same wrong column address (`0x0000`), so both return the exact same stale bytes from Plane 0 and match perfectly. You must check for the physical signature (every page of odd block `2k+1` matching the last page of even block `2k`) or test against a multi-plane simulator.
</details>

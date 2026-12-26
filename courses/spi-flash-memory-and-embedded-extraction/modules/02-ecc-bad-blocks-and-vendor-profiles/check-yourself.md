# Module 02: Check Yourself

Answer each question before expanding the solution.

---

### Question 1
Why does the dumper default to **on-die ECC OFF (raw)** even though most SPI NAND chips power up with ECC **ON**?

<details>
<summary>Show Answer</summary>

Reading with ECC OFF captures the **literal stored bits including the ECC parity region**. It is lossless and reversible: you can always compute error correction offline later or majority-vote across multiple raw dumps. Reading with ECC ON destroys the raw parity and can silently mis-correct uncorrectable pages.
</details>

---

### Question 2
If you *do* dump with ECC ON, why isn't a per-page WiFi CRC32 enough to guarantee the page data is error-free?

<details>
<summary>Show Answer</summary>

The CRC32 only protects the **ESP32 → PC** transfer. If the flash chip itself hits an uncorrectable error, the chip sends corrupted bytes *into* the ESP32, and the ESP32 faithfully computes a valid CRC32 over those corrupted bytes. You must read the chip's **ECCS status field** in register `C0h` to detect uncorrectable pages.
</details>

---

### Question 3
A chip's profile specifies `ecc_shift = 4`, `ecc_mask = 0x03`, and status register `C0h` reads back `0x50`. What index is looked up in `ecc_map[]`? What if `ecc_mask` were `0x07` instead?

<details>
<summary>Show Answer</summary>

- With `ecc_mask = 0x03` (2-bit Dosilicon style): `(0x50 >> 4) & 0x03 = 5 & 3 =` **`1`**.
- With `ecc_mask = 0x07` (3-bit Micron style): `(0x50 >> 4) & 0x07 = 5 & 7 =` **`5`**.  
Using the wrong mask decodes completely different severity meanings from the exact same status byte!
</details>

---

### Question 4
When stripping OOB/spare bytes from a raw dump, why should you **pad** bad blocks with `0xFF` bytes instead of simply skipping (deleting) them?

<details>
<summary>Show Answer</summary>

Skipping bad blocks shifts every later block's byte offset backward, breaking fixed partition tables and filesystem offsets. Padding bad blocks with `0xFF` (the erased flash value) keeps block boundaries aligned.
</details>

---

### Question 5
Why does the chip database flatten YAML layers (`family -> profile -> chip`) into a 128-byte C struct on the PC instead of parsing YAML directly on the ESP32?

<details>
<summary>Show Answer</summary>

Microcontrollers have tight RAM/flash budgets and should stay simple and predictable. Flattening on the host keeps the firmware free of YAML parsers and dynamic inheritance logic, guarantees deterministic layout via `static_assert`, and lets the exact same 128-byte format be compiled in or pushed over TCP for new chips.
</details>

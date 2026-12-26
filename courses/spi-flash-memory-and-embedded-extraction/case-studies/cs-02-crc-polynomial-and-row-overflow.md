# Case Study 02: Twin Silent Bugs — 16-Bit Row Overflow & CRC32 Polynomial Typo

- **Bug Class:** Integer truncation & self-consistent cross-language divergence
- **Related Modules & Labs:** [Module 01](../modules/01-flash-memory-and-spi-buses/lesson.md) · [Module 03](../modules/03-wire-protocols-integrity-and-repair/lesson.md) · [Lab 01](../labs/lab-01-nand-addressing-and-multiplane-sim/README.md) · [Lab 02](../labs/lab-02-wire-header-and-page-crc-repair/README.md)

---

## Bug A: 16-Bit Row-Address Overflow

### 1. Symptom
On a 1 Gbit chip (`1024` blocks × `64` pages = `65,536` pages), row addresses fit in `0..65,535` (16 bits). When moving to a **2 Gbit** `MT29F2G01` (`2048` blocks × `64` pages = `131,072` pages), the second half of the dump mirrored the first half.

### 2. Misleading Hypothesis
*"Maybe the 2 Gbit chip uses a different bank-select command to reach the upper 1 Gbit."*

### 3. Ground-Truth Evidence
Checking the row-address math showed:
- `block = 1024, page = 0, page_addr_bits = 6`
- True row address: `(1024 << 6) | 0 = 65536 = 0x10000` (requires **17 bits**).
- Stored in `uint16_t`: `0x10000 & 0xFFFF = 0` (**Block 0, Page 0**)!

### 4. Root Cause & Fix
Row addresses were held in a `uint16_t`. Widening `nand_row_addr()` to `uint32_t` — and adding a native regression test asserting `nand_row_addr(1024, 0, 6) != 0` — eliminated the wrap-around permanently.

---

## Bug B: The CRC32 Polynomial Typo (`0xEDB88420` vs `0xEDB88320`)

### 1. Symptom
When the C firmware sent the 32-byte `NANDMP` geometry header, the Python receiver (`dump.py`) immediately rejected it with `"crc mismatch"`, even though the C tests and Python tests both passed 100%.

### 2. Misleading Hypothesis
*"Endianness must be swapped between C and Python, or a TCP byte got dropped."*

### 3. Ground-Truth Evidence
Comparing the exact 32-byte output of C `dump_header_pack()` against Python's `build_header()` showed bytes `0..27` were **100% identical**. Only the 4-byte CRC trailer (`28..31`) disagreed. Inspecting the bitwise loop in `src/dump_header.cpp` revealed a single hex digit typo:
- Wrong: `0xEDB88420u`
- Standard reflected IEEE CRC32 (used by Python `zlib.crc32`): **`0xEDB88320u`**

### 4. Root Cause & Principle
Both languages had **self-consistent** round-trip tests (`parse(pack(x)) == x`), so neither side noticed its own polynomial disagreed with the other!

**Fix:** Fixed the polynomial to `0xEDB88320u` and pinned the exact 32-byte golden hex vector (`4e414e444d5002008008800040000008000002002c2406000000001103ace564`) in both C and Python tests.

**General Engineering Principle:** *Whenever two languages or components share a binary wire format, pin exact golden bytes in both test suites. Round-trip tests alone cannot catch shared-spec drift.*

---

## 5. Reproducible Mini-Drill

- In [Lab 01](../labs/lab-01-nand-addressing-and-multiplane-sim/README.md), add `& 0xFFFF` inside `nand_row_addr()` and watch `test_row_addr_no_16bit_overflow` fail immediately.
- In [Lab 02](../labs/lab-02-wire-header-and-page-crc-repair/README.md), flip one bit in the CRC trailer inside `pack_header()` and watch `test_golden_bytes_micron` catch the exact divergence.

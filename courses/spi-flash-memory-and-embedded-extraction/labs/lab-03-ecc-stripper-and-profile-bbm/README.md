# Lab 03: Profile-Driven Bad-Block Detection & OOB Stripper

> **Companion Module:** [Module 02 — On-Die ECC, Bad Blocks & Vendor Profiles](../../modules/02-ecc-bad-blocks-and-vendor-profiles/lesson.md)  
> **Requirements:** Python 3.10+ standard library only (zero external packages)  
> **Time:** ~25–35 minutes

---

## Goal

Build a **vendor-neutral OOB/spare stripper** that converts raw SPI NAND dumps (`main + spare`) into clean main-area images while preserving block alignment with `0xFF` padding for factory bad blocks.

You will implement:
1. `marker_pages()` — resolve `"first"`, `"second"`, `"last"` marker locations to page indices within a block.
2. `is_block_bad()` — check a configurable bad-block marker (`offset`, `length`, `good`, `pages`) — working seamlessly for **Micron's 1-byte marker**, **Dosilicon DS35's 2-byte marker**, and **last-page markers**.
3. `decode_ecc_status()` — decode register `C0h` using a profile's `(ecc_shift, ecc_mask, ecc_map)`.
4. `strip_oob()` — buffer each block whole, condemn bad blocks with `0xFF` padding, and output clean main-area bytes.

---

## Directory Layout

```text
lab-03-ecc-stripper-and-profile-bbm/
├── README.md
├── starter/
│   ├── stripper_lab.py   # Your workspace: fill in the TODO functions
│   └── test_lab.py       # Automated checks for Micron, DS35, last-page, ECC decode
└── solution/
    ├── stripper_lab.py   # Verified reference implementation
    └── test_lab.py
```

---

## Steps & Checkpoints

1. Enter `starter/` and confirm the baseline runs cleanly:
   ```bash
   cd starter
   python3 test_lab.py
   ```
   **Checkpoint 1:** All 5 tests fail with `NotImplementedError`.

2. Open `starter/stripper_lab.py` and implement each `TODO`:
   - **`marker_pages(bbm, pages_per_block)`**: Map `{"first": 0, "second": 1, "last": pages_per_block - 1}`, filter out indices `>= pages_per_block`, and return a sorted unique list.
   - **`is_block_bad(pages, bbm, main_size, spare_size)`**: Validate `bbm["offset"] + bbm["length"] <= spare_size` (raise `ValueError` otherwise). Build `good = bytes([bbm["good"]]) * bbm["length"]`. Return `True` if **any** checked page inside `pages` has `pages[p][lo:hi] != good`.
   - **`decode_ecc_status(status_byte, ecc_shift, ecc_mask, ecc_map)`**: Extract `field = (status_byte >> ecc_shift) & ecc_mask` and return `ecc_map[field]`.
   - **`strip_oob(raw_data, page_size, spare_size, pages_per_block, bbm=None)`**: Walk block by block. Read the entire block's pages first! If `is_block_bad(...)` returns `True`, record the block index and append `b"\xFF" * main_size * len(pages)`. Otherwise append each page's `[:main_size]`.

3. Re-run the tests:
   ```bash
   python3 test_lab.py
   ```
   **Checkpoint 2:** All 5 tests pass (`OK`).

---

## Break It on Purpose Drill

1. **Test the 1-byte vs. 2-byte BBM bug:** In `test_dosilicon_two_byte_bbm`, temporarily pass `MICRON_BBM` (`length=1`) instead of `DS35_BBM` (`length=2`). Watch block 1 (whose second marker byte is `0x00` while byte 0 is `0xFF`) **silently slip through** as a "good" block!
2. **Test Micron vs. Dosilicon ECC decoding:** Pass `0x50` into `decode_ecc_status()` with both profiles and notice how the exact same register byte yields `"corrected_refresh"` on Micron and `"corrected"` on Dosilicon.

---

> **[Hardware / Hobbyist Track]**  
> In the real toolset, `ecc_stripper.py` loads `bbm` straight from the chip's YAML profile in `db/` via `--meta <dump>.meta.json` or `--profile DS35Q1GA`. It also warns when a dump was read with on-die ECC ON, because factory markers are only guaranteed reliable in raw (ECC OFF) dumps!

> **[Grad / Honors Extension]**  
> **OOB Layout Partitioning & Partial Final Blocks:**  
> Real filesystems like **JFFS2** or **YAFFS2** read the free OOB regions (`oob_free` in `db/profiles/*.yml`) separately from ECC parity (`oob_ecc`). Extend `strip_oob()` to also emit a companion `.oob_free.bin` file containing only the concatenated `free_regions` of each good page!

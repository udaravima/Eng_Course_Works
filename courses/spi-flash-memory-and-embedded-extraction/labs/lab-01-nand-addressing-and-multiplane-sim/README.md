# Lab 01: NAND Addressing, Multi-Plane Simulator & Quad Fallback

> **Companion Module:** [Module 01 — Flash Memory Organization & SPI Buses](../../modules/01-flash-memory-and-spi-buses/lesson.md) & [Module 04 — Host-Testable Embedded Architecture](../../modules/04-host-testable-embedded-architecture/lesson.md)  
> **Requirements:** Python 3.10+ standard library only (zero external packages)  
> **Time:** ~30–40 minutes

---

## Goal

Build the core read-path math and sequencer for a 2-plane SPI NAND flash chip — and verify it against a faithful behavioral simulator (`sim_nand.py`) that models **per-plane cache registers** and **noisy quad wires**.

By the end of this lab, you will have implemented:
1. `nand_row_addr()` — 32-bit linear row addressing (no 16-bit overflow!)
2. `nand_plane_bit()` & `nand_cache_column()` — plane-select column math
3. `NandSequencer.read_page_verified()` — double-read verification with **quad → single fallback** after 3 noisy pages
4. `classify_odd_blocks()` — the exact physical signature detector for the two-plane aliasing bug

---

## Directory Layout

```text
lab-01-nand-addressing-and-multiplane-sim/
├── README.md
├── starter/
│   ├── sim_nand.py     # Provided 2-plane SPI NAND simulator (do not edit)
│   ├── nand_lab.py     # Your workspace: fill in the TODO functions
│   └── test_lab.py     # Automated checks
└── solution/
    ├── sim_nand.py
    ├── nand_lab.py     # Verified reference implementation with comments
    └── test_lab.py
```

---

## Steps & Checkpoints

1. Move into the `starter/` directory and run the test suite once to confirm it fails on the unfinished `TODO`s:
   ```bash
   cd starter
   python3 test_lab.py
   ```
   **Checkpoint 1:** You see `NotImplementedError` failures (not syntax errors).

2. Open `starter/nand_lab.py` and complete each `TODO` in order:
   - **`nand_row_addr(block, page, page_addr_bits)`**: Combine `block` and `page` into a 32-bit integer row address (`0xFFFFFFFF` mask).
   - **`nand_plane_bit(main_size)`**: Count how many right-shifts it takes for `main_size` to reach `0` (`2048` → `12`).
   - **`nand_cache_column(row, page_addr_bits, planes, plane_bit)`**: Return `0` for single-plane chips; otherwise extract `plane = (row >> page_addr_bits) & (planes - 1)` and shift left by `plane_bit`.
   - **`NandSequencer.read_page_verified(row, length, max_retries=2)`**:
     1. Issue `page_read(row)` once (loads the chip's plane cache).
     2. Read the cache repeatedly until two consecutive reads match (up to `max_retries` extra reads).
     3. If quad reads never settle, re-read **the same loaded cache** in single (x1) mode.
     4. If single recovers the page, increment `self.quad_fallbacks`; once it reaches `QUAD_FALLBACK_LIMIT = 3`, set `self.quad = False`.
   - **`classify_odd_blocks(data, page_size, pages_per_block)`**: For each odd block (`1, 3, 5, ...`), check whether every page in that odd block is byte-identical to the **last page** of the preceding even block. Split into `(affected, clean, inconclusive)` (where `inconclusive` means that reference page is all `0xFF`).

3. Re-run the test suite:
   ```bash
   python3 test_lab.py
   ```
   **Checkpoint 2:** All 6 tests pass (`OK`).

---

## Break It on Purpose Drill

After all tests pass, try these two quick experiments (then undo them):

1. **Trigger the 16-bit overflow bug:** Temporarily add `& 0xFFFF` to the return value of `nand_row_addr()` and re-run `python3 test_lab.py`. Observe which assertion catches Block 1024 wrapping back to row `0`.
2. **Trigger the two-plane aliasing bug:** Temporarily return `0` from `nand_cache_column()`. Re-run `python3 test_lab.py` and watch odd blocks silently return the last page of the preceding even block! Notice that `detect_plane_bug` catches the exact same signature on a synthetic dump.

---

> **[Hardware / Hobbyist Track]**  
> In the real ESP32 firmware, the exact same functions live in `src/nand_addr.h`, `src/nand_seq.cpp`, and `tools/check_planes.py`, tested natively via `pio test -e native` against `test/test_sim/sim_nand.h`. You can run `python3 tools/check_planes.py target/dump.bin` on any real 2-plane dump to confirm it is free of aliasing!

> **[Grad / Honors Extension]**  
> Extend `sim_nand.py` to model a **4-plane die** (`planes = 4`, so `plane = (row >> page_addr_bits) & 3`). Verify that `nand_cache_column` sets bits `[plane_bit+1 : plane_bit]` properly, and think through what `classify_odd_blocks` would need to detect aliasing on a 4-plane chip (blocks `4k+1`, `4k+2`, `4k+3` all mirroring block `4k`'s last page!).

---

## Tinker & Explore

1. Print `self.sim.page_reads`, `self.sim.quad_reads`, and `self.sim.single_reads` during the noisy-quad test — verify that `page_reads` stays at **1 per page** even when quad falls back to single!
2. Set `sim.noisy_row = 5` (only one row is noisy, all other rows are clean) and confirm `self.quad` stays `True` because `quad_fallbacks` only reaches `1 < 3`.
3. Generate an erased block filled with `b"\xFF"` and verify `classify_odd_blocks` places it in `inconclusive` rather than falsely flagging it as `affected`.

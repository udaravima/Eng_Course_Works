# Case Study 01: The Two-Plane Aliasing Bug That Passed Every Check

- **Chip Affected:** Micron `MT29F2G01ABAGD` (2 Gbit, 2 planes × 1024 blocks, 64 pages/block, `2048 + 128` B/page)
- **Bug Class:** Deterministic addressing bug masked by self-consistent verification
- **Related Module & Lab:** [Module 01](../modules/01-flash-memory-and-spi-buses/lesson.md) · [Lab 01](../labs/lab-01-nand-addressing-and-multiplane-sim/README.md)

---

## 1. Symptom

Full 2 Gbit dumps completed cleanly with zero retries and zero CRC32 errors. Multiple dumps taken back-to-back matched bit-for-bit across the entire `285,212,672` bytes — yet extracted filesystems inside the dump were corrupt and missing data in regular block-sized chunks.

---

## 2. Misleading Hypothesis

*"Maybe our WiFi transfer dropped bytes or our SPI wires are noisy."*

Why this clue was misleading:
- **Per-page CRC32 passed 100%** (so TCP was clean).
- **Double-read verification passed with 0 retries** (so SPI readback was stable).
- **Two independent dumps were byte-identical** (so it was *not* random wire noise).

---

## 3. Ground-Truth Evidence

Checking the dump with `tools/check_planes.py` revealed an unmistakable physical signature:
- On **even blocks** (`0, 2, 4, ...`), pages held distinct, normal data.
- On **odd blocks** (`1, 3, 5, ...`), **every single page** (`0..63`) was **byte-identical to page `63` (the last page) of the preceding even block** (`0, 2, 4, ...`).

Cross-checking the Micron M79A / `MT29F2G01` timing diagram for `READ FROM CACHE` (`0Bh`/`6Bh`) confirmed the missing bit:
- Each of the 2 planes has its **own internal cache register**.
- Block address bit `RA6` (the lowest bit of the block index) selects the plane during `PAGE READ (13h)`.
- **`READ FROM CACHE` requires column bit 12** (`1 << 12 = 0x1000` for a 2048-byte main area) to select Plane 1!

---

## 4. Root Cause & Principle

The firmware always sent column address `0x0000` on every `READ FROM CACHE` call:
1. Reading even block `2k` loaded **Plane 0's cache**. Reading column `0x0000` read **Plane 0** (correct!).
2. Reading odd block `2k+1` loaded **Plane 1's cache**. Reading column `0x0000` *still* read **Plane 0** — returning the stale last page of block `2k` for all 64 pages!

**Fix:**
1. Added `planes` to chip profiles (`MT29F2G01ABAGD: planes: 2`).
2. Computed `plane_bit = nand_plane_bit(main_size)` (`12` for 2048 B) and `cache_col = ((row >> page_addr_bits) & (planes - 1)) << plane_bit` in `src/nand_addr.h`.
3. Moved sequencing into `src/nand_seq.cpp` and added a native multi-plane simulator (`test/test_sim/sim_nand.h`) with separate cache registers per plane.
4. Added `tools/check_planes.py` to scan existing dumps for the odd-block mirror signature.

**General Engineering Principle:** *Checksums and repeatability only prove you received the same answer twice — never that you asked the right question.* Deterministic addressing bugs require checking physical invariants and testing against behavioral models of the hardware.

---

## 5. Reproducible Mini-Drill

Open [Lab 01](../labs/lab-01-nand-addressing-and-multiplane-sim/README.md), temporarily return `0` from `nand_cache_column()`, and run `python3 test_lab.py`. Watch `test_two_plane_reads_match_array` catch the exact stale-plane return immediately, and see `classify_odd_blocks()` classify block `1` as `affected`.

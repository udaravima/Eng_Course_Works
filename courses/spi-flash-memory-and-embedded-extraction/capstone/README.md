# Capstone Project: End-to-End Simulated Firmware Extraction Pipeline

> **Track:** Track D — Hardware, Electronics & Cyber-Physical Systems  
> **Requirements:** Python 3.10+ standard library only (optional C/PlatformIO extension for Honors)

---

## Project Goal

Connect everything you built in Labs 01, 02, and 03 into a **single automated pipeline** that simulates extracting, verifying, repairing, and stripping a 2-plane SPI NAND flash chip — with injected hardware and network faults.

### Required Pipeline Stages
1. **Simulate & Extract (Lab 01):** Instantiate a 2-plane `SimNand` with at least 4 blocks × 8 pages (64 B main + 16 B spare), inject 1 factory bad block (non-`0xFF` marker) and noisy quad reads on ≥ 3 pages, and extract 3 dumps using `NandSequencer` with automatic quad → single fallback.
2. **Frame & Transmit (Lab 02):** Pack the `NANDMP` v2 header (verified by `parse_header`), frame every page with a 4-byte LE CRC32, and inject a TCP-side bit flip into different pages across dump 1 and dump 2 (leaving dump 3 clean on those pages).
3. **Verify & Repair (Lab 02):** Run `verify_framed_stream()` to collect `.badpages` lists, then run `repair_dumps()` and prove **100% recovery** against the original array bytes.
4. **Plane Check & Strip OOB (Labs 01 & 03):** Run `classify_odd_blocks()` confirming zero affected odd blocks, then run `strip_oob()` with the chip's BBM profile and prove bad blocks are `0xFF`-padded while all good blocks stay aligned.

---

## Grading Rubric

### Undergraduate Core (Pass / Mastery)
| Criterion | Expectation |
| :--- | :--- |
| Correct 2-plane extraction | All even and odd blocks match `sim_page(row)` with `0` plane-aliasing hits. |
| Quad → single fallback | `quad_fallbacks` reaches `3`, `seq.quad` turns `False`, and `page_reads` equals total pages (no redundant `13h` reloads!). |
| Wire framing & repair | Valid `NANDMP` v2 header CRC32; bad pages localized without dropping bytes; repaired dump equals ground truth byte-for-byte. |
| Profile-driven OOB stripping | Works with both 1-byte (`MICRON_BBM`) and 2-byte (`DS35_BBM`) bad-block markers; bad blocks padded with `0xFF`. |

### Graduate / Honors Extensions (Pick 1–2)
1. **Two-Phase `I`/`P`/`A`/`G` Command Session:** Implement an in-memory session state machine supporting `NRSP` framing, rejecting `'G'` before `'A'`, rejecting mismatched CRC32 on `'A'`, and closing the connection on bad framing magic.
2. **Pure C / Host Unit Test Port:** Re-implement your addressing & header packer in C (`gcc -Wall -Wextra -Werror`) and assert the exact 32-byte Micron `MT29F2G01` golden hex vector matches Python byte-for-byte.
3. **4-Plane Simulator & Fault Oracle:** Extend `SimNand` to 4 planes, add a read-only safety oracle that raises an error if any erase/program opcode (`02h`, `06h`, `20h`, `D8h`) is issued, and generalize `classify_odd_blocks()` to detect multi-plane mirroring across blocks `4k+1..4k+3`.

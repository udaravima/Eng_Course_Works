# Lab 02: Wire Header, Per-Page CRC & Cross-Dump Repair

> **Companion Module:** [Module 03 — Wire Protocols, Integrity & Dump Repair](../../modules/03-wire-protocols-integrity-and-repair/lesson.md)  
> **Requirements:** Python 3.10+ standard library only (zero external packages)  
> **Time:** ~30–40 minutes

---

## Goal

Implement the binary wire protocol that protects a flash dump on the ESP32 → PC link:
1. `pack_header()` & `parse_header()` — the exact **32-byte little-endian `NANDMP` v2 header** verified against a pinned golden hex vector.
2. `verify_framed_stream()` — verify **proto v2 per-page CRC32 framing**, save every page in place, and report failed page indices.
3. `choose_page_sources()`, `majority_bytes()`, and `repair_dumps()` — **CRC-aware cross-dump repair** with byte-level majority voting only when every dump flagged a page bad.

---

## Directory Layout

```text
lab-02-wire-header-and-page-crc-repair/
├── README.md
├── starter/
│   ├── wire_lab.py     # Your workspace: fill in the TODO functions
│   └── test_lab.py     # Automated checks (including golden 32-byte vector)
└── solution/
    ├── wire_lab.py     # Verified reference implementation
    └── test_lab.py
```

---

## Steps & Checkpoints

1. Enter `starter/` and run the test suite to verify the clean `NotImplementedError` baseline:
   ```bash
   cd starter
   python3 test_lab.py
   ```
   **Checkpoint 1:** All 6 tests fail with `NotImplementedError`.

2. Open `starter/wire_lab.py` and implement each `TODO`:
   - **`pack_header(g)`**: Pack `b"NANDMP"`, `proto_version` (default `2`), `flags`, `page_size`, `spare_size`, `pages_per_block`, `total_blocks`, `total_pages`, `mfr_id`, `dev_id`, `page_addr_bits`, reserved `0`, `total_bytes`, and append little-endian `zlib.crc32(body) & 0xFFFFFFFF`.
   - **`parse_header(buf)`**: Unpack 32 bytes, reject wrong length, bad magic, unsupported proto version (only `1` or `2`), or bad CRC32.
   - **`verify_framed_stream(stream, page_size, total_pages)`**: Read `total_pages` frames of `[page_size bytes][4-byte LE CRC32]`. **Always append the page bytes** to the output buffer (even when CRC fails!) and append any failing index to `bad_pages`.
   - **`choose_page_sources(total_pages, badpages_sets)`**: For each page, return the index of the first dump whose bad set does *not* contain that page, or `None` if every dump failed it.
   - **`majority_bytes(variants)`**: Byte-wise majority vote across equal-length byte sequences; ties resolve to the first variant.
   - **`repair_dumps(dumps, badpages_sets, page_size, total_pages)`**: Prefer a CRC-good copy verbatim; fall back to `majority_bytes()` only when `source is None`.

3. Re-run the test suite:
   ```bash
   python3 test_lab.py
   ```
   **Checkpoint 2:** All 6 tests pass (`OK`), including the exact 32-byte Micron `MT29F2G01` golden hex vector!

---

## Break It on Purpose Drill

1. **Trigger the CRC32 polynomial bug:** Temporarily XOR the computed CRC with `0x100` in `pack_header()` (simulating a polynomial mismatch between C and Python). Notice `test_roundtrip_micron` might still look tempting if both sides shared the wrong function, while **`test_golden_bytes_micron` immediately catches it!**
2. **Test why dropping bad pages ruins a dump:** Temporarily skip appending `page_data` when CRC fails in `verify_framed_stream()`, re-run `test_lab.py`, and observe how `len(raw)` shrinks and misaligns subsequent pages.

---

> **[Hardware / Hobbyist Track]**  
> This exact wire format and repair algorithm power `src/dump_header.cpp`, `dump.py`, and `verify_dump.py` in the real ESP32 dumper repository. See [reference/hardware-blueprint.md](../../reference/hardware-blueprint.md) for the complete byte-offset specification and `NRSP` command-session frame format.

> **[Grad / Honors Extension]**  
> **Two-Phase Profile Push Framing:**  
> Add `encode_nrsp(cmd, status, payload)` and `decode_nrsp(frame)` for the `I`/`P`/`A`/`G` command session:
> `b"NRSP" | cmd (u8) | status (u8) | len (u16 LE) | payload | crc32 (u32 LE)`.  
> Then design a state-machine test verifying that sending `'G'` after `'P'` (without sending `'A'` carrying the matching CRC32) is refused.

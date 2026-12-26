# Module 03: Wire Protocols, Integrity & Dump Repair

> **Prerequisites:** [Module 02 — On-Die ECC, Bad Blocks & Vendor Profiles](../02-ecc-bad-blocks-and-vendor-profiles/lesson.md)  
> **Next:** [Module 04 — Host-Testable Embedded Architecture](../04-host-testable-embedded-architecture/lesson.md)  
> **Companion Lab:** [Lab 02 — Wire Header, Per-Page CRC & Cross-Dump Repair](../../labs/lab-02-wire-header-and-page-crc-repair/README.md)

---

## 1. Why This Matters (Concrete Stakes)

Once the ESP32 reads a page from the flash chip, it has to send hundreds of megabytes over WiFi/TCP to your PC. Along the way, three classic networking bugs can ruin a dump:
1. **Header mismatch (silent garbage):** The firmware thinks pages are `2176` bytes, while your Python script assumes `2112` bytes. Every page after page 0 slides out of alignment.
2. **Silent cross-language drift:** Both your C packer and Python parser pass their own unit tests — yet disagree on the **CRC32 polynomial** (`0xEDB88420` vs `0xEDB88320`)!
3. **Silent mid-stream corruption:** Even over TCP, a garbled buffer or truncated write leaves no mark in a raw byte stream. Without **per-page checksums**, you have no idea *which* pages were corrupted.

This module teaches how to design a **fail-closed**, self-describing binary protocol that catches mismatches and pinpoints corruption down to the exact page index.

---

## 2. How It Works (Mental Model & Causal Chain)

### A. Fail-Closed Two-Phase Command Session (`I` / `P` / `A` / `G`)

A **fail-closed** protocol means: *if anything looks wrong or half-finished, stop and refuse rather than guessing or falling back to stale state.*

Every TCP connection speaks four single-byte commands:

```text
Host PC                                        ESP32 Dumper
  │ ─── 'I' (Info) ──────────────────────────► │
  │ ◄── NRSP: detected IDs, family, state ──── │
  │                                            │
  │ [If chip is unknown/ambiguous in firmware] │
  │ ─── 'P' + 138B PRF Profile Blob ─────────► │  (Checks structure + ID/presence)
  │ ◄── NRSP: echo profile + blob CRC32 ────── │  (Profile is STAGED, NOT live!)
  │                                            │
  │ [Host verifies echo field by field!]       │
  │ ─── 'A' + CRC32 (4 bytes LE) ────────────► │  (Matches staged CRC -> ARMED!)
  │ ◄── NRSP: OK (status = 0) ──────────────── │
  │                                            │
  │ ─── 'G' (Go / Start Dump) ───────────────► │
  │ ◄── 32B NANDMP Header + Framed Pages ───── │
```

- Every reply to `I`, `P`, `A` (and a refused `G`) is wrapped in an **`NRSP` frame**:
  `"NRSP" | cmd (1B) | status (1B) | len (2B LE) | payload | crc32 (4B LE)`
- **Why two-phase (`P` then `A`)?** A staged profile never affects the read path until the host verifies the echo field-by-field and sends `'A'` with the exact matching CRC32. A bad push clears the staged profile. A `'G'` while a pushed profile is still unarmed is refused.
- **Backward compatibility:** A bare `'G'` still works immediately for older clients and compiled-in chips.

---

### B. Self-Describing 32-Byte Geometry Header (`NANDMP` v2)

Before sending page 0, the firmware transmits a fixed **32-byte little-endian header**:

```text
Offset:  0      6   7   8    10   12   14   16       20  21  22  23  24       28       32
Field:  [NANDMP][V][F][PS  ][SS  ][PPB ][BLK ][PAGES   ][MFR][DEV][PB][0][BYTES   ][CRC32   ]
Bytes:     6     1   1   2    2    2    2      4          1   1   1   1      4        4
```

- `magic` (`"NANDMP"`): Proves we connected to the right stream.
- `proto_version` (`2`): Signals per-page CRC32 framing support.
- `flags` (bitmask): `bit0` = ECC on, `bit1` = Quad actually active (after any fallback!), `bit2` = Verify on, `bit3` = Per-page CRC32, `bit4` = SPI NOR, `bit5` = EEPROM, `bit6` = I2C.
- **CRC32 (bytes `28..31`):** Standard **reflected IEEE CRC32** (polynomial `0xEDB88320`), matching Python's `zlib.crc32(buf[:28]) & 0xFFFFFFFF`.

**Golden-Vector Cross-Language Testing:**  
Never test a C packer and a Python parser only against themselves! Pin the **exact 32-byte hex string** produced for a known input in both test suites. If either side changes an endianness, struct offset, or CRC polynomial by even 1 bit, the golden test immediately turns red.

---

### C. Per-Page CRC32 Framing & Two-Tier Repair

In protocol v2 (`flags & 0x08`), every page travels as one sealed frame:

```text
[ page_size bytes of page data ][ 4-byte little-endian CRC32 of those bytes ]
```

On the PC side, `dump.py`:
1. Computes `zlib.crc32(page_data) & 0xFFFFFFFF` and compares it to the trailing 4 bytes.
2. **Still writes the page data** to the `.bin` file even if the CRC fails! (Why? Keeping the page in place preserves byte offsets AND lets a later repair tool use those bytes in a majority vote.)
3. Logs every failed page index into `<dump>.badpages.json`.

When you have **multiple dumps** of the same chip, `verify_dump.py` uses **CRC-aware repair** — which is strictly smarter than blind byte voting:
1. **Tier 1 (Preferred):** If *any* dump passed its CRC32 for page `p`, copy page `p` **verbatim** from that known-good dump!
2. **Tier 2 (Fallback):** Only if *every* dump flagged page `p` bad do we run **byte-wise majority voting** across all copies at each byte position.

---

## 3. Worked Example (Exact Golden Header Bytes)

Let's pack the geometry for a **Micron `MT29F2G01ABAGD`** (`page_size=2176`, `spare=128`, `ppb=64`, `blocks=2048`, `total_pages=131072`, `total_bytes=285212672`, `mfr=0x2C`, `dev=0x24`, `page_addr_bits=6`, `proto_version=2`, `flags=0`):

```text
Field           Value            Little-Endian Hex
--------------------------------------------------
magic           "NANDMP"         4e 41 4e 44 4d 50
proto_version   2                02
flags           0                00
page_size       2176 (0x0880)    80 08
spare_size      128  (0x0080)    80 00
pages_per_block 64   (0x0040)    40 00
total_blocks    2048 (0x0800)    00 08
total_pages     131072 (0x20000) 00 00 02 00
mfr_id          0x2C             2c
dev_id          0x24             24
page_addr_bits  6                06
reserved        0                00
total_bytes     285212672        00 00 00 11
crc32(0..27)    0x64E5AC03       03 ac e5 64
```

Concatenated 32-byte golden vector:
```text
4e414e444d5002008008800040000008000002002c2406000000001103ace564
```

Notice byte `28..31` is `03 ac e5 64` — little-endian for `0x64E5AC03`.

---

## 4. Common Traps & Deep Dives

- **Trap 1: Dropping failed pages instead of saving them.** Skipping a failed page shifts every subsequent page index by 1, wrecking the rest of the dump. Always save the bytes and record the index in `.badpages.json`.
- **Trap 2: Forgetting `& 0xFFFFFFFF` on `zlib.crc32()`.** In older Python versions, `zlib.crc32()` could return a signed 32-bit integer. Masking with `& 0xFFFFFFFF` guarantees an unsigned value for `struct.pack("<I", ...)`.
- **Trap 3: Confusing what CRC32 protects.** Per-page CRC32 seals **ESP32 → PC** only. A flaky SPI wire or uncorrectable flash page creates *valid CRC over wrong bytes*. Pair CRC32 with double-read verify and on-die `ECCS` status checks!

> **[Hardware / Hobbyist Track]**  
> You can check the live health of any captured dump with `python3 verify_dump.py dump.bin`, and repair 2+ dumps with `python3 verify_dump.py a.bin b.bin c.bin -o repaired.bin`. If `dump.py` connects to older pre-v4 firmware that ignores `'I'`, it waits 3 seconds and automatically falls back to a bare `'G'`.

> **[Grad / Honors Extension]**  
> **Two-Domain Integrity Model & Link Resync:**  
> A firmware dumper crosses **two independent fault domains**:
> - *Domain 1 (Flash Die → ESP32 SPI):* Mitigated by low clock / short wires, decoupling cap, double-read verify (`nand_seq_read_verified`), quad→single fallback, and on-die `ECCS` reporting.
> - *Domain 2 (ESP32 RAM → PC Disk over TCP):* Mitigated by the CRC-protected `NANDMP` header, per-page CRC32 framing, and CRC-aware multi-dump repair.  
> On the command session (`I`/`P`/`A`/`G`), if an unrecognized framing magic, wrong schema version, or bad length arrives, the firmware returns `NAND_SESS_CLOSE` and drops the socket — because a stream without known frame boundaries cannot be safely resynced by guessing lengths.

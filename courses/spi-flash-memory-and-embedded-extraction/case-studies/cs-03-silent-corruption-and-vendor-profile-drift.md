# Case Study 03: Silent Stream Corruption & Vendor Register Drift

- **Bug Class:** Missing integrity boundaries & hardcoded vendor register assumptions
- **Related Modules & Labs:** [Module 02](../modules/02-ecc-bad-blocks-and-vendor-profiles/lesson.md) · [Module 03](../modules/03-wire-protocols-integrity-and-repair/lesson.md) · [Lab 02](../labs/lab-02-wire-header-and-page-crc-repair/README.md) · [Lab 03](../labs/lab-03-ecc-stripper-and-profile-bbm/README.md)

---

## Part 1: The `dump2` Silent Stream Corruption & Uncorrectable ECC Blind Spot

### 1. Symptom
In wire protocol v1 (a raw, unframed byte stream), a capture (`dump2`) arrived with corrupted bytes yet printed no error or warning during download. Separately, when dumping with on-die ECC turned ON, an uncorrectable flash page could pass silently into the output file.

### 2. Misleading Hypothesis
*"TCP already has a checksum and guarantees reliable delivery, so per-page integrity isn't needed."*

### 3. Ground-Truth Evidence
- Over a raw v1 stream, the receiver had no per-page CRC32 to compare against — a garbled ESP32 buffer or partial write passed straight to disk with no localized record.
- Even after adding per-page CRC32 in proto v2, an **uncorrectable ECC page** happened *inside the flash chip before the ESP32 ever saw the bytes*. The ESP32 computed a **completely valid CRC32 over corrupted data**.

### 4. Root Cause & Fix
Two distinct trust boundaries were left unguarded:
1. **ESP32 → PC boundary:** Fixed in proto v2 by wrapping every page as `[page_size bytes][4B LE CRC32]` and writing failed indices to `<dump>.badpages.json` (while still saving the page bytes for offset alignment and majority voting).
2. **Flash Die → ESP32 boundary:** Fixed by reading and decoding the chip's on-die `ECCS` status bits (`C0h`) after each page when ECC is enabled, reporting uncorrectable and refresh-recommended page counts (plus the first 20 uncorrectable indices).

---

## Part 2: Vendor Register Drift (Micron `MT29F2G01` vs. Dosilicon `DS35Q1GA`)

### 1. Symptom
Testing a Dosilicon `DS35Q1GA` against firmware originally written for Micron produced three confusing errors:
1. Quad mode never enabled on the Dosilicon part.
2. Status byte `0x50` was reported as `"7–8 bits corrected, refresh urgently!"` instead of a normal corrected read.
3. The OOB stripper checked only 1 marker byte, missing 2-byte factory bad-block marks.

### 2. Ground-Truth Evidence
Comparing the two datasheets side by side explained all three:

| Feature | Micron `MT29F2G01` | Dosilicon `DS35Q1GA` |
| :--- | :--- | :--- |
| Quad-Enable (`QE`) bit | **None** (quad works without setting `B0h`) | **`B0h` bit `0` (`0x01`)** |
| ECC status field in `C0h` | **3-bit** `SR[6:4]` (`mask = 0x07`) | **2-bit** `SR[5:4]` (`mask = 0x03`) |
| Meaning of `C0h = 0x50` | Field `5` → `corrected_refresh` | Field `1` → `corrected` |
| Factory bad-block marker | `1 byte` at `spare[0]` | `2 bytes` at `spare[0..1]` |

### 3. Root Cause & Principle
**Root cause:** Vendor-specific bit positions were hardcoded directly in C logic.  
**Fix:** Moved all opcodes, feature addresses, QE bits, 16-entry `ecc_map[]` tables, and BBM rules into YAML files under `db/profiles/`, flattened at build time into the fixed 128-byte `active_profile_t` C struct.

**General Engineering Principle:** *Validate every trust boundary independently, and represent hardware differences as validated data tables rather than fragile `if/else` code.*

---

## 4. Reproducible Mini-Drill

Run [Lab 03](../labs/lab-03-ecc-stripper-and-profile-bbm/README.md) and try its two "Break It on Purpose" drills:
1. Pass `MICRON_BBM` (`length=1`) on the Dosilicon fixture and watch a bad block slip through.
2. Pass `0x50` to `decode_ecc_status()` with both masks (`0x07` vs `0x03`).

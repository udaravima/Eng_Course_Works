# Lab 01: Flash Partition Carver & Calibration Vault Auditor

> **Goal:** Build a read-only flash partition carver and factory vault auditor that verifies primary/backup mirrors, validates inverted IEEE CRC-32 checksums, catches blank (`0xFF`) Wi-Fi calibration slots, and exports a redacted `manifest.json` with zero leaked secrets.
> **Paired Lesson:** [Module 01: Boot Chains, A/B Flash Layouts & Factory Calibration Preservation](../../modules/01-flash-partitions-and-identity-preservation/lesson.md)
> **Estimated Time:** 60–75 minutes

---

## 1. Before You Begin

- Complete [setup/README.md](../../setup/README.md) (only Python 3.10+ standard library is required).
- Work inside `./starter/`. Do **not** peek at `./solution/` until you have tried debugging any failing checkpoint yourself.

---

## 2. Lab Architecture

Inside `./starter/` you will find three files:

| File | Role | Edit? |
| :--- | :--- | :---: |
| `flash_fixture.py` | Generates a deterministic `1 MiB` synthetic SPI-NAND dump mirroring a real `EN7528` router layout (`bootloader`, `romfile`, mirrored `extfs` directory with `RI`, `SECURITY`, `WIFI_2GCAL`, `WIFI_5GCAL`, a deleted `valid=0` slot, and `0xFF` tail slots, plus `bosa`, `flag`/`flagback`, and `ri`/`riback`). | No |
| `vault_auditor.py` | **Your workspace.** Contains Partition table definitions + 4 focused `TODO` functions to implement. | **Yes** |
| `test_lab.py` | Automated 6-checkpoint verification suite (including secret-leak redaction checks). | No |

---

## 3. Step-by-Step Tasks

### Step 1: Run the Starter Baseline
```bash
cd starter
python3 test_lab.py
```
**Checkpoint 1:** `test_lab.py` runs and stops at `TODO 1` (`NotImplementedError: Implement inverted_crc32`).

---

### Step 2: Implement Inverted IEEE CRC-32 & Mirror Verification (`TODO 1` & `TODO 2`)

Open `starter/vault_auditor.py`:
1. **`inverted_crc32(data: bytes) -> int` (`TODO 1`):**
   - Embedded `extfs` containers store the bitwise complement of standard IEEE CRC-32: `(~zlib.crc32(data)) & 0xFFFFFFFF`.
2. **`check_mirror_pair(primary: bytes, backup: bytes) -> dict` (`TODO 2`):**
   - Compare `primary` and `backup` byte-for-byte, count non-`0xFF` bytes in `primary`, and return `{"matches": ..., "size": ..., "non_ff_bytes": ..., "all_ff": ...}`.

Run `python3 test_lab.py` to verify Checkpoints 1–2 pass.

---

### Step 3: Parse `extfs` Directory Entries & Catch Blank `0xFF` Calibration (`TODO 3`)

Implement **`parse_extfs_entries(extfs_bytes: bytes) -> list[dict]`**:
- Split `extfs_bytes` in half (`half_len = len(extfs_bytes) // 2`). The primary half is `extfs_bytes[:half_len]`.
- At offset `0` of the primary half sits an array of up to `16` directory entries, each `48` bytes (`struct` format `"<I32sIII"`):
  - `valid` (`uint32`), `raw_name` (`32 B` null-padded ASCII), `data_offset` (`uint32`), `data_size` (`uint32`), `stored_crc32` (`uint32`).
- **Critical rules from Module 01:**
  1. Skip or stop when **`valid != 1`**! The synthetic image deliberately includes both a zeroed slot (`valid == 0`) and erased `0xFF` slots (`valid == 0xFFFFFFFF`).
  2. Validate bounds: `0 < data_size` and `data_offset + data_size <= half_len`.
  3. Slice `payload = primary[data_offset : data_offset + data_size]`, count `non_ff_bytes`, check `crc_ok = (inverted_crc32(payload) == stored_crc32)`, and set `status`:
     - `"BLANK_FF_NEEDS_LIVE_DUMP"` if `non_ff_bytes == 0`
     - `"VALID"` if `crc_ok` is `True`
     - `"CRC_MISMATCH"` otherwise.

---

### Step 4: Extract `KV` Key Names Without Leaking Secret Values (`TODO 4`)

Implement **`extract_security_kv_keys(sec_bytes: bytes) -> list[str]`**:
- Records are packed back-to-back starting at offset `0` until padding (`0x00` or `0xFF`):
  ```text
  "KV" (2B) + type (2 ASCII digits) + key_len (2 ASCII digits) + val_len (4 ASCII digits) + key + value
  ```
- Extract **only** the ASCII `key` string, advance past `value` (`pos = 10 + klen + vlen`), validate each key against `KEY_ALLOWLIST_RE` (`^[A-Z0-9_]{1,40}$`), and return the list of key names.

Run the full test suite:
```bash
python3 test_lab.py
```
**Checkpoint 2 (Full Pass):** You should see:
```text
[PASS] 1/6 Inverted IEEE CRC-32 matches golden vector
[PASS] 2/6 Partition carving & SHA-256 digests verified
[PASS] 3/6 Primary/backup mirrors verified (and bit-flip detected)
[PASS] 4/6 extfs directory parsed cleanly (valid==1 only, 4 entries)
[PASS] 5/6 Blank 0xFF Wi-Fi calibration slots flagged for live eFuse capture
[PASS] 6/6 SECURITY KV keys extracted with ZERO secret values leaked
ALL LAB 01 CHECKPOINTS PASSED!
```

---

### Step 5: Break It on Purpose (Mini Security & Flash Debugging Drill)

Try both real-world bugs from [CS-03](../../case-studies/cs-03-erased-wifi-cal-and-kv-parser-leak.md) and watch how `test_lab.py` catches them:
1. Change `if valid != 1: continue` in `parse_extfs_entries()` to `if valid not in (0, 1): continue`. Re-run `python3 test_lab.py` — observe the bogus `DELETED_SLOT` entry appear!
2. In `extract_security_kv_keys()`, temporarily misread bytes `2..6` as a 4-digit key length (`klen = int(sec_bytes[pos+2:pos+6])`). Re-run `python3 test_lab.py` — observe how raw secret passwords would spill straight into the key string (and why `KEY_ALLOWLIST_RE` + exact field widths stop the leak!).
3. Undo both temporary bugs and confirm `python3 test_lab.py` passes `6/6` again.

---

## 4. Common Errors & How to Diagnose Them

| Error / Symptom | Likely Cause | First Diagnostic Check |
| :--- | :--- | :--- |
| `crc_ok` is `False` on `SECURITY` | Used un-inverted `zlib.crc32(data) & 0xffffffff` instead of `~zlib.crc32(data) & 0xffffffff` | Compare hex values of `stored_crc32` vs. `zlib.crc32(payload) ^ 0xffffffff` |
| `5` or `16` entries returned instead of `4` | Checked `valid != 0` or `valid in (0, 1)` instead of `valid == 1` | Print `(slot_idx, hex(valid))` inside your loop |
| `UnicodeDecodeError` or regex failure in `KV` parser | Off-by-two slice in `10`-byte `KV` header or forgot to advance `pos` by `10 + klen + vlen` | Print `sec_bytes[pos:pos+18]` at the top of the `while` loop |

---

## 5. Tinker & Explore (On Your Own Machine or Hardware)

> **[Hardware / Hobbyist Track]**
> 1. **Inspect your own Linux machine's firmware/PCI tables safely (read-only):** Run `lspci -nn` or `cat /proc/iomem | head -n 30` on your Linux laptop/SBC to see how PCI Vendor:Device IDs and memory-mapped regions appear in `/proc` and `/sys` — the exact mechanism you use on a live router to confirm `MT7603E` (`14c3:7603`) vs. `MT7663` (`14c3:7663`).
> 2. **Run on a real router dump:** Point `vault_auditor.py` (or the full `256 MiB` partition table in [reference/hardware-blueprint.md](../../reference/hardware-blueprint.md)) at an untracked SPI-NAND backup from your own bench router and check whether its Wi-Fi calibration partition is populated or `0xFF`.

---

> **[Grad / Honors Extension] Automatic Mirror Failover & Bit-Rot Recovery**
>
> Extend `parse_extfs_entries(extfs_bytes)` so that if an entry in the **primary** half (`[0 : half_len]`) fails its inverted CRC-32 check (`CRC_MISMATCH` while `non_ff_bytes > 0`), your auditor automatically inspects the corresponding slice in the **backup** half (`[half_len : 2 * half_len]`). If the backup half passes `inverted_crc32`, return `"status": "RECOVERED_FROM_BACKUP"` along with the repaired payload hash, and add a unit test in `test_lab.py` that flips 3 random bits inside `SECURITY` in the primary half and proves automatic recovery!

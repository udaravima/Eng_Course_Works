# CS-03: The All-`0xFF` Calibration Trap and the Off-By-Two `KV` Parser Leak

## 1. Context & Setup

Before touching the router's serial bootloader, we wrote an offline Python preservation script (`preserve_hw_identity.py`) to carve every factory partition from the `256 MiB` SPI-NAND dump (`mtd0`, `mtd1`, `mtd6_extfs`, `mtd7_bosa`, `mtd8/9_flag`, `mtd10/11_ri`), unpack `extfs` sub-files (`RI`, `SECURITY`, `WIFI_2GCAL`, `WIFI_5GCAL`), and write a safe, non-sensitive `manifest.json` summary (recording only key names and SHA-256 digests, never secret values).

## 2. The Three Silent Bugs Caught During Audit

When we inspected the script's first output carefully instead of trusting `"exit code 0"`, three subtle bugs popped out:

1. **A mysterious 5th file in `extfs/`:** Alongside `RI.bin`, `SECURITY.bin`, `WIFI_2GCAL.bin`, and `WIFI_5GCAL.bin`, the script extracted a fifth file with garbled `0xFF` characters in its filename!
2. **A leaked secret string inside `manifest.json`'s `"kv_keys"` list:** `"kv_keys"` was supposed to list only public key identifiers (`["EXT_OPID", "EXT_BOOT_PWD", ...]`), yet one entry contained a long concatenated chunk of actual value data!
3. **"Non-empty" Wi-Fi calibration files that held zero calibration:** `WIFI_2GCAL.bin` (`580 B`) and `WIFI_5GCAL.bin` (`1,604 B`) existed on disk with the expected sizes — yet every byte inside both files was **`0xFF`**!

## 3. Root Causes & Fixes

### Bug 1 — Checking `valid not in (0, 1)` vs. `valid != 1`
- The v1 directory loop stopped on `if valid not in (0, 1): break`, allowing a zero-initialized unused entry (`valid == 0`) with garbage name bytes to pass through!
- **Fix:** Check `if valid != 1: break` and enforce `0 <= offset <= offset + size <= half_size`.

### Bug 2 — Guessing `KV` Header Field Widths (`4-digit` vs. `2-digit + 2-digit`)
- Records in `SECURITY.bin` begin with `KV` followed by `8` ASCII digits before the key string, e.g. `KV01080004EXT_OPID...`.
- v1 assumed `KV` + `4-digit key_len` + `4-digit val_len`, parsing `"0108"` as `key_len = 108` instead of `type = "01"`, `key_len = 8`! That sliced `108` bytes straight across multiple secret values and recorded them as a "key name".
- **Fix:** Parse exact widths (`rec_type = raw[2:4]`, `klen = int(raw[4:6])`, `vlen = int(raw[6:10])`), discard the value slice completely when building `manifest.json`, and validate every exported key name against `^[A-Z0-9_]{1,40}$`.

### Bug 3 — Mistaking Allocated Flash Slots for Populated Calibration
- `extfs` pre-allocated directory headers for `WIFI_2GCAL` (`580 B`) and `WIFI_5GCAL` (`1,604 B`), but on this dual-PCIe (`MT7603E` + `MT7663`) hardware revision, factory calibration was burned into the radios' on-chip **eFuse** rather than `extfs`.
- Had we relied on `os.path.getsize() > 0` and wiped the vendor OS immediately, we would have had **no offline copy of the live radio calibration**!
- **Fix:** Compute `non_ff_bytes` and `crc32_valid` for every carved blob and mark any `non_ff_bytes == 0` calibration slot as `"status": "BLANK_FF_NEEDS_LIVE_DUMP"` in the audit report.

## 4. Try It Yourself

You will build and test all three safeguards — `valid == 1` directory parsing, `non_ff_bytes` + inverted IEEE CRC-32 auditing, and leak-proof `KV<2-type><2-klen><4-vlen>` extraction — in [Lab 01](../labs/lab-01-partition-carver-and-cal-auditor/README.md).

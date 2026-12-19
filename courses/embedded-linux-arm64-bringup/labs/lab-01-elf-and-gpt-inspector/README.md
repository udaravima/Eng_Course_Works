# Lab 01: Boot-Chain ELF & Safe GPT Partition Inspector

> **Goal:** Build and verify a Python forensics tool that checks whether a 32-bit device's TrustZone image supports 64-bit Linux (`ELF64`) and validates that a GPT partition merge will never touch sacred radio or bootloader sectors.
> **Paired Lessons:** [Module 01](../../modules/01-hardware-discovery-and-safety/lesson.md) · [Module 07](../../modules/07-storage-and-linux-os/lesson.md)
> **Estimated Time:** 60 minutes

---

## 1. Before You Begin

- Complete [setup/README.md](../../setup/README.md) (only Python 3.10+ is required).
- Work inside `./starter/`. Do **not** inspect `./solution/` until you pass the checkpoints or have genuinely tried to debug a failure.

---

## 2. Lab Architecture

```text
lab-01-elf-and-gpt-inspector/
├── fixtures/
│   ├── aboot.bin                  # 64-byte header: 32-bit ARM bootloader (ELF32)
│   ├── tz_64bit.bin               # 64-byte header: 64-bit TrustZone (ELF64, AArch64)
│   ├── tz_32bit.bin               # 64-byte header: 32-bit TrustZone (ELF32, ARM)
│   ├── hyp_empty.bin              # 64-byte zeroed partition (no EL2 hypervisor)
│   ├── gpt_safe.json              # 48-partition layout: p45..p48 contiguous after p44
│   └── gpt_unsafe_interleaved.json# Dangerous layout: sacred 'modem' sits inside p45..p48 range!
├── starter/
│   ├── inspector.py               # <-- YOU EDIT THIS FILE
│   └── test_lab01.py              # Automated checkpoint test suite
└── solution/
    ├── inspector.py               # Reference working implementation
    └── test_lab01.py
```

---

## 3. Step-by-Step Tasks

### Step 1: Run the Starter Baseline
```bash
cd starter
python3 test_lab01.py
```
**Checkpoint 1:** The test suite runs and reports `FAIL` on all 4 checks because `parse_elf_header()`, `can_boot_arm64()`, and `validate_gpt_merge()` are still TODO stubs.

### Step 2: Implement ELF Header Inspection (`parse_elf_header` & `can_boot_arm64`)
Open `starter/inspector.py` and complete:
1. `parse_elf_header(raw_bytes)`:
   - Return `{"status": "empty", "bits": 0, "machine": "NONE"}` if `raw_bytes` is all zeros.
   - Check the 4-byte ELF magic `b"\x7fELF"`. If missing, return `{"status": "not-elf", "bits": 0, "machine": "UNKNOWN"}`.
   - Read byte `4` (`EI_CLASS`): `1` → `32` bits, `2` → `64` bits.
   - Read bytes `18..19` (`e_machine`, little-endian unsigned 16-bit via `struct.unpack("<H", ...)`): `0x0028` → `"EM_ARM"`, `0x00B7` → `"EM_AARCH64"`.
2. `can_boot_arm64(aboot_bytes, tz_bytes)`:
   - Return `True` **only** when `tz_bytes` is a valid `64`-bit `EM_AARCH64` ELF image (even when `aboot_bytes` is 32-bit `EM_ARM`!).

**Checkpoint 2:** Re-run `python3 test_lab01.py`. Tests 1 and 2 (`ELF parsing` and `ARM64 capability decision`) now print `PASS`.

### Step 3: Implement Safe GPT Partition Merge Validation (`validate_gpt_merge`)
Complete `validate_gpt_merge(partitions, target_numbers, sacred_names)` in `starter/inspector.py`:
1. Reject if any partition in `target_numbers` has a `name` in `sacred_names` (e.g., `efs`, `modem`, `modemst1`, `modemst2`, `aboot`, `tz`, `sbl1`).
2. Compute the combined span `[min_start, max_end]` of all `target_numbers` partitions.
3. Verify that **no non-target partition** overlaps `[min_start, max_end]` (catches an interleaved `modem` partition!).
4. Verify that the sorted target partitions are **contiguous** (no unexpected gaps or overlapping sectors inside the target block: `next.start == prev.end + 1`).
5. Return `(True, total_bytes)` if safe, or `(False, reason_string)` if unsafe.

**Checkpoint 3:** Run `python3 test_lab01.py` and confirm all 4 tests pass:
```text
[PASS] Test 1: ELF header parser (aboot, tz_64bit, tz_32bit, hyp_empty)
[PASS] Test 2: ARM64 boot eligibility decision
[PASS] Test 3: Safe GPT merge accepted (15,430,823,936 bytes / 14.37 GiB)
[PASS] Test 4: Unsafe interleaved GPT merge rejected
ALL LAB 01 CHECKPOINTS PASSED!
```

---

## 4. Common Errors & How to Diagnose Them

| Error / Symptom | Likely Cause | First Diagnostic Check |
| :--- | :--- | :--- |
| `e_machine` decodes as `0xB700` instead of `0x00B7` | Used big-endian `">H"` instead of little-endian `"<H"` | Print `raw_bytes[18:20].hex()` — ARM ELF headers are little-endian (`b7 00`) |
| `total_bytes` is off by 512 bytes per partition | Forgot `+ 1` when counting inclusive sectors (`end - start + 1`) | A partition from sector `10` to `10` has `1` sector, not `0` |
| `gpt_unsafe_interleaved.json` mistakenly returns `True` | Checked only partition *names* of targets instead of checking sector-range overlaps against *all* partitions | Print every partition whose `[start, end]` intersects `[min_start, max_end]` |

---

## 5. Tinker & Explore (On Your Own Machine or Hardware)

> **[Hardware / Hobbyist Track]**
> - **Inspect real binaries on your laptop (100% safe):** Run `readelf -h /bin/ls` (Linux) or `python3 -c 'import pathlib; print(pathlib.Path("/bin/ls").read_bytes()[:20].hex(" "))'` and feed the first 64 bytes into your `parse_elf_header()`.
> - **Inspect your own disk layout (read-only):** On Linux, run `lsblk -o NAME,SIZE,PARTLABEL,START` (no root writes!) to see how GPT labels identify partitions by name rather than number.
> - **On a spare unlocked Android phone:** Follow **Phase A** of [reference/reproduction-cookbook.md](../../reference/reproduction-cookbook.md) in recovery to check `tz` (`ELF64`) on real silicon.

---

> **[Grad / Honors Extension]**
> Extend `inspector.py` to also parse a **real raw 512-byte GPT Header** (sector 1, signature `b"EFI PART"`, CRC32 checksum at offset `0x10`, `FirstUsableLBA`, `LastUsableLBA`) and verify the header's IEEE CRC32 using Python's `zlib.crc32()` (remembering to zero out bytes `0x10..0x13` before computing the CRC!).

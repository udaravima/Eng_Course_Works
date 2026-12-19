# Lab 02: Reserved Memory Map, Boot Offset & MIPI-DSI Timing Validator

> **Goal:** Write a Python board-validation tool that catches three classic bring-up bugs *before* flashing a kernel: `boot.img` decompression overwrites, co-processor `reserved-memory` overflows/overlaps, and MIPI-DSI display clock mismatches.
> **Paired Lessons:** [Module 03](../../modules/03-first-kernel-boot/lesson.md) · [Module 04](../../modules/04-display-and-gpu/lesson.md) · [Module 06](../../modules/06-heterogeneous-socs-and-radios/lesson.md)
> **Estimated Time:** 60 minutes

---

## 1. Before You Begin

- Complete [setup/README.md](../../setup/README.md).
- Work inside `./starter/` before inspecting `./solution/`.

---

## 2. Lab Architecture

```text
lab-02-memory-map-and-dsi-validator/
├── fixtures/
│   ├── board_buggy.json     # Contains 3 real bring-up bugs (offset clash, 17 MiB adsp overflow, 1-lane DSI clock error)
│   └── board_fixed.json     # Verified MSM8917 memory map, boot offsets, and 540x960@60Hz 2-lane DSI timings
├── starter/
│   ├── validator.py         # <-- YOU EDIT THIS FILE
│   └── test_lab02.py        # Automated checkpoint test suite
└── solution/
    ├── validator.py
    └── test_lab02.py
```

---

## 3. Step-by-Step Tasks

### Step 1: Run the Starter Baseline
```bash
cd starter
python3 test_lab02.py
```
**Checkpoint 1:** All 3 validator tests report `FAIL` (`NotImplementedError`).

### Step 2: Implement `check_boot_offsets()`
In `starter/validator.py`, check whether a decompressed ARM64 kernel fits safely before the Device Tree (`tags_offset`) and initramfs (`ramdisk_offset`):
- Kernel end = `base + kernel_offset + uncompressed_kernel_bytes`.
- DTB address = `base + tags_offset`; Ramdisk address = `base + ramdisk_offset`.
- Return `(False, reason)` if `kernel_end > dtb_addr`, `kernel_end > ramdisk_addr`, or `dtb_addr >= ramdisk_addr`.
- Otherwise return `(True, headroom_bytes)` where `headroom_bytes = dtb_addr - kernel_end`.

### Step 3: Implement `check_reserved_memory()`
Check a list of co-processor reserved-memory regions (`name`, `base` [optional if dynamic in pool], `size`, `min_required_size`, `in_pool`):
1. Reject any region where `size < min_required_size` (catches `adsp_mem = 17 MiB` vs required `24 MiB`!).
2. Reject if the sum of `size` for all regions with `in_pool == True` exceeds `pool_size` (catches `128 MiB` `alloc-ranges` overflow!).
3. For all fixed-address regions (those with a non-`None` `base`), sort by `base` and reject if any two regions overlap (`prev_base + prev_size > next_base`).
4. Return `(True, pool_free_bytes)` if all checks pass, else `(False, reason)`.

### Step 4: Implement `compute_dsi_timings()`
Compute display timing parameters from panel porches and check against `vendor_clock_hz`:
- `htotal = width + hfp + hpw + hbp`
- `vtotal = height + vfp + vpw + vbp`
- `pixel_clock_hz = htotal * vtotal * fps`
- `dsi_bit_clock_hz = (pixel_clock_hz * bpp) / lanes`
- `error_pct = abs(dsi_bit_clock_hz - vendor_clock_hz) / vendor_clock_hz * 100.0`
- `matches = error_pct <= tolerance_pct` (default `1.0%`)

**Checkpoint 2:** Run `python3 test_lab02.py`:
```text
[PASS] Test 1: Boot offset collision checker
[PASS] Test 2: Reserved-memory & PIL pool validator
[PASS] Test 3: MIPI-DSI pixel & bit-clock verifier
ALL LAB 02 CHECKPOINTS PASSED!
```

---

## 4. Common Errors & How to Diagnose Them

| Error / Symptom | Likely Cause | First Diagnostic Check |
| :--- | :--- | :--- |
| `board_buggy.json` boot check passes | Used compressed `kernel_gz_bytes` instead of `uncompressed_kernel_bytes` | Remember the bootloader decompresses `Image.gz` in RAM before booting |
| `dsi_bit_clock_hz` is double or half expected | Divided by `lanes` twice or forgot `* bpp` (`24` bits/pixel) | For `540x960@60Hz` (`710x976`), pixel clock is `41,577,600 Hz` and 2-lane bit clock is `498,931,200 Hz` |

---

## 5. Tinker & Explore (On Your Own Machine or Hardware)

> **[Hardware / Hobbyist Track]**
> - **Inspect real reserved memory on Linux (100% safe):** On any Linux PC or Raspberry Pi, run `sudo cat /proc/iomem | head -n 40` (or `ls /sys/firmware/devicetree/base/reserved-memory/` on an ARM SBC) to see how your kernel carves out firmware RAM regions.
> - **Experiment with display timings:** Copy `fixtures/board_fixed.json` and try calculating the MIPI-DSI bit clock for a `1080×1920 @ 60 Hz` Full HD panel over `2` lanes vs `4` lanes—watch why Full HD smartphones need 4 DSI lanes!
> - **Compare with the full board map:** Cross-check your validator against **Section 1 & Section 4** of [reference/hardware-blueprint.md](../../reference/hardware-blueprint.md).

---

> **[Grad / Honors Extension]**
> Add a **4 KiB / 1 MiB page-alignment check** to `check_reserved_memory()` (TrustZone XPU firewalls on Qualcomm SoCs typically require `1 MiB` (`0x100000`) alignment for PIL regions) and emit an ASCII memory-map bar chart showing used vs. free MiB across `0x80000000..0xE0000000`.

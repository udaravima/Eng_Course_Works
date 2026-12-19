# Lab 04: MIPI RAW10 Bayer Unpacker & V4L2 Streaming Bug Hunt

> **Goal:** Unpack a real MIPI `SGBRG10P` 10-bit packed Bayer camera frame into an RGB image in Python, verify 4-lane MIPI-CSI2 bandwidth math, and fix the real upstream Linux `hi846.c` `+1` return-value leak bug in C.
> **Paired Lesson:** [Module 09: Camera Subsystems, MIPI-CSI2 & V4L2 Media Pipelines](../../modules/09-cameras-mipi-csi2-and-v4l2/lesson.md)
> **Estimated Time:** 75–90 minutes

---

## 1. Before You Begin

- Complete [setup/README.md](../../setup/README.md) (Python 3.10+ and `gcc`/`clang`).
- Work inside `./starter/` before inspecting `./solution/`.

---

## 2. Lab Architecture

```text
lab-04-raw10-and-camera-pipeline/
├── fixtures/
│   └── colorbars_64x16_sgbrg10p.raw   # 64x16 MIPI RAW10 packed GBRG SMPTE color bars (1280 bytes)
├── starter/
│   ├── raw10_tool.py                  # <-- PART A: YOU EDIT THIS FILE (Python)
│   ├── test_raw10.py                  # Automated checkpoint verifier for Part A
│   └── v4l2_stream_sim.c              # <-- PART B: YOU EDIT THIS FILE (C bug hunt!)
└── solution/
    ├── raw10_tool.py
    ├── test_raw10.py
    └── v4l2_stream_sim.c
```

---

## 3. Step-by-Step Tasks

### Part A: MIPI RAW10 Unpacking, Debayering & Bandwidth Math (Python)

#### Step 1: Run the Part A Starter Baseline
```bash
cd starter
python3 test_raw10.py
```
**Checkpoint 1:** All 3 Part A checks report `FAIL` (`NotImplementedError`).

#### Step 2: Implement `compute_csi2_metrics()`, `unpack_raw10_row()`, and `debayer_gbrg_2x2()`
Open `starter/raw10_tool.py`:
1. **`compute_csi2_metrics(width, height, llp, fll, fps, bpp, lanes)`**:
   - `stride_bytes = (width * 5) // 4` (for 10-bit MIPI packed)
   - `frame_bytes = stride_bytes * height`
   - `pixel_rate_hz = llp * fll * fps`
   - `lane_mbps = (pixel_rate_hz * bpp) / lanes / 1e6`
   - `ddr_link_freq_mhz = lane_mbps / 2.0` (remember MIPI-CSI2 is Double Data Rate!)
2. **`unpack_raw10_row(row_bytes, width)`**:
   - Every 5 bytes decode into 4 10-bit pixels (`0..1023`):
     - `p0 = (b0 << 2) | (b4 & 0x03)`
     - `p1 = (b1 << 2) | ((b4 >> 2) & 0x03)`
     - `p2 = (b2 << 2) | ((b4 >> 4) & 0x03)`
     - `p3 = (b3 << 2) | ((b4 >> 6) & 0x03)`
3. **`debayer_gbrg_2x2(pixels_2d)`**:
   - In **`GBRG`** Bayer order, every `2×2` block has:
     - Top-left `(y, x)` = `G1`, Top-right `(y, x+1)` = `B`
     - Bottom-left `(y+1, x)` = `R`, Bottom-right `(y+1, x+1)` = `G2`
   - Convert 10-bit channels (`0..1023`) to 8-bit (`>> 2`), averaging `(G1 + G2) // 2` for green, producing a `(height // 2) × (width // 2)` RGB image!

**Checkpoint 2:** Run `python3 test_raw10.py`:
```text
[PASS] Test 1: 8 MP 4-lane CSI2 bandwidth & stride math
[PASS] Test 2: MIPI RAW10 (5 bytes -> 4 pixels) row unpacker
[PASS] Test 3: GBRG debayering matches all 8 SMPTE color bars (wrote colorbars_out.ppm)
ALL LAB 04 PART A CHECKPOINTS PASSED!
```
*(You can open `colorbars_out.ppm` in any image viewer to see the decoded color bars!)*

---

### Part B: Upstream Linux `hi846.c` `+1` Return-Value Leak Bug Hunt (C)

#### Step 3: Compile & Run the Buggy V4L2 Pipeline Simulation
```bash
cd starter
cc -Wall -Wextra -o v4l2_stream_sim v4l2_stream_sim.c
./v4l2_stream_sim
```
**Checkpoint 3:** You see the exact real-world failure cascade from Module 09:
```text
[hi846] hi846_set_ctrl(): pm_runtime_get_if_in_use() returned +1
[v4l2]  __v4l2_ctrl_handler_setup(): aborting on non-zero ret = +1
[hi846] hi846_start_streaming(): aborted BEFORE writing REG_MODE_SELECT=1!
[camss] v4l2_subdev_call(s_stream, 1) returned +1 (not < 0 -> assuming success!)
[camss] ERROR: qcom-camss 1b34000.camss: VFE sof timeout (0 frames received)
[FAIL] Lab 04 Part B: streaming failed!
```

#### Step 4: Fix the 3-Line Bug in `hi846_set_ctrl()`
Open `starter/v4l2_stream_sim.c`, find `hi846_set_ctrl()`, check for `ret < 0`, and reset **`ret = 0;`** immediately after checking `pm_runtime_get_if_in_use()`. Recompile and re-run `./v4l2_stream_sim`.

**Checkpoint 4:**
```text
[PASS] Lab 04 Part B: hi846 streaming active -> captured 5/5 frames @ 30.0 fps!
```

---

## 4. Common Errors & How to Diagnose Them

| Error / Symptom | Likely Cause | First Diagnostic Check |
| :--- | :--- | :--- |
| Red and Blue color bars are swapped (Red bar looks Blue!) | Swapped `B` and `R` positions in `GBRG` (`RGGB` vs `GBRG`) | Row 0 is `G, B, G, B...`; Row 1 is `R, G, R, G...` |
| `ddr_link_freq_mhz` is `720.0` instead of `360.0` | Forgot to divide per-lane Mbps by `2` for DDR clock | MIPI transfers 2 bits per clock cycle (rising + falling edge) |
| Part B still prints `VFE sof timeout` | Checked `if (ret < 0)` without resetting `ret = 0` when `ret == +1` | Print `ret` right before `return ret;` in `hi846_set_ctrl()` |

---

## 5. Tinker & Explore (On Your Own Machine or Hardware)

> **[Hardware / Hobbyist Track]**
> - **Open your decoded image:** After Checkpoint 2 writes `colorbars_out.ppm`, open it with any image viewer (`eog`, `feh`, Preview, or VS Code) — then deliberately swap `R` and `B` in `debayer_gbrg_2x2()` (`RGGB` vs `GBRG`) to see what a wrong Bayer-order bug looks like visually!
> - **Inspect a real V4L2 camera on your machine (100% safe):** On Linux (laptop webcam or Raspberry Pi CSI camera), run `v4l2-ctl --list-devices` and `v4l2-ctl --list-formats-ext` to inspect real pixel formats, resolutions, and frame rates.
> - **Explore the real dual-camera blueprint:** Compare your `8 MP` 4-lane math (`360 MHz` DDR, `9,987,840 B/frame`) with the full rear/front camera pinout table in **Section 5** of [reference/hardware-blueprint.md](../../reference/hardware-blueprint.md).

---

> **[Grad / Honors Extension]**
> Upgrade `debayer_gbrg_2x2()` into a **full-resolution bilinear debayerer** (preserving all `64×16` pixels instead of halving to `32×8` by interpolating missing R/G/B neighbors around every pixel) and measure the runtime difference on a synthetic `3264×2448` 8 MP frame to experience firsthand why CPU SoftISP lags behind GPU shaders on embedded CPUs!

# Capstone Project — Automated ARM64 Board Bring-Up & Hardware Health Auditor

> **Goal:** Combine the forensics, memory-map verification, display/camera bandwidth math, and C driver debugging skills from Modules 01–09 into one cohesive, automated **Board Bring-Up Pre-Flight Auditor** that runs on any laptop.

---

## Project Brief

Before flashing a mainline Linux kernel onto a new ARM64 board (or accepting a pull request modifying a board's Device Tree, kernel config, or partition layout), engineers want an automated **Pre-Flight Auditor** (`board_auditor.py` + optional C driver self-test runner) that ingests a board bundle directory and outputs a clear **PASS / FAIL** hardware readiness report.

You will design, implement, test, and document this auditor using synthetic board bundles (one valid ARM64 board bundle and at least two intentionally broken board bundles containing real failure modes from this course).

---

## Requirements

### Core Requirements (Undergraduate Track)
1. **Boot Chain & GPT Safety Audit:**
   - Parse binary `aboot` and `tz` ELF headers and verify 64-bit `AArch64` boot eligibility.
   - Validate a proposed GPT partition layout (confirming zero sacred partitions are modified/overlapped, and verifying `/boot` is `>= 16 MiB` and `ext2`-compatible).
2. **Memory Map, Boot Offsets & Media Math Audit:**
   - Verify uncompressed kernel + `--tags_offset` + `--ramdisk_offset` have positive headroom.
   - Validate `reserved-memory` regions (`mpss`, `adsp`, `wcnss`, `venus`, `ramoops`) for zero overlaps, minimum firmware sizes, and `1 MiB` TrustZone XPU alignment.
   - Cross-check both **MIPI-DSI** display timings (`<= 1%` clock error) and **MIPI-CSI2** camera lane DDR link frequencies (`2-lane` and `4-lane` modes).
3. **Structured Report & Automated Test Suite:**
   - Emit both a human-readable terminal table and a machine-readable JSON report (`--json`).
   - Return exit code `0` on a healthy board bundle and non-zero on any failure.
   - Include a reproducible test script (`test_auditor.py`) testing at least 1 healthy bundle and 4 distinct failure injections (32-bit `tz`, interleaved sacred GPT partition, `adsp_mem` overflow, and uncompressed kernel DTB overwrite), plus a clear `README.md`.

### Hardware / Hobbyist Track (`[Hardware / Hobbyist Track]`)
If you have a spare Linux ARM64 phone, Raspberry Pi, or USB-to-I2C adapter and want a hands-on hardware capstone instead of (or alongside) the laptop auditor, choose one of these real-world maker/kernel projects:
1. **End-to-End Board Bring-Up & Sensor Telemetry Dashboard:** Follow [reference/reproduction-cookbook.md](../reference/reproduction-cookbook.md) + [reference/hardware-api-cookbook.md](../reference/hardware-api-cookbook.md) to bring up a board (or Raspberry Pi + I2C sensor breakout), then build a containerized telemetry service (with 80% battery charge-hold if battery-powered) serving live camera snapshots, IIO accelerometer/light readings, and thermal metrics.
2. **Power Profiling & `s2idle` Sleep Audit:** Using live fuel-gauge microamp telemetry (`/sys/class/power_supply/*/current_now`), measure active vs. screen-off vs. `s2idle` power draw in mW, identify residual wakeup sources or always-on regulators, and document concrete power reductions.
3. **Open Kernel Driver & Upstreaming Project:** Tackle a real upstream-ready driver enhancement from this architecture—such as reading factory OLED MTP calibration bytes (`0xC8`) for per-nit gamma interpolation, splitting a monolithic PMIC driver into a clean `drivers/mfd/` + child cells with YAML bindings (`dt_binding_check`), or adding Contrast-Detection Autofocus (CDAF) driving a `V4L2_CID_FOCUS_ABSOLUTE` lens subdev.

### Honors / Graduate Requirements (`[Grad / Honors Extension]`)
1. **Live Telemetry / `dmesg` Log Analyzer:** Add a log-parsing module that scans a sample `dmesg` text file and flags classic bring-up warnings automatically (`clk: Disabling unused clocks` without DRM bind, `VFE sof timeout`, `-EPROBE_DEFER` left unresolved, `NULL pointer dereference` in `ramoops`, and suspiciously large negative `power_supply` error codes like `-441000`).
2. **Fault-Injection Benchmark & Driver Regression Suite:** Integrate a compiled C driver regression test (extending Lab 03 & Lab 04) into your auditor so both static board metadata and driver C semantics are verified in one CI command.
3. **Short Architectural Design Note (`DESIGN.md`):** Document the invariants checked, false-positive/false-negative trade-offs, and one real-world bring-up problem (such as aftermarket display ID spoofing) that static checks *cannot* catch without live physical telemetry.

---

## Self-Grading Rubric

| Criterion | Needs Work (0–1) | Proficient — Undergrad Core (2) | Exemplary — Honors / Grad (3) |
| :--- | :--- | :--- | :--- |
| **Correctness** | Misses overlaps, uses compressed kernel size, or crashes on malformed input | Passes all 4+ core board checks and rejects every injected fault accurately | Adds `dmesg` anomaly detection + integrated C driver checks with edge-case handling |
| **Engineering Clarity** | Monolithic script, magic numbers, undocumented units | Clean modular functions, clear units (`MiB`, `Hz`, `sectors`), reproducible CLI | Clean package layout, typed interfaces, JSON schema, and crisp `DESIGN.md` trade-offs |
| **Observability & Verification** | Manual guesswork only | Automated test suite covering healthy + failing fixtures with clear diagnostics | Includes negative tests, exact byte/MHz deltas in error messages, and CI-ready exit codes |

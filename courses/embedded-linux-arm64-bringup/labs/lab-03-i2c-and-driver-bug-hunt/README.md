# Lab 03: Simulated I2C Fuel Gauge, Touchscreen & `s2idle` Suspend Bug Hunt

> **Goal:** Compile a pure-C kernel-driver simulation on your laptop, watch **three real Linux kernel bugs** fail with realistic `dmesg` / `evtest` / `ramoops` telemetry, and fix all three bugs cleanly.
> **Paired Lesson:** [Module 05: I2C Buses, PMIC/Touch Drivers & Kernel Bug Hunting](../../modules/05-i2c-pmic-input-and-debugging/lesson.md)
> **Estimated Time:** 75–90 minutes

---

## 1. Before You Begin

- Complete [setup/README.md](../../setup/README.md) (`gcc` or `clang` required).
- Edit **only** `./starter/drivers.c`. Do not peek at `./solution/drivers.c` until you have tried diagnosing each failure from its telemetry!

---

## 2. Lab Architecture

```text
lab-03-i2c-and-driver-bug-hunt/
├── common/
│   ├── sim_kernel.h        # Minimal mock Linux I2C + input + power_supply APIs
│   └── test_drivers.c      # Automated test harness (captures SIGSEGV like ramoops!)
├── starter/
│   └── drivers.c           # <-- YOU EDIT THIS FILE (contains 3 real bugs!)
└── solution/
    └── drivers.c           # Reference fixed drivers
```

---

## 3. Step-by-Step Tasks

### Step 1: Compile and Run the Buggy Starter Drivers
```bash
cd starter
cc -Wall -Wextra -I../common -o test_drivers ../common/test_drivers.c drivers.c
./test_drivers
```
**Checkpoint 1:** You should see all three realistic hardware failures reproduce right on your laptop:
- **Test 1 (Fuel Gauge):** Fails with `driver failed to report 'current_now': -441000` (even though `-441 mA` is a completely normal discharging battery!).
- **Test 2 (Touchscreen):** `BTN_TOUCH` fires, yet coordinates stay stuck at `(33, 264)` instead of `(270, 480)`.
- **Test 3 (`s2idle` Suspend):** Triggers a real `SIGSEGV` (NULL pointer dereference inside `imagis_suspend()`), caught by the harness just like `/sys/fs/pstore/console-ramoops-0`!

### Step 2: Fix Bug #1 — Fuel Gauge Return Value vs. `-errno` (`sm5703_fg_read_current`)
Inspect `sm5703_fg_get_current_ua()` and `sm5703_fg_get_property()` in `starter/drivers.c`:
1. Notice how `sm5703_fg_get_current_ua()` returns the signed microamp value directly as `int`, so discharging (`-441000 µA`) fails `if (ret < 0) return ret;`!
2. Refactor `sm5703_fg_get_current_ua()` to return `0` on success (or `-errno` on I2C failure) and write the signed microamp reading into an output pointer `int *out_ua`.
3. Also verify that `sm5703_fg_decode_voltage_mv()` accurately decodes `3.8` fixed-point voltage (`0x0440` → `4250 mV`).

**Checkpoint 2:** Recompile and run `./test_drivers`. Test 1 prints `[PASS]`.

### Step 3: Fix Bug #2 — Touchscreen Missing `BIT(27)` Burst-Access Flag
Inspect `imagis_read_touch_coords()` in `starter/drivers.c`:
1. Currently it reads `IST3038C_REG_TOUCH_COORD` (`0xB00B0108`).
2. On IST3038H firmware, the chip only returns live finger coordinates when **`IST3038H_BURST_ACCESS` (`1U << 27`, `0x08000000`)** is OR'd onto the register address (`0xB80B0108`).
3. Update the register read command and re-run `./test_drivers`.

**Checkpoint 3:** Test 2 now prints `[PASS]` with live coordinates `(270, 480)`.

### Step 4: Fix Bug #3 — Upstream `s2idle` Suspend NULL-Pointer Dereference
Inspect `imagis_probe()` and `imagis_suspend()` in `starter/drivers.c`:
1. `imagis_suspend()` calls `struct imagis_ts *ts = i2c_get_clientdata(client);` and disables `ts->input_dev->enabled = 0`.
2. Why did `ts` come back `NULL`? Because `imagis_probe()` never called `i2c_set_clientdata(client, ts);`!
3. Add that single missing line in `imagis_probe()`, recompile, and run `./test_drivers`.

**Checkpoint 4:** All three tests pass with zero compiler warnings:
```text
[PASS] Test 1: SM5703 fuel gauge voltage (4250 mV) & discharging current (-441000 uA)
[PASS] Test 2: IST3038H touchscreen burst coordinates (270, 480)
[PASS] Test 3: s2idle suspend & resume without NULL dereference
ALL LAB 03 CHECKPOINTS PASSED!
```

---

## 4. Common Errors & How to Diagnose Them

| Error / Symptom | Likely Cause | First Diagnostic Check |
| :--- | :--- | :--- |
| Compiler warns about `1 << 27` signed shift | Used signed `1` instead of unsigned `1U << 27` | Use `(1U << 27)` for bitmasks in C |
| Test 1 passes on charging (`+500000`) but fails on `-441000` | Still checking `if (ua < 0)` on the output value instead of `if (ret < 0)` on the I2C status | Separate `int ret` (error status) from `int ua` (measurement) |
| Test 3 still catches `SIGSEGV` | Passed wrong pointer or forgot `i2c_set_clientdata(client, ts)` before returning `0` | Print `i2c_get_clientdata(client)` at the end of `imagis_probe()` |

---

## 5. Tinker & Explore (On Your Own Machine or Hardware)

> **[Hardware / Hobbyist Track]**
> - **Read your own laptop's live battery telemetry (100% safe):** On Linux, run `cat /sys/class/power_supply/BAT*/uevent` while plugged in vs. unplugged—notice how `POWER_SUPPLY_CURRENT_NOW` or `POWER_SUPPLY_STATUS` changes sign/state just like `sm5703_fg`!
> - **Watch live Linux input events:** Run `sudo evtest` on a Linux laptop or Raspberry Pi touchscreen/touchpad and tap with 1 vs. 2 fingers to see `BTN_TOUCH`, `ABS_MT_TRACKING_ID`, and `ABS_MT_POSITION_X/Y` in real time.
> - **Probe a real I2C bus (Raspberry Pi / USB-to-I2C):** Connect any \$3 I2C sensor (e.g., `BMP280` or `MPU6050`) and run `i2cdetect -y 1` to discover its 7-bit address, matching **Sections 2 & 3** of [reference/hardware-blueprint.md](../../reference/hardware-blueprint.md).

---

> **[Grad / Honors Extension]**
> Add a **4th test** to your local harness simulating **Bug #9 (ABOV A96T316AU I2C framing)**: create a mock I2C controller that rejects combined `REPEATED-START` (`i2c_smbus_read_byte_data`) with `0x00` and only returns firmware version `0x0b` when called via two separate `STOP`-terminated transfers (`i2c_write_reg()` followed by `i2c_read_byte()`) after a `>= 150 ms` boot delay.

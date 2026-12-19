# Check Yourself — Module 05

Answer these questions in your own words **before** opening the reference answers.

---

### Question 1 (Core Intuition)
During touchscreen bring-up, `evtest` printed `BTN_TOUCH` (down/up) every time you tapped the glass, yet `ABS_MT_POSITION_X` and `ABS_MT_POSITION_Y` never changed. Why did that single observation immediately rule out a bad power rail, broken I2C bus, or wrong interrupt GPIO?

<details>
<summary>Show Reference Answer</summary>

For `BTN_TOUCH` to fire on each tap, the touchscreen chip *had* to be powered on, its interrupt GPIO *had* to trigger Linux's IRQ handler, and the I2C bus *had* to successfully read the chip's interrupt-status register. That immediately narrowed the fault to the **coordinate register read** itself (missing the `BIT(27)` burst-access flag on `0xB00B0108`).

</details>

---

### Question 2 (Boundary / Trap Check)
A student writes `int read_battery_current_ua(struct i2c_client *c)` which returns `-EIO` (`-5`) on bus failure and the battery current in microamps on success. Why does this function work while the phone is plugged in (`+500000`), yet break the moment you unplug the USB cable?

<details>
<summary>Show Reference Answer</summary>

When unplugged, the battery **discharges**, so the physical current is **negative** (for example, `-441000 µA`). Any caller checking `if (ret < 0)` to detect errors mistakes `-441000` for an error code and aborts! Always separate status (`return 0` or `-errno`) from signed measurements (`int *out_ua`).

</details>

---

### Question 3 (Hardware Abstraction Check)
Why is defining a 3×3 `mount-matrix` in the Device Tree better than negating `x`, `y`, and `z` inside the Linux accelerometer C driver?

<details>
<summary>Show Reference Answer</summary>

The same accelerometer chip (`st,lis2hh12`) is soldered at different physical angles across hundreds of different phone and tablet motherboards. Putting the board-specific rotation in the Device Tree `mount-matrix` keeps one clean, reusable C driver for all devices while letting userspace (`iio-sensor-proxy`) read the exact physical orientation automatically.

</details>

---

### Question 4 `[Grad / Honors Extension]`
In the `s2idle` suspend bug (`Unable to handle kernel NULL pointer dereference at virtual address 0000000000000010` inside `imagis_suspend`), why was the faulting address `0x10` rather than `0x00`?

<details>
<summary>Show Reference Answer</summary>

`i2c_get_clientdata(client)` returned `NULL` (`0x0000000000000000`) because `probe()` never called `i2c_set_clientdata()`. When `imagis_suspend()` dereferenced a struct field `ts->input_dev` located 16 bytes (`0x10`) past the start of `struct imagis_ts`, the CPU computed `NULL + 0x10 = 0x0000000000000010` and faulted on that exact offset.

</details>

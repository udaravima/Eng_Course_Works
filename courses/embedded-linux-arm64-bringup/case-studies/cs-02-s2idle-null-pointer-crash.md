# CS-02: The Silent Sleep Freeze Caught with `ramoops`

## 1. Context & Setup
With display, Wi-Fi, and touchscreen all working, we tested low-power `s2idle` suspend/resume (`rtcwake -m mem -s 5`) on a sealed smartphone with no soldered UART serial console.

## 2. The Symptom
Every time the phone tried to enter `s2idle` sleep—whether triggered manually or by desktop idle timeout—the screen went black and the device **froze permanently**, requiring a forced power-button reset.

## 3. The Misleading Clue
On Qualcomm ARM64 devices, suspend hangs are famously blamed on TrustZone (`PSCI`), clock trees, Wi-Fi `wcn36xx` firmware sleep handshakes, or PMIC regulator shutdown ordering. Guessing among 40 drivers without logs could have wasted days.

## 4. Telemetry & Ground Truth
Instead of guessing, we enabled persistent RAM logging (`ramoops` reserved memory + `CONFIG_PSTORE_CONSOLE=y` + `console_suspend=N` on the kernel command line), triggered `rtcwake -m mem -s 5`, forced a warm reboot, and read `/sys/fs/pstore/console-ramoops-0`:

```text
Unable to handle kernel NULL pointer dereference at virtual address 0000000000000010
pc : imagis_suspend+0x1c/0x80
```

In one reboot, `pstore` handed us the exact crashing function (`imagis_suspend`) and the exact struct offset (`0x10`)!

## 5. Root Cause & Fix
Inspecting upstream `drivers/input/touchscreen/imagis.c`:
1. `imagis_suspend()` ran `struct imagis_ts *ts = i2c_get_clientdata(client);` and immediately accessed `ts->input_dev` (located at byte offset `0x10` in `struct imagis_ts`).
2. **`imagis_probe()` had never called `i2c_set_clientdata(i2c, ts);`!** So `client->dev.driver_data` was `NULL` on every suspend.

Adding the single line `i2c_set_clientdata(i2c, ts);` in `imagis_probe()` fixed `s2idle` completely (`90 ms` suspend, `185 ms` resume, RTC & Power wake working reliably).

## 6. Try It Yourself
Run **Test 3** in [Lab 03 (`labs/lab-03-i2c-and-driver-bug-hunt`)](../labs/lab-03-i2c-and-driver-bug-hunt/README.md), where the test harness catches the real `SIGSEGV` inside `imagis_suspend()` just like `ramoops`.

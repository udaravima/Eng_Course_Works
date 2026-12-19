# CS-04: When Discharging Your Battery Looks Like an I/O Error

## 1. Context & Setup
A custom Linux `power_supply` battery fuel gauge driver (`sm5703_fg.c` on bit-banged I2C `0x71`) reported live battery percentage, voltage, and signed current (`current_now`, where positive = charging and negative = discharging).

## 2. The Symptom
While plugged into USB (charging), battery telemetry worked fine. The moment the USB cable was unplugged, `dmesg` flooded with errors and userspace (`upower`) lost current readings:
```text
power_supply sm5703-battery: driver failed to report `current_now' property: -441000
```

## 3. The Misleading Clue
At first glance, `driver failed to report 'current_now'` looks like an I2C communication failure triggered by unplugging USB power (e.g., an unstable voltage rail or bus lockup).

## 4. Telemetry & Ground Truth
Look closely at the error number printed by the kernel: **`-441000`**!
Linux error codes (`-errno`) only go from `-1` (`-EPERM`) to roughly `-133` (or `-517` for `-EPROBE_DEFER`). There is no Linux error number `-441000`—that exact number was **`-441 mA` (`-441,000 µA`)**, the real physical discharging current of the phone!

## 5. Root Cause & Fix
The helper function had signature `static int sm5703_fg_get_current_ua(struct i2c_client *client)` and returned *either* `-errno` on I2C failure *or* the signed microamp value on success. Its caller checked:
```c
ret = sm5703_fg_get_current_ua(fg->client);
if (ret < 0)
    return ret;   /* Treated every discharging current as an error! */
```
**Principled C API fix:** Never overload a signed return value with both error codes and signed physical quantities (current, temperature, acceleration). Return `0` / `-errno` as the function status and pass an explicit output pointer:
```c
static int sm5703_fg_get_current_ua(struct i2c_client *client, int *out_ua);
```

## 6. Try It Yourself
Run **Test 1** in [Lab 03 (`labs/lab-03-i2c-and-driver-bug-hunt`)](../labs/lab-03-i2c-and-driver-bug-hunt/README.md) to trigger `-441000` live and verify both valid discharging readings and real `-EIO` bus-error propagation.

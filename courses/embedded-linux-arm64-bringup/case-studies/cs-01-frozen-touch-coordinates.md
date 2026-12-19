# CS-01: The Touchscreen That Fired Taps Without Moving

## 1. Context & Setup
An ARM64 phone running mainline Linux booted to its Wayland mobile lock screen cleanly. The touchscreen controller (**Imagis `IST3038H`** on hardware I2C bus `0x50`, IRQ GPIO 65) probed without errors using mainline Linux's existing `drivers/input/touchscreen/imagis.c` driver.

```mermaid
flowchart LR
    FINGER["Finger Tap on Glass"] --> IC["IST3038H IC (0x50)"]
    IC -->|"IRQ (GPIO 65)"| DRV["imagis.c IRQ Handler"]
    DRV -->|"1. Read 0xB00B0104 (status)"| OK["OK: Finger count = 1"]
    DRV -->|"2. Read 0xB00B0108 (coords)"| STUCK["Stale data -> stuck at (33, 264)!"]
```

## 2. The Symptom
The lock screen rendered sharply, but tapping any PIN digit did nothing—the UI looked completely frozen to touch.

## 3. The Misleading Clue
At first glance, it looked like a classic Device Tree or Wayland configuration issue: wrong touch resolution (`touchscreen-size-x/y`), missing power rail, wrong interrupt edge trigger, or a broken compositor input mapping.

## 4. Telemetry & Ground Truth
Running `evtest /dev/input/event4` and tapping different corners of the glass exposed the truth in five seconds:
- Every tap emitted `BTN_TOUCH` (`1` on press, `0` on release) and a new `ABS_MT_TRACKING_ID`.
- **Yet `ABS_MT_POSITION_X` stayed `33` and `ABS_MT_POSITION_Y` stayed `264` on every tap, anywhere on the screen!**

That single trace ruled out power, I2C wiring, GPIO IRQ, and Wayland all at once: the chip *was* interrupting Linux and responding over I2C, but the coordinate bytes read back were stale header bits (`0x81021108`).

## 5. Root Cause & Fix
Comparing mainline `drivers/input/touchscreen/imagis.c` against the vendor's reference driver revealed that **IST3038H** firmware only shifts live touch coordinates out of its HIB register buffer when the **burst-access flag (`BIT(27)`, `0x08000000`)** is set on the coordinate command address (`0xB00B0108 | BIT(27) = 0xB80B0108`) and multi-finger offset indexing (`protocol_b = true`) is enabled.

Adding `.touch_coord_cmd = IST3038C_REG_TOUCH_COORD | IST3038H_BURST_ACCESS` and `.protocol_b = true` in `imagis_3038h_data` immediately restored smooth multi-touch across the entire glass.

## 6. Try It Yourself
Compile and run **Test 2** in [Lab 03 (`labs/lab-03-i2c-and-driver-bug-hunt/starter/drivers.c`)](../labs/lab-03-i2c-and-driver-bug-hunt/README.md) to observe the stuck `(33, 264)` coordinate read and verify the `BIT(27)` fix.

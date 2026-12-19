# CS-05: The Aftermarket Screen That Spoofed an OLED ID

## 1. Context & Setup
A community DRM panel driver for a 540×960 Super AMOLED panel (`EA8061S_AMS498QV01`) sent all 62 calibrated AID/ELVSS/Gamma MIPI-DSI brightness steps cleanly. Other developers with the exact same phone model confirmed smooth brightness dimming from 5 nit to 360 nit.

## 2. The Symptom
On our secondhand test unit, writing values from `0` to `255` to `/sys/class/backlight/1a94000.dsi.0/brightness` succeeded with zero MIPI-DSI errors—yet the screen brightness **never visibly changed at all**.

## 3. The Misleading Clue
Because `fastboot getvar lk2nd:panel` reported the exact OEM OLED string (`EA8061S_AMS498QV01`) and DSI register `0x04` returned the exact OEM panel ID (`40 00 02`), it looked like a Linux driver bug: wrong high-speed vs. low-power DSI mode, missing gamma latch command (`0xF7`), or a missing regulator.

## 4. Telemetry & Ground Truth
Two physical observations shattered the software-bug hypothesis:
1. **Dark-room black-pixel test:** Displaying a solid `#000000` black screen showed a faint, uniform white glow behind the glass. True AMOLED pixels emit **zero** light when black—only a backlit **LCD/TFT** panel glows behind black pixels!
2. **Stock Android bootlog (`0xC8` MTP readback):** Inspecting the phone's factory OLED MTP calibration register (`0xC8`, 33 bytes) showed **all zeros (`00 00 ... 00`)**, whereas genuine factory OLED glass stores unique per-panel calibration bytes.

## 5. Root Cause & Fix
The secondhand phone had been repaired years earlier with a **third-party aftermarket TFT LCD replacement screen**. Its flex-cable bridge chip intentionally spoofs the factory OLED ID (`0x400002`) so stock Android accepts it, while ignoring OLED-only AID (`0xB2`) dimming commands.

**Engineering lesson:** Always verify physical hardware identity on secondhand test boards before burning hours rewriting a working driver. Keep the clean upstream OLED driver intact (so genuine OEM panels dim properly), and verify that display power-off (`unprepare()`) cleanly cuts the `3.0 V` rail so the replacement screen still sleeps cleanly.

## 6. Try It Yourself
Review the MIPI-DSI timing verifier in [Lab 02 (`labs/lab-02-memory-map-and-dsi-validator`)](../labs/lab-02-memory-map-and-dsi-validator/README.md) and answer Question 3 in [Module 04 Check Yourself](../modules/04-display-and-gpu/check-yourself.md).

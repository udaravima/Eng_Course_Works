# CS-01: The Sound Card That Played Musical Chairs

## 1. Context & Setup
Our modem audio bridge (`modemaudio`) runs on a UNISOC ARMv7l cellular modem and opens the cellular voice ALSA device (`saudiolte`) using TinyALSA. During initial bring-up, `saudiolte` appeared at ALSA `card2`, so the daemon hardcoded `card = 2`.

## 2. The Symptom
After a clean modem reboot, incoming and outgoing cellular calls connected, rang, and answered normally—yet **both parties heard complete silence**.

## 3. The Misleading Clue
Because call setup, AT commands, and Asterisk ARI all reported `ACTIVE` and `BRIDGED`, it looked like a broken AudioSocket TCP tunnel (`adb forward`), an Asterisk codec mismatch, or muted DSP mixer gains.

## 4. Telemetry & Ground Truth
Inspecting `/proc/asound/card*/id` on the modem exposed the problem in three seconds:
```text
/proc/asound/card0/id: sprdphone
/proc/asound/card2/id: saudiovoip
/proc/asound/card3/id: saudiolte
```
On the previous boot, `saudiolte` had been `card2` and `saudiovoip` had been `card3`. After rebooting, the two kernel drivers finished probing in the opposite order and **swapped card numbers**! `modemaudio` had opened `card2` (`saudiovoip`) and was streaming silence into an unused VoIP device.

## 5. Root Cause & Fix
Linux ALSA card numbers are assigned in whatever order drivers finish probing at boot—they are **not** stable hardware identities.

We replaced hardcoded `card = 2` with `find_saudiolte()`, which scans `/proc/asound/card0/id` through `/proc/asound/card7/id` and opens whichever card's ID string equals `"saudiolte"`.

## 6. Try It Yourself
Run `test_find_alsa_card_handles_boot_swap` in [Lab 01 (`labs/lab-01-abi-and-storage-inspector/README.md`)](../labs/lab-01-abi-and-storage-inspector/README.md).

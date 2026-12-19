# CS-02: The 4-Slot Shared-Memory Ring That Wedged the Modem

## 1. Context & Setup
On the UNISOC modem, the ARM CPU talks to the cellular baseband DSP through **SIPC `sblock`** shared-memory rings: `sblock 5-10` (control/mixer commands) and `sblock 5-12` (playback PCM). Both rings hold only **4 descriptors (`txpool_count: 4`)**.

## 2. The Symptom
The first cellular phone call worked cleanly. On the second or third call, playback audio suddenly died permanently—the remote mobile heard nothing until the entire modem was rebooted (`adb reboot`).

## 3. The Misleading Clue
Early on, calling `pcm_close()` on teardown occasionally hung, so an earlier fix had skipped `pcm_close()`, fired 5 rapid `mixer_ctl_set_value(..., 0)` calls, and called `_exit(0)` immediately to let the kernel close file descriptors. That looked clean in userspace because `modemaudio` exited in 1 millisecond!

## 4. Telemetry & Ground Truth
Reading kernel logs (`dmesg`) and physical ring counters (`/sys/kernel/debug/sipc/sblock`) revealed the real failure:
```text
sblock_get 5-10 is empty! (-61)
saudio: pcm_close timeout (-62)
sblock 5-12: txpool_count: 0   <-- All 4 playback slots leaked!
```
1. Firing 5 mixer writes in <1 ms overflowed the 4-slot `sblock 5-10` ring (`-61`, `ENODATA`).
2. Calling `_exit(0)` closed the still-running PCM streams *after* the mixer routes had already been torn down and while `5-10` was full, causing `pcm_close` to time out (`-62`, `ETIME`) and leak all 4 slots in `sblock 5-12`.

## 5. Root Cause & Fix
Hardware teardown must follow **dependency order** and **pace bounded rings**:
1. Call `pcm_stop(g_pb)` and `pcm_stop(g_cap)` *first* while mixer routes are still active, then sleep **20 ms** (`TRIGGER_STOP` returns `0`).
2. Reset each mixer control to `0` with a **10 ms** pause between calls so `sblock 5-10` never runs out of slots.
3. Verify `txpool_count: 4` on `sblock 5-10` and `5-12` after every call.

## 6. Try It Yourself
Run and fix `teardown_modem_audio()` in [Lab 04 (`labs/lab-04-audiosocket-and-goertzel-dtmf/README.md`)](../labs/lab-04-audiosocket-and-goertzel-dtmf/README.md) to observe `-61`/`-62` errors and verify the ordered, paced fix.

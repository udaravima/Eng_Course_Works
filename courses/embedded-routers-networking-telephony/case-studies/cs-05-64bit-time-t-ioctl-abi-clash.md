# CS-05: The Modern Compiler That Broke an Old Kernel's `ioctl`

## 1. Context & Setup
To run `modemaudio` on our UNISOC ARMv7l modem (which runs a frozen **Linux 4.4.83** kernel), we cross-compiled it statically on a modern Ubuntu 24.04 laptop using `arm-linux-gnueabihf-gcc -static`.

## 2. The Symptom
The binary compiled with zero warnings, transferred cleanly over ADB, and started on the modem—yet **every single ALSA PCM `ioctl()` call failed immediately** with `ENOTTY` ("Inappropriate ioctl for device") or `EINVAL`.

## 3. The Misleading Clue
Because the binary executed normally (`--help` worked, `fopen()` worked), it looked like `/dev/snd/pcmC2D0c` had wrong permissions, TinyALSA was opening the wrong device node, or the vendor kernel had disabled standard ALSA PCM ioctls.

## 4. Telemetry & Ground Truth
Checking the compiler's predefined macros (`arm-linux-gnueabihf-gcc -dM -E - < /dev/null | grep TIME_BITS`) revealed:
```text
#define _TIME_BITS 64
#define _FILE_OFFSET_BITS 64
```
Because modern Debian/Ubuntu enabled 64-bit `time_t` (`Y2038` mitigation) by default on 32-bit ARM, `sizeof(struct timespec)` doubled from **8 bytes to 16 bytes**. That changed `sizeof(struct snd_pcm_status)` from **108 bytes to 152 bytes**, which changed the `_IOWR('A', 0x20, struct snd_pcm_status)` command integer from `0xC06C4120` to `0xC0984120`—an ioctl number Linux 4.4 had never heard of!

## 5. Root Cause & Fix
Always probe the target kernel's ABI before compiling. Adding `-U_TIME_BITS -U_FILE_OFFSET_BITS` restored classic 32-bit `struct timespec` layout, matching Linux 4.4's `0xC06C4120` command number and bringing ALSA capture and playback online immediately.

## 6. Try It Yourself
Run `test_abi_mismatch_time64_detected` in [Lab 01 (`labs/lab-01-abi-and-storage-inspector/README.md`)](../labs/lab-01-abi-and-storage-inspector/README.md) to compute both hex ioctl numbers yourself.

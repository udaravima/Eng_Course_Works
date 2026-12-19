# Environment Setup — Embedded Linux and ARM64 SoC Bring-Up

> **Goal:** Prepare a clean, reproducible laptop environment so every hands-on lab in this course runs without special hardware.

---

## Required Tools (Laptop Core Track — Works Everywhere)

Every core hands-on lab (`Lab 01` through `Lab 04`) runs locally on Linux, macOS, or Windows WSL2 using only standard developer tools:

| Tool | Minimum Version | Purpose |
| :--- | :--- | :--- |
| **Python 3** | 3.10+ | Running binary parsers, memory-map validators, and RAW10 Bayer unpackers (`Lab 01`, `Lab 02`, `Lab 04`) |
| **GCC or Clang** | GCC 11+ or Clang 14+ | Compiling and running the simulated Linux kernel driver bug-hunt labs (`Lab 03`, `Lab 04`) |
| **Make** | GNU Make 4.0+ | Building lab binaries and running automated checkpoints (optional; single-line `gcc` commands are also given) |
| **Git** | 2.30+ | Tracking your starter edits and comparing diffs |

---

## Installation Steps

### Linux / WSL2 (Ubuntu / Debian)
```bash
sudo apt update
sudo apt install -y python3 gcc make git
```

### macOS
```bash
# Install Apple Command Line Tools (provides clang/gcc, make, git)
xcode-select --install

# Install Python 3 if not already 3.10+
brew install python3
```

---

## Optional Real-Hardware Track & Hobbyist Practice Options

You do **not** need a physical ARM64 smartphone or single-board computer to complete this course. If you are a hobbyist who wants to tinker on real hardware alongside the laptop labs:

| Hardware Option | Approx. Cost | What You Can Practice Safely |
| :--- | :--- | :--- |
| **Your existing Linux laptop / WSL2** | \$0 | Inspect real ELF headers (`readelf -h`), `/proc/iomem`, `/sys/class/power_supply/`, `/dev/video*` webcam V4L2 controls |
| **Raspberry Pi / ARM SBC (Pi Zero 2W, Pi 4, Orange Pi)** | \$15–\$35 | Live Device Tree overlays (`.dts`/`.dtb`), real `i2cdetect`/`i2cget` on breakout sensors, real CSI-2 camera (`libcamera` / `v4l2-ctl`) |
| **USB-to-UART / USB-to-I2C Adapter (CP2102 / FT232H)** | \$5–\$15 | Probe real I2C chips (`0x20`–`0x77`) straight from your laptop with zero risk to a motherboard |
| **Spare unlocked Qualcomm `MSM89xx` Android phone** | \$15–\$40 (used) | Full end-to-end reproduction using [reference/reproduction-cookbook.md](../reference/reproduction-cookbook.md) |

**Hobbyist Safety Guardrails:**
- **100% Safe (Read-Only):** Inspecting `dmesg`, `/sys/`, `/proc/`, `readelf`, `evtest`, `fastboot getvar`, `fastboot boot test.img` (RAM-only), and mounting factory partitions with `-o ro`.
- **Requires Verified Backups First:** Running `sgdisk` to merge partitions, flashing `boot`/`recovery`, or wiring external voltage rails. Never touch `p1`–`p44` (bootloaders, `efs`/IMEI, `modemst1/2`).

If you follow the full Qualcomm ARM64 cross-compilation track on an Ubuntu/Debian Linux host, install:

```bash
sudo apt install -y \
  gcc-aarch64-linux-gnu gcc-arm-linux-gnueabi \
  bc bison flex libssl-dev device-tree-compiler \
  android-sdk-libsparse-utils mkbootimg adb fastboot cpio gzip gdisk
```

| Extra Tool | Why the Real-Hardware Track Needs It |
| :--- | :--- |
| `gcc-arm-linux-gnueabi` | Compiles 32-bit chainloaded bootloaders (`lk2nd`) that run right after a 32-bit vendor bootloader |
| `gcc-aarch64-linux-gnu` | Cross-compiles the 64-bit mainline Linux kernel and Device Trees on an x86_64 laptop |
| `device-tree-compiler` (`dtc`) | Compiles `.dts` text files into binary `.dtb` files (and decompiles `.dtb` back to `.dts`) |
| `mkbootimg`, `adb`, `fastboot` | Packs test kernels and boots them in RAM over USB without writing to flash |

---

## Verification Check

Run this single command from your terminal to confirm your laptop is ready for all four core labs:

```bash
python3 -c 'import sys; assert sys.version_info >= (3, 10), sys.version; print("Python OK:", sys.version.split()[0])' && cc --version | head -n 1 && git --version
```

**Expected output (versions may be newer):**
```text
Python OK: 3.12.3
gcc (Ubuntu 13.3.0-6ubuntu2~24.04) 13.3.0
git version 2.43.0
```

If all three lines print without errors, you are ready to start [Module 01](../modules/01-hardware-discovery-and-safety/lesson.md).

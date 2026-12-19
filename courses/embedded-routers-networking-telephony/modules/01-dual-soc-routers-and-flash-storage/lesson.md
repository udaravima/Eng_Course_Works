# Module 01: Dual-SoC Routers, Flash Storage & Cross-Compilation

> **Goal:** Understand why a cellular router is actually **two separate Linux computers** inside one box, how tiny flash chips store an operating system safely, and how to compile C programs on a laptop so they run cleanly on an older 32-bit chip.

---

## 1. Why This Matters

When you plug in a home 4G/LTE router, it looks like one simple plastic box. Open it up, and you will often find **two completely independent Systems-on-Chip (SoCs)**—each with its own CPU, its own RAM, its own flash storage, and its own Linux kernel—talking over an internal USB wire soldered onto the circuit board!

If you treat the box as one computer, you will hit confusing failures right away:
- Your router runs a modern **Linux 6.12** kernel (`MIPS`), while the cellular modem inside it runs a frozen **Linux 4.4** kernel (`ARM`).
- Upgrading a package on the router can fill up a tiny **3.6 MB** writable flash partition and silently break configuration saves.
- Compiling a C program on a modern laptop can silently produce a binary whose `ioctl()` system calls fail with `ENOTTY` on the modem's older kernel.

---

## 2. Two Computers in One Box

Why do hardware makers put two separate Linux computers inside one router?
1. **Radio certification:** A cellular modem has to pass strict telecom carrier tests. Vendors lock its baseband DSP (Digital Signal Processor — a specialized chip that turns radio waves into voice and data) and its old Linux 4.4 kernel so they never have to re-certify it.
2. **Router flexibility:** Meanwhile, the router chip (like a **MediaTek MT7621**) can run a clean, modern, open-source Linux distribution (**OpenWrt**) for Wi-Fi, routing, firewalls, and home phone switching.

```mermaid
flowchart TB
    subgraph Router["Router SoC: MediaTek MT7621 (MIPS, OpenWrt Linux 6.12)"]
        RCPU["Dual-Core MIPS32 CPU (musl libc)"]
        NOR["16 MB SPI NOR Flash (SquashFS + JFFS2)"]
        EXT["Optional USB Stick (ext4 extroot)"]
        SLIC["Le9641 SLIC (Analog Phone Port)"]
        XHCI["Internal USB Host Controller"]
    end

    subgraph Modem["Modem SoC: UNISOC SL8563 (ARMv7l, Vendor Linux 4.4)"]
        MCPU["ARMv7l CPU (glibc)"]
        NAND["128 MB Raw NAND Flash (UBI / UBIFS)"]
        GAD["USB Composite Gadget (configfs)"]
        DSP["Cellular Baseband DSP + SIM"]
    end

    RCPU --- NOR
    RCPU --- EXT
    RCPU --- SLIC
    RCPU --- XHCI
    XHCI <-->|"Internal USB Traces"| GAD
    GAD --- MCPU
    MCPU --- NAND
    MCPU <-->|"Shared-Memory Ring (SIPC)"| DSP
```

---

## 3. How Embedded Flash Storage Works

Desktop computers use SSDs with built-in controller chips that hide bad sectors and spread out wear. Small routers use **raw flash memory** directly managed by Linux's **MTD** (*Memory Technology Device*) subsystem.

### The Router: 16 MB SPI NOR Flash (`SquashFS` + `OverlayFS`)
Sixteen megabytes is tiny—smaller than a single modern smartphone app. To fit a whole Linux OS into 16 MB, OpenWrt splits the flash into fixed partitions (`mtd0` to `mtd7`) and combines two filesystems:
1. **`SquashFS` (`/rom`):** A tightly compressed, **read-only** filesystem holding the base OS (~9 MB). You can never accidentally corrupt it.
2. **`JFFS2` (`/overlay`):** A small **writable** flash partition (~3.6 MB) holding only the files you changed or added.
3. **`OverlayFS` (`/`):** A Linux trick that stacks `/overlay` on top of `/rom`. When you read a file, Linux checks `/overlay` first and falls back to `/rom`. When you edit a file, Linux copies it into `/overlay` and writes your changes there.

### The Extroot Trap (and Why `/var` Vanishes)
If you want to install a large program like **Asterisk** (a ~15–20 MB phone server), it will not fit in 3.6 MB. OpenWrt solves this with **extroot**: at boot, it mounts an external USB flash drive (`ext4`) as `/overlay` instead of the tiny internal flash.

Two traps catch beginners every time:
- **Trap 1:** On OpenWrt, `/var` is a link to `/tmp`, which lives in **RAM (`tmpfs`)**. Any log or call history saved under `/var` disappears on reboot.
- **Trap 2:** If the USB stick comes loose at boot, the router silently falls back to the 3.6 MB internal flash. If your program writes unlimited logs to `/srv/log`, it will fill the 3.6 MB flash to 100% and prevent saving settings. **Rule:** Always cap persistent logs (for example, a 1 MiB circular limit).

### The Modem: 128 MB Raw NAND (`UBI` / `UBIFS`)
Raw NAND flash is cheaper and larger than NOR flash, but it wears out faster and ships with bad blocks. Linux uses **UBI** (*Unsorted Block Images*) to handle wear leveling and bad blocks, and **UBIFS** as the filesystem on top. On our reference modem, the root filesystem (`/`) is **read-only UBIFS**. That means any security fix applied in RAM (like firewall rules) vanishes if the modem loses power—so the router must re-apply it automatically whenever the modem reconnects over USB.

---

## 4. One USB Wire, Many Virtual Devices (`configfs`)

The internal USB link between the router and the modem carries **many virtual devices at the same time** using Linux's **USB Composite Gadget** framework:
- **Network cards (`usb0`–`usb3`):** High-speed Ethernet-over-USB (`CDC-NCM`) for 4G internet.
- **Serial ports (`ttyUSB0`–`ttyUSB4`):**
  - 3 AT-command ports (`ttyUSB0`, `ttyUSB3`, `ttyUSB4`) for voice calls, LTE dialing, and SMS.
  - 2 vendor diagnostic ports (`ttyUSB1`, `ttyUSB2`).
- **ADB (`functionfs`):** Android Debug Bridge for running shell commands and forwarding TCP ports over USB.

### Two Classic Serial & USB Traps
1. **Stale Unsolicited Data (`+CREG`):** If nobody is reading an AT serial port while the modem joins a cell tower, the modem queues unsolicited status lines like `+CREG: 1` in its serial buffer. When a dialer finally opens the port and sends `ATI` ("who are you?"), it reads `+CREG: 1` instead of the modem's name and crashes with `"Unsupported modem"`. **Fix:** Disable unsolicited reports (`AT+CREG=0`) and flush the input buffer before handshaking.
2. **USB Port Renumbering:** If you turn off the vendor diagnostic daemon (`engpc`) at boot, the modem stops advertising `ttyUSB1` and `ttyUSB2`. On the next boot, the router's kernel shifts `ttyUSB3` and `ttyUSB4` down to `ttyUSB1` and `ttyUSB2`, silently breaking LTE and SMS! **Fix:** Never remove USB gadget functions without updating host rules—or match ports by their stable USB interface number (`bInterfaceNumber`).

---

## 5. Cross-Compilation & The 64-Bit `time_t` ABI Trap

Your laptop is usually **x86_64** (64-bit Intel/AMD). The router is **MIPS (`mipsel_24kc`, `musl` libc)** and the modem is **ARM (`armv7l`, `glibc`)**. Building code on one CPU architecture to run on another is called **cross-compilation**.

- For the **router**, we link dynamically against the OpenWrt SDK's `musl` C library (small and exact-matched).
- For the **modem**, we don't have the vendor's 2018 library headers, so we link **statically** (`-static`)—bundling the C library inside our executable so it runs with zero external dependencies.

### Why a Modern Compiler Breaks an Old 32-Bit Kernel (`Y2038`)
To prevent the **Year 2038 bug** (when a 32-bit signed timestamp overflows), modern Linux toolchains default to **64-bit `time_t`** (`_TIME_BITS=64`) even when compiling for 32-bit ARM.

Here is the causal chain that breaks hardware calls:
1. Linux `ioctl()` commands pack the **byte size of the C struct** right into the 32-bit command number using `_IOWR(type, nr, struct_type)`.
2. The modem's **Linux 4.4** kernel expects `struct snd_pcm_status` with 32-bit `struct timespec` (8 bytes each).
3. A modern compiler with `_TIME_BITS=64` makes `struct timespec` 16 bytes each—changing `sizeof(struct snd_pcm_status)`!
4. The resulting `ioctl()` request number does not match what Linux 4.4 expects, so the kernel rejects every audio call with `ENOTTY` ("inappropriate ioctl").

**The Fix:** Explicitly tell the compiler to use the classic 32-bit ABI when targeting pre-5.6 32-bit kernels:
```bash
arm-linux-gnueabihf-gcc -std=gnu11 -Wall -Wextra -Os -s -static \
    -U_TIME_BITS -U_FILE_OFFSET_BITS -o modemaudio modemaudio.c -lm
```

> **[Hardware / Hobbyist Track]**
> On any OpenWrt router, run `cat /proc/mtd` to inspect the live flash layout and `df -h` to verify whether `/overlay` is on internal JFFS2 or USB extroot. On a Linux PC with `arm-linux-gnueabihf-gcc`, run `file <binary>` after compiling to confirm `ELF 32-bit LSB executable, ARM, statically linked`. See [Hardware Blueprint](../../reference/hardware-blueprint.md) for the full MT7621 + UNISOC flash and USB tables.

> **[Grad / Honors Extension]**
> Linux 5.6 introduced dual-ABI `ioctl` dispatch (`SNDRV_PCM_IOCTL_STATUS` vs. `SNDRV_PCM_IOCTL_STATUS_EXT` with `struct __snd_timespec64`) so 32-bit kernels could serve both 32-bit and 64-bit `time_t` userspace binaries simultaneously. On frozen vendor kernels (Linux 4.4 / 4.9 / 4.14), only the legacy 32-bit command numbers exist. Encoding `sizeof(struct)` inside the `ioctl` number is a deliberate safety mechanism: rejecting an mismatched struct with `ENOTTY` is far safer than silently reading or overwriting past the end of a kernel buffer.

---

## Next Step

1. Answer [check-yourself.md](./check-yourself.md) in your own words.
2. Complete [Lab 01: Embedded ABI & Flash Partition Inspector](../../labs/lab-01-abi-and-storage-inspector/README.md) to verify `ioctl` struct-size math and MTD partition safety in Python.

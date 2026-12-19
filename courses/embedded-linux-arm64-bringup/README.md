# Embedded Linux and ARM64 SoC Bring-Up

> **Track:** Track A — Systems, OS & Embedded Engineering
> **Level:** Undergraduate Core (Zero Prior Domain Knowledge) + Hardware / Hobbyist Reproduction Track + Graduate / Honors Extensions
> **Prerequisites:** [Foundations (Module 00)](../../foundations/README.md), basic C (structs, pointers, bitmasks), and basic Python 3
> **Status:** Active

---

## Course Overview

Most smartphones, routers, robots, and edge computers run on ARM Systems-on-Chip (SoCs) that have no BIOS, no PCIe discovery, and multiple hidden co-processors sharing one chip of RAM. If an engineer configures one memory boundary, clock, power rail, or return code wrong, the board freezes silently with a blank screen or fails to stream hardware data.

By the end of this course, you will understand how mainline Linux boots from raw silicon to a full graphical desktop—covering boot chains, Device Trees, MIPI-DSI displays, I2C power and touch drivers, co-processor firmware loading, GPT storage engineering, and MIPI-CSI2 camera pipelines. Every hands-on lab runs on a standard laptop (Linux, macOS, or WSL2) using software simulations and binary/register fixtures extracted from real ARM64 bring-up work, with optional real-hardware tracks alongside.

---

## Learning Outcomes

### Undergraduate Core Track
By the end of this course, you will be able to:
1. Trace how an ARM64 SoC boots from on-chip ROM through TrustZone (`EL3`) and a chainloaded bootloader into a 64-bit Linux kernel (`EL1`).
2. Read and validate hardware descriptions (Device Trees), reserved RAM maps, and GPT storage layouts without overwriting critical firmware partitions.
3. Explain how Linux kernel subsystems—DRM/MIPI-DSI, I2C, Regulator, Power Supply, Input, Remoteproc, and V4L2 Media Controller—talk to physical chips.
4. Diagnose real embedded C and hardware-protocol bugs (signed return values confused with `-errno`, leaked positive status codes, missing driver private data, I2C framing mismatches, and memory overlaps) using logs and counters.
5. Unpack raw hardware data formats (ELF headers, fixed-point 8.8 sensor registers, and MIPI RAW10 Bayer frames) and verify hardware bandwidth math by hand and in code.

### Hardware / Hobbyist & Reproduction Track
Makers and tinkerers following the `[Hardware / Hobbyist Track]` callouts and `reference/` blueprints will also be able to:
1. Read complete SoC bus maps, GPIO pinouts, register bitfields, MIPI init sequences, and annotated `dmesg` logs without guesswork.
2. Safely back up, RAM-boot (`fastboot boot`), inspect live telemetry (`evtest`, `i2cdetect`, `v4l2-ctl`), and reproduce a mainline Linux port on real ARM64 hardware.

### Graduate / Honors Track
In addition to the core outcomes, graduate/honors students will be able to:
1. Analyze cross-privilege security and isolation boundaries (ARM Exception Levels, TrustZone PIL authentication, XPU memory firewalls, and `no-map` carveouts).
2. Reason about kernel power-management state machines (`s2idle`, runtime PM reference counts, PMIC shared boost/buck arbitration, and deferred probing).
3. Design upstream-quality kernel driver architectures (MFD decomposition, `v4l2-cci` regmaps, hardware vs. GPU/CPU Software ISP trade-offs) and write fault-injection verification harnesses.

---

## Course Roadmap

| # | Module / Lab | Type | Key Concepts | Estimated Time |
| :--- | :--- | :--- | :--- | :--- |
| 00 | [Environment Setup](./setup/README.md) | Setup | Python 3, GCC, optional ARM cross-compilers, verification check | 15–20 min |
| 01 | [Module 01: Hardware Forensics, ARM64 Boot Chain & Partition Safety](./modules/01-hardware-discovery-and-safety/lesson.md) | Lesson | Exception Levels (`EL3`→`EL0`), ELF32 vs ELF64 TrustZone checks, GPT safety | 45 min |
| L1 | [Lab 01: Boot-Chain ELF & Safe GPT Partition Inspector](./labs/lab-01-elf-and-gpt-inspector/README.md) | Hands-On Lab | Parse ELF headers and verify safe GPT partition plans in Python | 60 min |
| 02 | [Module 02: Secondary Bootloaders & Safe Chainloading](./modules/02-secondary-bootloaders/lesson.md) | Lesson | Chainloading (`lk2nd`), Fastboot RAM booting, rescue partition design | 35 min |
| 03 | [Module 03: Cross-Compiling Linux, Device Trees & USB Shell Bring-Up](./modules/03-first-kernel-boot/lesson.md) | Lesson | Minimal Viable Boot, ConfigFS USB Ethernet initramfs, `boot.img` offsets | 45 min |
| 04 | [Module 04: Display Pipelines, MIPI-DSI & DRM Panel Drivers](./modules/04-display-and-gpu/lesson.md) | Lesson | MDP5→DSI→PHY→Panel pipeline, porch/clock math, OLED AID dimming | 45 min |
| L2 | [Lab 02: Reserved Memory Map & MIPI-DSI Timing Validator](./labs/lab-02-memory-map-and-dsi-validator/README.md) | Hands-On Lab | Catch RAM carveout overlaps, boot offset collisions, and DSI clock mismatches | 60 min |
| 05 | [Module 05: I2C Buses, PMIC/Touch Drivers & Kernel Bug Hunting](./modules/05-i2c-pmic-input-and-debugging/lesson.md) | Lesson | Hardware vs bit-banged I2C, fixed-point registers, 5 real kernel bug classes | 60 min |
| L3 | [Lab 03: Simulated I2C Fuel Gauge, Touchscreen & Suspend Bug Hunt](./labs/lab-03-i2c-and-driver-bug-hunt/README.md) | Hands-On Lab | Compile and fix 3 real embedded C kernel bugs (fuel gauge, burst touch, suspend NULL) | 75–90 min |
| 06 | [Module 06: Heterogeneous SoCs, Remoteproc & Radio Subsystems](./modules/06-heterogeneous-socs-and-radios/lesson.md) | Lesson | APSS + WCNSS + ADSP + MPSS, TrustZone PIL, deferred probe, GNSS/Wi-Fi/BT/Modem | 45 min |
| 07 | [Module 07: Safe GPT Repartitioning & Standalone Linux OS Install](./modules/07-storage-and-linux-os/lesson.md) | Lesson | `ext2` `/boot` + `ext4` `/`, ZRAM compressed swap, OpenRC firmware hooks | 35 min |
| 08 | [Module 08: End-to-End Bring-Up Workflow & Engineering Trade-Offs](./modules/08-bringup-workflow-and-upstreaming/lesson.md) | Lesson | Reproducible build/deploy loops, upstreaming fixes, hardware vs software debugging | 30 min |
| 09 | [Module 09: Camera Subsystems, MIPI-CSI2 & V4L2 Media Pipelines](./modules/09-cameras-mipi-csi2-and-v4l2/lesson.md) | Lesson | Sensor→CSIPHY→CSID→ISPIF→VFE, TPG bisection, RAW10 Bayer, VCM autofocus, SoftISP | 60 min |
| L4 | [Lab 04: MIPI RAW10 Bayer Unpacker & V4L2 Streaming Bug Hunt](./labs/lab-04-raw10-and-camera-pipeline/README.md) | Hands-On Lab | Unpack/debayer RAW10 color bars to RGB PPM and fix the `pm_runtime` `+1` leak bug | 75–90 min |
| REF | [Hardware Blueprint](./reference/hardware-blueprint.md), [Reproduction Cookbook](./reference/reproduction-cookbook.md) & [Hardware API Cookbook](./reference/hardware-api-cookbook.md) | Reference | Full 6-bus I2C/GPIO/PMIC/camera/display maps, Phase A–E hardware cookbook, Bash/Python recipes & weekend builds | As needed |
| CS | [Real-World Case Studies ("Break & Fix")](./case-studies/README.md) | Break & Fix | 5 sanitized postmortems from real ARM64 kernel and driver bring-up | 60 min |
| CP | [Capstone Project](./capstone/README.md) | Mini-Project | Build an automated SoC Board Bring-Up & Hardware Health Auditor | 4–6 hrs |

---

## Plain-English Glossary (Keep Handy While Reading)

- **Downstream vs. Mainline Linux:** Vendors fork an old Linux kernel, bolt on hundreds of private patches, and stop updating it (*downstream*). *Mainline* is the modern community Linux kernel with current security fixes, standard drivers, and clean abstractions.
- **SoC (System on a Chip):** One piece of silicon holding CPU cores, a GPU, display and camera controllers, USB, flash storage controllers, and separate real-time processors for Wi-Fi, audio, and cellular radio.
- **PMIC (Power Management IC):** A dedicated power chip that converts battery voltage (~3.7–4.3 V) into exact voltage rails (1.2 V, 1.8 V, 2.8 V, 3.0 V, 3.3 V) for every peripheral.
- **Device Tree (`.dts` / `.dtb`):** A structured hardware blueprint file read by Linux at boot because soldered ARM chips cannot announce themselves like USB or PCIe devices.
- **GPIO (General-Purpose Input/Output):** Programmable electrical pins on the SoC used for buttons, chip resets, interrupts, and power switches.
- **I2C (Inter-Integrated Circuit):** A two-wire serial bus (`SDA` data + `SCL` clock) connecting small chips (touchscreens, sensors, battery gauges, PMICs), each with a 7-bit address (e.g., `0x50`).
- **MIPI-DSI / MIPI-CSI2:** High-speed differential serial lanes carrying pixels *out* to a display (DSI) or raw pixels *in* from a camera sensor (CSI2).
- **DRM / KMS:** Linux's Direct Rendering Manager and Kernel Mode Setting subsystem for displays, framebuffers, and GPUs.
- **TrustZone (`EL3`):** ARM's highest-privilege security mode, which stays resident in RAM and checks digital signatures before starting co-processors.
- **Remoteproc & PIL:** Linux's Remote Processor framework and TrustZone's Peripheral Image Loader, which safely boot co-processors into isolated RAM regions.
- **V4L2 & Media Controller:** Linux's Video4Linux2 camera framework, which exposes multi-stage camera pipelines as a graph of connected subdevices (`/dev/media0`, `/dev/v4l-subdev*`, `/dev/video0`).

---

## How to Work Through This Course

1. Complete [setup/README.md](./setup/README.md) and confirm the verification command passes.
2. Read each module's `lesson.md` and answer [check-yourself.md](./modules/01-hardware-discovery-and-safety/check-yourself.md) in your own words before revealing the answers.
3. Complete each lab inside `labs/<lab-name>/starter/` before looking at `solution/`, then try the **Tinker & Explore** prompts.
4. Open [reference/hardware-blueprint.md](./reference/hardware-blueprint.md) for exact pinouts/register maps, [reference/reproduction-cookbook.md](./reference/reproduction-cookbook.md) when reproducing on real hardware, and [reference/hardware-api-cookbook.md](./reference/hardware-api-cookbook.md) for Bash/Python sensor & camera recipes and weekend maker projects.
5. Study the sanitized postmortems in [case-studies/README.md](./case-studies/README.md) to build real debugging reflexes.
6. Complete the [capstone/README.md](./capstone/README.md) project and self-grade against the rubric.

See [COURSE_LOG.md](./COURSE_LOG.md) for how this course has evolved from real engineering sessions.

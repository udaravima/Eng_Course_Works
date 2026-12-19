# Module 01: Hardware Forensics, ARM64 Boot Chain & Partition Safety

> **Prerequisites:** [Environment Setup](../../setup/README.md) · [Foundations (Module 00)](../../../../foundations/README.md)
> **Estimated Reading Time:** 40–45 minutes
> **Paired Lab:** [Lab 01: Boot-Chain ELF & Safe GPT Partition Inspector](../../labs/lab-01-elf-and-gpt-inspector/README.md)
> **Reference Blueprint:** [Hardware Blueprint](../../reference/hardware-blueprint.md) · [Reproduction Cookbook (Phase A)](../../reference/reproduction-cookbook.md)

---

## 1. The Problem & Stakes (Why This Exists)

On a standard laptop, installing Linux feels simple: plug in a USB drive, let the firmware (UEFI or BIOS) list your graphics card, Wi-Fi card, and SSD, and install the OS.

An embedded ARM device—such as a smartphone built on a Qualcomm Snapdragon 425 (`MSM8917`)—breaks all three of those assumptions:
1. **No automatic hardware discovery:** Small chips like the touchscreen, battery fuel gauge, accelerometer, and display panel sit on fixed soldered wires (I2C, MIPI-DSI, GPIOs). They cannot announce themselves to Linux at boot.
2. **A multi-stage locked boot chain:** The CPU does not jump straight into Linux. Several vendor-signed binaries run first, and one of them (**TrustZone**) stays in RAM forever.
3. **Irreplaceable factory partitions:** A single internal eMMC flash chip (`mmcblk0`, a soldered solid-state memory chip) can hold **48 partitions**. Alongside the OS, it stores the device's unique cellular identity (**IMEI**), radio calibration data (`efs`, `modemst1`, `modemst2`), and cryptographic bootloaders. If you wipe those sectors without a verified backup, the board can lose cellular service forever or become a permanent brick.

**Rule 1 of embedded bring-up:** Always inspect the hardware and back up sacred partitions *before* flashing a single byte.

---

## 2. Core Mental Model & Causal Chain

### ARM Exception Levels (`EL3` down to `EL0`)

ARM64 CPUs enforce security using four privilege rings called **Exception Levels** (think of them as concentric security clearances):
- **`EL3` (Secure Monitor / TrustZone):** Highest privilege. Controls security firewalls and switches CPU execution modes.
- **`EL2` (Hypervisor):** Optional virtualization layer (often empty on budget phones).
- **`EL1` (OS Kernel):** Where the Linux kernel and hardware drivers run.
- **`EL0` (Userspace):** Where normal apps and shells run.

When you press Power on a Qualcomm ARM64 device, control moves step by step down the boot chain:

```mermaid
flowchart TD
    PBL["1. PBL (Primary Boot Loader)<br/>Hardcoded in silicon ROM"] --> SBL1["2. SBL1 (Secondary Boot Loader)<br/>Initializes RAM & clocks (mmcblk0p1)"]
    SBL1 --> TZ["3. TrustZone / QSEE (EL3 Secure World)<br/>Stays in RAM forever; verifies co-processor firmware"]
    TZ --> ABOOT["4. Vendor Bootloader (aboot, EL1 32-bit)<br/>Checks button combos; loads boot partition"]
    ABOOT --> LK2ND["5. Secondary Bootloader (lk2nd, 32-bit)<br/>Provides Fastboot; calls TrustZone SMC to enter 64-bit"]
    LK2ND --> LINUX["6. Mainline Linux Kernel (EL1 64-bit AArch64)<br/>Reads Device Tree; initializes hardware drivers"]
    LINUX --> USER["7. Linux Userspace (EL0 64-bit)<br/>Desktop, shell, apps"]
```

### The Crucial Causal Chain: Can a 32-Bit Phone Boot 64-Bit Linux?

Many budget phones with 1.5 GiB of RAM shipped with **32-bit Android** even though their CPU cores (four ARMv8 Cortex-A53 cores) are **64-bit capable**.

Can that phone boot a 64-bit (`aarch64`) mainline Linux kernel? Follow the exact causal chain:
1. The vendor bootloader (`aboot`) runs in 32-bit mode (`EL1`).
2. A 32-bit `EL1` program **cannot** switch itself into 64-bit mode on ARMv8—only `EL3` (**TrustZone**) has permission to change the execution width of `EL1`.
3. Therefore, our chainloaded bootloader (`lk2nd`) asks TrustZone (via a Secure Monitor Call, `scm_elexec_call`) to jump into Linux in 64-bit mode.
4. **This succeeds *only* if the vendor flashed a 64-bit TrustZone image (`ELF64`).** If TrustZone is 32-bit (`ELF32`), jumping to a 64-bit kernel crashes immediately.

### How to Prove It Without Guessing: Reading Raw ELF Headers

An **ELF (Executable and Linkable Format)** file is the standard binary container for Linux programs and many ARM firmware images. Its very first 20 bytes tell you its CPU width and architecture:
- Bytes `0..3`: Magic signature `7f 45 4c 46` (`\x7fELF`)
- Byte `4` (`e_ident[EI_CLASS]`): `0x01` = **32-bit (`ELF32`)**, `0x02` = **64-bit (`ELF64`)**
- Bytes `18..19` (`e_machine`, little-endian 16-bit): `0x0028` (`28 00`) = **ARM 32-bit**, `0x00B7` (`b7 00`) = **AArch64 (ARM 64-bit)**

---

## 3. Worked Example

### Example A: Inspecting `aboot` vs. `tz` Binary Headers

Reading the first 20 bytes off raw bootloader partitions on a real `MSM8917` device gives:

| Partition | First 20 Bytes (Hex) | Byte 4 (Class) | Bytes 18–19 (Machine) | Verdict |
| :--- | :--- | :--- | :--- | :--- |
| `aboot` (`p5`) | `7f 45 4c 46 01 01 01 00 ... 02 00 28 00` | `0x01` (`ELF32`) | `0x0028` (`EM_ARM`) | 32-bit bootloader |
| `tz` (`p7`) | `7f 45 4c 46 02 01 01 00 ... 02 00 b7 00` | `0x02` (`ELF64`) | `0x00B7` (`EM_AARCH64`) | **64-bit TrustZone!** |
| `hyp` (`p8`) | `00 00 00 00 00 00 00 00 ... 00 00 00 00` | Empty | Empty | No hypervisor (`EL2` unused) |

Because `tz` is `ELF64` (`EM_AARCH64`), the SoC can safely switch from 32-bit `aboot`/`lk2nd` into a 64-bit Linux kernel.

### Example B: Reading a 48-Partition GPT Table

Flash storage is divided into 512-byte blocks called **sectors**, tracked by a **GPT (GUID Partition Table)** at sectors `0..33` (with a backup copy at the very end of the disk):

```text
Sector 0       .. 33         : Primary GPT Header & Partition Entries
Sector 8192    .. 638975     : p1  .. p44 (312 MiB)   <-- SACRED (bootloaders, EFS/IMEI, modem)
Sector 638976  .. 30777303   : p45 .. p48 (14.37 GiB) <-- CONTIGUOUS OS/USER DATA
                                 p45 system   :  3352 MiB
                                 p46 cache    :   200 MiB
                                 p47 hidden   :    60 MiB
                                 p48 userdata : 11104 MiB
```

Notice the exact math:
- Total sectors in `p45..p48`: $30{,}777{,}303 - 638{,}976 + 1 = 30{,}138{,}328$ sectors.
- In bytes: $30{,}138{,}328 \times 512\text{ B} = 15{,}430{,}823{,}936\text{ B} \approx 14.37\text{ GiB}$.
- Because `p45..p48` form one **contiguous** block *after* `p44` (with zero sacred partitions interleaved in between), they can later be safely merged into Linux `/boot` and `/` without moving a single byte of `p1..p44`.

### Mapping Every Chip: Combining Live Introspection + Vendor GPL Source

To build a hardware manifest before writing drivers, engineers combine two sources:
1. **Live device checks:** Kernel command line (`/proc/cmdline`), board revision (`qcom,board-id`), eMMC size, and exact display panel string reported by the bootloader.
2. **Vendor GPL downstream Device Tree:** Vendors must publish their Linux kernel source under the GPLv2 license. Tracing the board's `.dts` include tree reveals every chip's I2C bus, 7-bit address, GPIO reset/interrupt pins, power rails, and reserved RAM regions.

---

## 4. Common Traps & Counterintuitive Behavior

| Trap | What It Looks Like | What Actually Happens | How to Avoid It |
| :--- | :--- | :--- | :--- |
| **Assuming 64-bit CPU = 64-bit boot** | Board has Cortex-A53 cores, so you flash an `arm64` kernel blindly | If `tz` (`EL3`) is 32-bit `ELF32`, the CPU crashes on kernel handoff | Always check byte 4 (`0x02`) and bytes 18–19 (`0x00B7`) of `tz` first |
| **Wiping `system` before saving firmware** | You backed up `modem` and `efs`, wiped Android `system`, then lost GPU/Wi-Fi | Vendors often hide GPU (`a300_*.fw`) and Wi-Fi calibration (`WCNSS_qcom_wlan_nv.bin`) inside `system/etc/firmware/` | Mount `system` read-only and archive `/etc/firmware/` *before* repartitioning |
| **Assuming partitions are ordered by number** | You assume `p45..p48` are safe because they have the highest numbers | GPT allows partition numbers to sit at *any* sector offset; a critical partition could sit between them | Verify start/end sector numbers explicitly for contiguity and zero overlap |
| **Committing backups to Git** | Putting raw partition dumps or `efs` in your repo for convenience | Leaks unique device IMEI, MAC addresses, and proprietary vendor binaries publicly | Store backups outside Git and add lint checks blocking binary blobs/IDs |

---

> **[Hardware / Hobbyist Track]**
> On your own Linux laptop right now, run `readelf -h /bin/ls` to inspect a real `ELF64` header (compare `Class` and `Machine` with our `aboot` vs. `tz` table), and run `lsblk -o NAME,SIZE,PARTLABEL` to see GPT partition labels safely read-only. If you are preparing a spare Qualcomm `MSM89xx` phone, follow the exact read-only `dd`, `sgdisk`, and firmware-archiving commands in **Phase A** of [reference/reproduction-cookbook.md](../../reference/reproduction-cookbook.md) before touching flash.

---

> **[Grad / Honors Extension]**
> **ARMv8 Execution State Transitions (`AArch32` ↔ `AArch64`) and TrustZone SMC ABI**
> On ARMv8-A, the execution width of `EL1` is controlled by the `SCR_EL3.RW` bit (accessible only in `EL3`). When `lk2nd` runs in `AArch32` at `EL1`, it invokes Qualcomm's proprietary Secure Monitor Call (`SMC`, function ID `SCM_SVC_MILESTONE_32_64`) passing the entry address of the `aarch64` kernel and the DTB pointer. TrustZone validates that the target address does not overlap secure memory (enforced by hardware XPU firewalls), sets `SCR_EL3.RW = 1`, sets `SPSR_EL3` to `EL1h` (`AArch64`), and executes `ERET`. Notice also why an empty `hyp` partition causes Linux to log `kvm: HYP mode not available`: TrustZone drops directly from `EL3` to `EL1`, bypassing `EL2`, so hardware virtualization (KVM) cannot be initialized without a resident `EL2` stub.

---

## Next Steps

1. Test your understanding with [check-yourself.md](./check-yourself.md).
2. Complete [Lab 01: Boot-Chain ELF & Safe GPT Partition Inspector](../../labs/lab-01-elf-and-gpt-inspector/README.md) on your laptop.

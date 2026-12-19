# Module 03: Cross-Compiling Linux, Device Trees & USB Shell Bring-Up

> **Prerequisites:** [Module 02: Secondary Bootloaders](../02-secondary-bootloaders/lesson.md)
> **Estimated Reading Time:** 45 minutes
> **Paired Lab:** [Lab 02: Reserved Memory Map & MIPI-DSI Timing Validator](../../labs/lab-02-memory-map-and-dsi-validator/README.md)
> **Reference Blueprint:** [Hardware Blueprint](../../reference/hardware-blueprint.md) · [Reproduction Cookbook (Phases C–D)](../../reference/reproduction-cookbook.md)

---

## 1. The Problem & Stakes (Why This Exists)

Imagine trying to boot a brand-new Linux kernel on a sealed phone:
- You have **no serial console cable** soldered to the motherboard.
- You have **no display driver** yet, so the screen stays blank or frozen.
- You have **no Wi-Fi driver** yet.

If you enable 30 drivers on Day 1 and the board hangs silently, you have zero visibility into what crashed. How do embedded engineers boot a kernel "blind" and get a live interactive root shell over a normal USB cable in under one second?

---

## 2. Core Mental Model & Causal Chain

### Strategy 1: Build the "Minimal Viable Boot"

Start with the smallest possible set of hardware blocks needed to reach a shell:
1. **CPU, Interrupt Controller (GIC), Timers, PSCI** (power/SMP boot via TrustZone).
2. **Clock Controller (`gcc`) & Pin Controller (`pinctrl`):** Without clocks and pin routing, no peripheral can turn on.
3. **Main PMIC (`pm8937`) & Voltage Regulators:** Keeps power rails stable for USB and storage.
4. **Reserved Memory Map:** Tells Linux's memory allocator *"do NOT hand out RAM inside TrustZone, shared memory (`SMEM`), or `ramoops`!"* Overwriting TrustZone RAM causes an instant hardware reset.
5. **USB Controller + USB Ethernet Gadget (RNDIS):** Turns the phone into a virtual USB network adapter so your laptop can connect over TCP/IP even with a dead screen!
6. **eMMC / microSD Storage:** Lets you verify partitions once the shell is live.

### Strategy 2: A Tiny RAM-Only Initramfs with USB Networking

An **initramfs** (initial RAM filesystem) is a compressed archive loaded into RAM right next to the kernel. Linux unpacks it into memory and runs `/init` as Process ID 1 (PID 1), without ever touching internal flash storage.

```mermaid
flowchart LR
    K["Linux Kernel (Image.gz + .dtb)"] -->|"Unpacks into RAM"| INIT["/init (PID 1, ~3.7 MiB Alpine)"]
    INIT -->|"Mounts /sys/kernel/config"| CFG["Linux USB ConfigFS<br/>Creates RNDIS Ethernet gadget"]
    CFG -->|"Fixed MAC addresses"| USB0["usb0 interface<br/>192.0.2.1/24"]
    USB0 <-->|"Normal USB Cable"| PC["Host Laptop<br/>192.0.2.2/24"]
    USB0 -->|"nc -l -p 2323 -e /bin/sh"| SHELL["Live Root Shell + dmesg!"]
```

**Why set fixed MAC addresses (`host_addr` and `dev_addr`) in `/init`?**
Without fixed MAC addresses, Linux invents a random MAC on every boot, forcing your laptop's NetworkManager to treat the phone as a brand-new Ethernet card every 30 seconds. Hardcoding locally administered MACs (e.g., `02:00:00:00:00:01` and `02:00:00:00:00:02`) lets one saved host connection auto-connect every single reboot.

---

## 3. Worked Example

### Packing `boot.img`: Why Memory Offsets Can Silently Corrupt Your Boot

When `mkbootimg` packs a compressed ARM64 kernel (`Image.gz`), Device Tree (`.dtb`), and initramfs (`initramfs.cpio.gz`), it stores physical RAM load offsets relative to `--base 0x80000000`:

```text
Physical RAM (Base = 0x80000000)
├── 0x80080000 (+0.5 MiB)  : Decompressed Linux Image (~22–27 MiB uncompressed!)
│                            Ends around 0x81B80000 (+27.5 MiB)
├── 0x82200000 (+34.0 MiB) : Device Tree Blob (--tags_offset 0x02200000)
└── 0x82400000 (+36.0 MiB) : Initramfs (--ramdisk_offset 0x02400000)
```

**Do the math!**
- Old Android defaults often set `--ramdisk_offset 0x01000000` (**16 MiB** above base).
- A compressed `Image.gz` is only ~10 MiB, so it *looks* like it fits—**until the bootloader decompresses it to 25 MiB in RAM!**
- The uncompressed kernel spills from `0x80080000` to `0x81980000`, **overwriting the Device Tree and initramfs at `0x81000000`** before the first Linux instruction even executes!
- Moving `--tags_offset` to `0x02200000` (+34 MiB) and `--ramdisk_offset` to `0x02400000` (+36 MiB) leaves `33.5 MiB` of safe headroom for the decompressed kernel.

### Reading the First Live `dmesg` Clue (`0.396s`)

On our first successful USB-shell boot (`0.416s` to `/init`), the screen suddenly froze solid blue/purple. Checking `dmesg` immediately explained why:

```text
[    0.396757] clk: Disabling unused clocks
[    0.397076] PM: genpd: Disabling unused power domains
```

**Causal chain:**
1. The stock bootloader had turned on the display clocks and power domain to draw its splash logo.
2. Our minimal Linux kernel had no display driver yet, so zero drivers claimed a reference to those display clocks.
3. At `0.396s`, Linux's power-saving sweep turned off all unclaimed ("unused") clocks—freezing the display mid-refresh!

That single log line told us the kernel was healthy and ready for Module 04 (writing the display driver).

---

## 4. Common Traps & Counterintuitive Behavior

| Trap | What It Looks Like | What Actually Happens | How to Avoid It |
| :--- | :--- | :--- | :--- |
| **Starting from the wrong `defconfig`** | Kernel hangs silently on the bootloader screen; no USB | Generic `msm8916_defconfig` disables `PINCTRL_MSM8917` and `MSM_GCC_8917`, so clocks and pins never initialize | Verify your exact SoC clock & pinctrl options are `=y` in `.config` |
| **Building critical drivers as `=m` in early initramfs** | Kernel boots, but USB or eMMC never appears | Loadable modules (`=m`) live in `/lib/modules/` on disk—which a tiny RAM-only initramfs does not carry yet | Build bring-up essentials (`GCC`, `PINCTRL`, `USB`, `RNDIS`, `EXTCON`, `MMC`) as `=y` (built-in) |
| **Missing `telnetd` applet in minimal BusyBox** | `lsusb` and `ping` work, yet `telnet` gets `Connection refused` | Minimal Alpine BusyBox omits `telnetd`, so `/init` fails silently on that line | Test which applets exist (`busybox --list`) or use `nc -l -p 2323 -e /bin/sh` |
| **Leaving `CONFIG_DEBUG_INFO_BTF=y` without `pahole`** | Build fails at the very last link step (`libelf.h: No such file`) | BTF generation needs host `libelf-dev` and `pahole` | Disable `DEBUG_INFO_BTF` (`DEBUG_INFO_NONE=y`) during fast bring-up builds |

---

> **[Hardware / Hobbyist Track]**
> Want the complete copy-pasteable ConfigFS USB-RNDIS `/init` script, out-of-tree cross-compile commands (`O=../linux-out`), and exact `mkbootimg` offset flags (`--tags_offset 0x02200000 --ramdisk_offset 0x02400000`)? See **Phases C–D** of [reference/reproduction-cookbook.md](../../reference/reproduction-cookbook.md) and the healthy `dmesg` boot signatures in **Section 6** of [reference/hardware-blueprint.md](../../reference/hardware-blueprint.md). On a Raspberry Pi Zero 2W or Linux laptop, you can also inspect live clock trees read-only via `sudo cat /sys/kernel/debug/clk/clk_summary | head -n 30`.

---

> **[Grad / Honors Extension]**
> **Virtual vs. Physical Early Boot & `extcon-usb-dummy`**
> Why does an early bring-up Device Tree often use a software stub called `extcon-usb-dummy`? A real smartphone USB port can act as either a **peripheral** (plugged into a PC) or a **host** (powering a flash drive via OTG), decided by an external **MUIC** (Micro-USB Interface Controller) chip over I2C. Before the I2C and MUIC drivers are tested, the Qualcomm ChipIdea USB driver (`ci_hdrc`) would wait forever for a cable-plug event (`EXTCON_USB`). Wiring `extcon-usb-dummy` permanently asserts "USB peripheral cable attached," giving you a rock-solid bring-up lifeline while you safely test the real MUIC driver on the side.

---

## Next Steps

1. Test your understanding with [check-yourself.md](./check-yourself.md).
2. Continue to [Module 04: Display Pipelines, MIPI-DSI & DRM Panel Drivers](../04-display-and-gpu/lesson.md).

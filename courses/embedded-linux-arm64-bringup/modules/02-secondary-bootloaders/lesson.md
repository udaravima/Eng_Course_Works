# Module 02: Secondary Bootloaders (`lk2nd`) & Safe Chainloading

> **Prerequisites:** [Module 01: Hardware Forensics & Boot Chain](../01-hardware-discovery-and-safety/lesson.md)
> **Estimated Reading Time:** 30–35 minutes
> **Paired Lab:** [Lab 01: Boot-Chain ELF & Safe GPT Partition Inspector](../../labs/lab-01-elf-and-gpt-inspector/README.md)
> **Reference Blueprint:** [Hardware Blueprint](../../reference/hardware-blueprint.md) · [Reproduction Cookbook (Phase B)](../../reference/reproduction-cookbook.md)

---

## 1. The Problem & Stakes (Why This Exists)

Once you know your board can run 64-bit Linux, you immediately hit a wall: the vendor's stock bootloader (`aboot`) is cryptographically signed. If you modify `aboot`, Secure Boot rejects it and the phone refuses to turn on.

Worse, stock `aboot` lacks almost everything an embedded Linux developer needs:
- It does not speak standard **USB Fastboot** (the open protocol for booting test kernels over USB).
- It expects a 32-bit Android `boot.img` with a vendor-specific Device Tree table (`QCDT`), not a standard 64-bit Linux kernel.
- It cannot read Linux filesystems (`ext2`) or a boot configuration file like `/extlinux/extlinux.conf`.

How do you get Fastboot, 64-bit kernel booting, and Linux boot menus **without ever modifying the signed `aboot`**?

---

## 2. Core Mental Model & Causal Chain

### Chainloading: Disguising a New Bootloader as an Android Kernel

**Chainloading** means letting the stock bootloader load a tiny second-stage bootloader as if it were an ordinary OS kernel. Once running, the second-stage bootloader takes over the hardware and boots Linux.

On Qualcomm `MSM89xx` devices, the open-source tool for this is **`lk2nd`** ("Little Kernel 2nd-stage"):

```mermaid
flowchart LR
    ABOOT["Signed Stock aboot (32-bit)<br/>Checks signature of boot.img? No (unlocked)"] -->|"Loads lk2nd.img<br/>as a '32-bit kernel'"| LK2ND["lk2nd (32-bit)<br/>Reads stock DTB/ATAGs<br/>Matches board & panel"]
    LK2ND -->|"USB Fastboot Mode<br/>(Volume Down)"| FB["fastboot boot test.img<br/>Loads kernel into RAM (~1 s)"]
    LK2ND -->|"Normal Boot"| SCAN["Scans eMMC partitions >= 16 MiB<br/>Mounts ext2; reads /extlinux/extlinux.conf"]
    FB --> SMC["Calls TrustZone SMC<br/>Switches 32-bit -> 64-bit EL1"]
    SCAN --> SMC
    SMC --> KERNEL["Mainline Linux (arm64)"]
```

Notice the five jobs `lk2nd` performs cleanly:
1. **Looks like an Android `boot.img`:** Compiled as 32-bit ARM (`arm-linux-gnueabi-`, ~340 KB) with the exact header and `QCDT` table `aboot` expects.
2. **Harvests hardware facts from `aboot`:** Before discarding the stock boot data, `lk2nd` reads the bootloader version string, active display panel name, and RAM size passed by `aboot`.
3. **Identifies the exact board:** Matches a tiny Device Tree entry (for example, `lk2nd,match-bootloader = "BOARD-A*"`) and maps physical buttons (`Volume Up`, `Home`) so you can navigate the on-screen menu.
4. **Gives you RAM-only Fastboot testing:** `fastboot boot test.img` uploads a kernel straight into RAM over USB in ~1 second—zero flash wear and instant recovery if a test kernel crashes.
5. **Boots Linux natively from eMMC:** On normal boot, `lk2nd` scans partitions `>= 16 MiB`, tries mounting `ext2`, reads `/extlinux/extlinux.conf`, and asks TrustZone to switch the CPU to 64-bit mode.

---

## 3. Worked Example

### Adding a New Board Entry to `lk2nd`

A minimal board definition in `lk2nd` is only ~22 lines of Device Tree syntax:

```dts
example-board {
    model = "Example ARM64 Phone (MSM8917)";
    compatible = "vendor,board-a";
    lk2nd,match-bootloader = "BOARD-A*";
    lk2nd,dtb-files = "msm8917-example-board";

    gpio-keys {
        compatible = "gpio-keys";

        volume-up {
            lk2nd,code = <KEY_VOLUMEUP>;
            gpios = <&tlmm 127 (GPIO_ACTIVE_LOW | GPIO_PULL_UP)>;
        };

        home {
            lk2nd,code = <KEY_HOME>;
            gpios = <&tlmm 128 (GPIO_ACTIVE_LOW | GPIO_PULL_UP)>;
        };
    };
};
```

Look closely at the GPIO flags `(GPIO_ACTIVE_LOW | GPIO_PULL_UP)`:
- **`GPIO_PULL_UP`:** An internal tiny resistor pulls the wire up to `1.8 V` (logic `1`) while the button is untouched.
- **`GPIO_ACTIVE_LOW`:** Pressing the button connects the wire to Ground (`0 V`, logic `0`), so `0` means "pressed" and `1` means "released." Without `PULL_UP`, the wire would "float" and register random phantom button presses!

Once `lk2nd` boots, you can verify board detection over USB without guessing:
```bash
fastboot getvar lk2nd:compatible   # Expected: vendor,board-a
fastboot getvar lk2nd:panel        # Expected: exact panel name passed by aboot
```

### Safe Dual-Partition Architecture (`boot` vs. `recovery`)

An embedded phone has **two** bootable slots: `boot` (`p23`) and `recovery` (`p24`). Putting `lk2nd` in `recovery` seems tempting at first, *until you hit the recovery boot-loop bug*:
- Running `adb reboot recovery` writes a persistent `boot-recovery` flag into a hidden vendor `misc`/`param` partition.
- A full recovery OS (like TWRP) clears that flag on boot; `lk2nd` does **not**, trapping the phone in an endless recovery loop!

**The safe engineering layout:**
- Keep **TWRP** (a full Linux rescue environment with ADB shell) permanently on **`recovery` (`p24`)**.
- Flash **`lk2nd`** onto **`boot` (`p23`)**.
- Now normal power-on launches `lk2nd` → Linux, while holding the recovery button combo always drops you into an unbreakable rescue shell!

---

## 4. Common Traps & Counterintuitive Behavior

| Trap | What It Looks Like | What Actually Happens | How to Avoid It |
| :--- | :--- | :--- | :--- |
| **Compiling `lk2nd` with a 64-bit compiler** | Build fails or `aboot` hangs instantly | `aboot` jumps into `boot.img` in **32-bit ARM** mode (`AArch32`), so `lk2nd` must be 32-bit | Build `lk2nd` with `arm-linux-gnueabi-`, and Linux with `aarch64-linux-gnu-` |
| **Using `fastboot flash` during experiments** | A broken kernel bricks normal boot and wears out eMMC | `fastboot flash` overwrites storage permanently | Always use `fastboot boot test.img` (RAM-only) until a kernel is proven stable |
| **Triggering `fastboot oem ramoops` on 1.5 GiB RAM** | Bootloader freezes and reboots immediately | Hardcoded scratch math (`scratch + 0x1ff00000`) lands in unmapped/protected memory on 1.5 GiB devices, causing a CPU data abort | Configure Linux's own `ramoops` reserved memory region in the Device Tree instead |
| **Putting `lk2nd` on `recovery`** | Every reboot loops back into `lk2nd` | `adb reboot recovery` sets a persistent `boot-recovery` flag that `lk2nd` never clears | Keep TWRP on `recovery` and put `lk2nd` on `boot` |

---

> **[Hardware / Hobbyist Track]**
> For the exact 32-bit `lk2nd` build command (`TOOLCHAIN_PREFIX=arm-linux-gnueabi-`), `fastboot getvar` verification checks (`lk2nd:compatible`, `lk2nd:panel`, `lk2nd:bootloader`), and the 30-second Fastboot/TWRP recovery plan, see **Phase B** of [reference/reproduction-cookbook.md](../../reference/reproduction-cookbook.md). Tip for tinkering on any unlocked Android device: `fastboot getvar all` and `fastboot boot test.img` are read-only/RAM-only and safe to practice without touching flash.

---

> **[Grad / Honors Extension]**
> **Data Aborts in Bare-Metal Bootloaders and Memory-Map Portability**
> Why did `fastboot oem ramoops` crash instantly instead of returning an error code? Unlike Linux userspace (where an invalid pointer sends `SIGSEGV` to one process while the OS survives), a bootloader runs bare-metal at `EL1` with a static 1:1 MMU page table. Reading an address outside mapped DRAM or inside a TrustZone XPU-protected carveout raises a synchronous **ARM Data Abort** exception, which resets the SoC. Portable bootloader code must derive scratch and `ramoops` bounds dynamically from the ATAGs/FDT `/memory` bank list rather than assuming 2 GiB+ contiguous RAM.

---

## Next Steps

1. Test your understanding with [check-yourself.md](./check-yourself.md).
2. Move on to [Module 03: Cross-Compiling Linux, Device Trees & USB Shell Bring-Up](../03-first-kernel-boot/lesson.md).

# UEFI Boot, Ventoy, and Custom Linux Diagnostic ISOs

> **Track:** Track A — Systems, OS & Embedded Engineering  
> **Level:** Undergraduate Core + Hobbyist/Reproduction Track + Graduate/Honors Extensions  
> **Prerequisites:** [Foundations (Module 00)](../../foundations/README.md) (basic Linux terminal and files)  
> **Status:** Active

---

## Why This Course Exists

Have you ever dropped a `.iso` file onto a **Ventoy** USB stick, rebooted a laptop, selected the file in the Ventoy menu — and watched it instantly fail to boot, even though the ISO clearly contains an `EFI/BOOT/BOOTX64.EFI` file inside?

That exact problem happens all the time in real systems engineering and hardware diagnostics. A file ending in `.iso` is **not** automatically bootable. Booting a modern x86-64 computer requires a strict chain of handoffs:

```text
Power-On -> UEFI Firmware -> FAT32 Partition (VTOYEFI) -> Ventoy
         -> Virtual Optical Drive -> El Torito Boot Catalog
         -> Embedded EFI Image (efi.img) -> GRUB2
         -> Linux Kernel + initramfs -> User-Space Menu
```

If **any** link in that chain is missing or mismatched — such as a missing **El Torito** boot catalog, a kernel compiled without **gzip** ramdisk support, or a bootloader that cannot find its own root filesystem — the machine halts before your tools ever run.

In this course, you will learn how modern UEFI booting and Ventoy chainloading actually work from first principles, why an unbootable "data-only" diagnostic ISO fails under Ventoy, and how to build and verify a clean, self-contained, RAM-booting UEFI Linux diagnostic ISO safely on your own laptop using **QEMU + OVMF** (no real hardware risk required).

---

## Learning Outcomes

By the end of this course, you will be able to:

1. **Trace a full x86-64 UEFI boot chain** from firmware power-on through GPT partitions, the EFI System Partition (ESP), and Ventoy's virtual disk hooks.
2. **Explain how ISO 9660 and El Torito work** and why merely placing `EFI/BOOT/BOOTX64.EFI` inside an ISO directory tree does **not** make it UEFI-bootable.
3. **Inspect any ISO image statically** with `xorriso` to verify its boot catalog, system area, and boot image pointers before ever rebooting a machine.
4. **Build a minimal UEFI-bootable Linux ISO from scratch** using `grub-mkstandalone`, `mkfs.fat` + `mtools`, `cpio` (`newc` initramfs), and `xorriso`.
5. **Diagnose early-boot kernel panics** (such as a missing initramfs decompressor) using QEMU serial console logs before touching physical hardware.
6. **Explain what already runs while an encrypted disk waits for its passphrase**, add a small program to that early system and end it cleanly, and say what Secure Boot does and doesn't check there.

---

## Course Map

### Setup
- [Environment Setup & Verification](./setup/README.md) — Install `xorriso`, `mtools`, `dosfstools`, `grub-efi-amd64-bin`, `cpio`, and `qemu-system-x86` / `ovmf` (or run the Python-only inspection path on any laptop).

### Modules
| Module | Topic | Key Question Answered |
| :--- | :--- | :--- |
| [Module 01 — How UEFI and Ventoy Boot](./modules/01-fundamentals/lesson.md) | Firmware, GPT, ESP, Ventoy two-partition layout, ISO 9660, and El Torito | *What actually happens from the moment you press Power until an ISO starts running?* |
| [Module 02 — Why the Donor ISO Failed & How to Rebuild It](./modules/02-bootable-iso-rebuilding/lesson.md) | Data-only ISOs vs. El Torito UEFI images, standalone GRUB2, FAT `efi.img`, and `initramfs` | *Why did the original diagnostic ISO fail in Ventoy, and how do we repackage its kernel/tools into a clean bootable ISO?* |
| [Module 03 — What Runs Before Your Disk Is Unlocked](./modules/03-before-the-disk-is-unlocked/lesson.md) | The early system (initramfs), the passphrase question, `switch_root`, an unencrypted `/boot`, and the limits of Secure Boot | *Who is already running while the computer waits for the disk passphrase, and who checks them?* |

### Hands-On Labs (Laptop-Runnable)
| Lab | Focus | Verification |
| :--- | :--- | :--- |
| [Lab 01 — Inspect, Break, and Build a Bootable UEFI ISO](./labs/lab-01-starter/README.md) | Build a data-only (broken) ISO, inspect it with `xorriso` and a Python ISO 9660/El Torito inspector, then fix it with an El Torito UEFI boot image and boot-test it. | Automated check script passes; `xorriso` reports a valid UEFI El Torito boot image; optional QEMU+OVMF boot reaches the GRUB/shell checkpoint. |
| [Lab 02 — Before the Disk Is Unlocked](./labs/lab-02-before-the-disk-is-unlocked/README.md) | Build a tiny early system for a virtual machine with an encrypted test disk, add a background program that runs before the passphrase, and end it cleanly. | `check.py` starts the machine, types a wrong and a right passphrase, and passes seven checks. |

### Real-World Case Studies
- [Case Study 01 — "RAMDISK: gzip decompressor not configured!"](./case-studies/01-gzip-ramdisk-kernel-panic.md) — Why our first rebuilt ISO booted GRUB cleanly and then panicked inside Linux 5.9.1, and how reading the serial trace led to a one-line fix.
- [Case Study 02 — The Passphrase Question That Never Came](./case-studies/02-the-passphrase-question-that-never-came.md) — How a build tool left the encrypted disk out and still reported success, and what to check first when a kernel panic says "deadlocked on memory".

### Reference & Reproduction Guides (Hobbyist / Maker Track)
- [Hardware & Boot Architecture Blueprint](./reference/hardware-blueprint.md) — Partition tables, ISO 9660 / El Torito byte offsets, `xorriso` flags, QEMU+OVMF test parameters, and the names and sizes of early systems.
- [End-to-End Reproduction Cookbook](./reference/reproduction-cookbook.md) — Copy-pasteable commands to inspect any ISO, build a RAM-booting UEFI diagnostic ISO, test it in QEMU before copying to Ventoy, and make an encrypted test disk without root.

### Capstone & History
- [Capstone Project](./capstone/README.md) — Build a self-verifying minimal diagnostic ISO with an automated QEMU serial-console test harness.
- [Course Log](./COURSE_LOG.md) — Incremental history of lessons, labs, and debugging insights added to this course.

# Case Study 01 — "RAMDISK: gzip decompressor not configured!"

> **Pattern:** Early-boot kernel panic caused by a mismatch between the initramfs compression format and the donor kernel's compile-time configuration.

---

## 1. The Symptom

After fixing the missing El Torito boot catalog from Module 02, we packaged the donor Linux `5.9.1` kernel alongside a clean BusyBox initramfs (`ram`) into a new UEFI ISO and boot-tested it in QEMU + OVMF.

UEFI firmware loaded `efi.img` cleanly, GRUB2 printed `"Starting diagnostic environment in RAM"`, and the Linux kernel started — **then immediately crashed with a Kernel Panic** before `/init` ever ran!

---

## 2. The Misleading Hypothesis

When a custom initramfs panics right after GRUB hands off to Linux, people often suspect:
- *"Maybe `cpio` used the wrong archive format (not `-H newc`)?"*
- *"Maybe `/init` is missing execute permissions (`chmod +x`) or a dynamic library?"*
- *"Maybe Ventoy or QEMU truncated the ISO?"*

None of those were true.

---

## 3. The Evidence That Revealed the Truth

Because our `grub.cfg` passed `console=ttyS0,115200 console=tty0 panic=0` and QEMU logged serial output to a text file, we captured the exact kernel panic lines verbatim:

```text
BdsDxe: loading Boot0002 "UEFI QEMU DVD-ROM QM00005 " from PciRoot(0x0)/Pci(0x1F,0x2)/Sata(0x2,0xFFFF,0x0)
BdsDxe: starting Boot0002 "UEFI QEMU DVD-ROM QM00005 " from PciRoot(0x0)/Pci(0x1F,0x2)/Sata(0x2,0xFFFF,0x0)
Starting RTX legacy in RAM
RAMDISK: gzip decompressor not configured!
Invalid ramdisk decompression routine.  Select appropriate config option.
Kernel panic - not syncing: Could not decompress initial ramdisk image.
CPU: 0 PID: 1 Comm: swapper/0 Not tainted 5.9.1-gentoo-x86_64 #1
Call Trace:
 dump_stack+0x6b/0x83
 panic+0x106/0x2a8
 rd_load_image+0x29c/0x4b9
 initrd_load+0x3c/0x258
 prepare_namespace+0xd8/0x165
 kernel_init+0x5/0xf5
```

Look at line 4: **`RAMDISK: gzip decompressor not configured!`**

---

## 4. Root Cause and Fix

Our build script compressed the `cpio` initramfs with `gzip -1` (which works on almost every standard Ubuntu/Debian kernel). However, the minimal third-party `5.9.1-gentoo-x86_64` kernel extracted from the donor diagnostic ISO had been compiled **without `CONFIG_RD_GZIP`**!

When the kernel inspected the first two magic bytes of `/ram` (`0x1f 0x8b`, the gzip header), it recognized gzip, checked its compiled-in decompressors, found none for gzip, and panicked in `rd_load_image()`.

### The One-Line Fix
Send an **uncompressed** `cpio -H newc` stream (`cat` instead of `gzip -1`) for the legacy donor kernel:

```bash
# Before (panicked on donor 5.9.1 kernel):
(cd "$rootfs"; find . -print0 | cpio --null -o -H newc --owner=0:0 | gzip -1) > "$iso/ram"

# After (booted cleanly to the manual menu in QEMU + OVMF):
(cd "$rootfs"; find . -print0 | cpio --null -o -H newc --owner=0:0 | if [[ $mode = legacy ]]; then cat; else gzip -1; fi) > "$iso/ram"
```

---

## 5. Lessons Learned

1. **Always test in QEMU + OVMF with `console=ttyS0,115200` and `panic=0` first.** On a physical laptop without a serial port, a fast panic or black screen is painful to diagnose; in QEMU, the exact call trace lands in a plain text file in seconds.
2. **Never assume a donor kernel's `.config` matches your host distro's kernel.** Uncompressed `cpio -H newc` is universally readable by any Linux kernel with initramfs support.
3. **Read the first error line before guessing.** Line 4 told us the exact cause immediately, saving hours of blind trial and error.

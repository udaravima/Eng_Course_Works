# Module 02 — Why the Original Diagnostic ISO Failed & How We Made It Bootable

> **Estimated reading time:** 25 minutes  
> **Prerequisites:** [Module 01 — How UEFI and Ventoy Boot](../01-fundamentals/lesson.md)

---

## 1. The Real-World Symptom

During a real laptop discrete-GPU investigation, we had a third-party Linux hardware diagnostic image (`donor-diag.iso`) on a Ventoy USB stick.

- When opened as an archive on Ubuntu, the ISO clearly contained `EFI/BOOT/BOOTX64.EFI`, a Linux kernel, and diagnostic tools.
- Yet when selected in **Ventoy (UEFI Normal Mode)** on the laptop, **it refused to boot**.

Why? Instead of guessing or blindly re-downloading ISOs, we ran a single read-only static inspection command:

```bash
xorriso -indev donor-diag.iso -report_el_torito plain -report_system_area plain
```

Here is the exact output that revealed the root cause in 1 second:

```text
Drive current: -indev 'donor-diag.iso'
Media summary: 1 session, 183899 data blocks,  359m data, 68.8g free
Volume id    : 'DIAG_520'
xorriso : NOTE : No El Torito information was loaded
xorriso : NOTE : No System Area was loaded
```

---

## 2. Root Cause: A "FAT32-Extract Archive" Masquerading as a Bootable ISO

Look at those last two lines:
- **`No El Torito information was loaded`** — Sector 17 does **not** have an El Torito Boot Record, there is **no** Boot Catalog, and there is **no** embedded FAT `efi.img`.
- **`No System Area was loaded`** — Sectors 0–15 are empty (no hybrid MBR/GPT).

When we checked the README bundled inside the ISO, everything clicked: the original author intended users to **extract the files out of the ISO onto a freshly formatted FAT32 USB stick**.

Think back to Module 01:
- On a **FAT32 USB stick**, UEFI firmware natively reads FAT32 and directly executes `/EFI/BOOT/BOOTX64.EFI`. No El Torito catalog is needed!
- Inside an **`.iso` file on Ventoy**, Ventoy presents the file as a **virtual optical disc (ISO 9660)**. UEFI firmware does **not** scan ISO 9660 directories for `BOOTX64.EFI`; it requires an **El Torito UEFI boot entry (`0xEF`)** pointing to an embedded FAT image (`efi.img`).

Because `donor-diag.iso` was built as a plain **data-only ISO 9660 archive** (like a zip file with a `.iso` extension), Ventoy hit a dead end at Link 3 of the boot chain:

```text
Original Donor ISO (BROKEN in Ventoy):
  [Sectors 0-15: Empty]
  [Sector 16: ISO 9660 Primary Volume Descriptor]
  [Sector 17: Terminator — NO EL TORITO!]
  [Data tree: /EFI/BOOT/BOOTX64.EFI, /tiny/kernel, ...]  <-- UEFI cannot see this!

Rebuilt Bootable ISO (WORKS in Ventoy & QEMU):
  [Sector 16: ISO 9660 Primary Volume Descriptor]
  [Sector 17: El Torito Boot Record -> points to LBA 33]
  [Sector 33: El Torito Boot Catalog -> UEFI (0xEF) -> points to LBA 34]
  [Sector 34: efi.img (12 MiB FAT image containing /EFI/BOOT/BOOTX64.EFI)]
  [Data tree: /kernel, /ram, /DIAG-MARKER, /boot/grub/grub.cfg]
```

### A Second Hidden Problem Worth Fixing at the Same Time
Static inspection of the donor ISO's startup script also showed that it was **unsafe for controlled diagnostics**:
1. It automatically deleted prior log files on boot.
2. It immediately launched hardware tests without verifying the target PCI device ID first.

Rebuilding the ISO from scratch solved **both** problems at once: we got a standards-compliant UEFI El Torito ISO **and** a safe, RAM-only manual menu that checks hardware identity before running anything.

---

## 3. How We Rebuilt It to Boot Cleanly from Ventoy (5-Stage Pipeline)

Here is the exact engineering pipeline used to turn a kernel + tools into a rock-solid, Ventoy-compatible UEFI ISO — **without requiring `sudo` or mounting loop devices**.

```mermaid
flowchart LR
    A["1. Rootfs + BusyBox\n+ /init script"] -->|"cpio -H newc"| B["2. initramfs\n(iso/ram)"]
    C["3. grub.cfg +\nGRUB x86_64-efi"] -->|"grub-mkstandalone"| D["BOOTX64.EFI"]
    D -->|"mkfs.fat + mcopy"| E["4. FAT ESP image\n(iso/efi.img)"]
    B --> F["5. xorriso -as mkisofs\n-e efi.img -no-emul-boot"]
    E --> F
    G["Linux Kernel\n(iso/kernel)"] --> F
    F --> H["bootable-diag.iso"]
```

Let's examine each stage and **why** every flag matters.

### Stage 1: Build a Minimal In-RAM Root Filesystem (`initramfs`)
Instead of relying on Ventoy runtime hooks to mount a SquashFS file after boot, we pack our entire mini-Linux environment into an **initramfs** (*initial RAM filesystem*):
- Create standard directories: `dev`, `proc`, `sys`, `tmp`, `bin`, `out`.
- Copy a static **`busybox`** binary into `bin/` and symlink `bin/sh -> busybox`.
- Add our executable `/init` script (PID 1 — the very first userspace program the Linux kernel runs after booting).
- Pack the directory tree into a **`newc` format `cpio` archive**:

```bash
(cd rootfs && find . -print0 | cpio --null -o -H newc --owner=0:0) > iso/ram
```

> **Watch out for kernel decompressor support!**  
> Most modern distribution kernels support `gzip` (or `zstd`) compressed initramfs (`gzip -1 > iso/ram`). However, stripped-down custom diagnostic kernels (like the donor Linux 5.9.1 kernel we encountered) may be compiled **without** `CONFIG_RD_GZIP`! Passing an **uncompressed** `cpio -H newc` stream works on *every* Linux kernel that supports initramfs. (See [Case Study 01](../../case-studies/01-gzip-ramdisk-kernel-panic.md) for the exact kernel panic we hit and fixed!)

### Stage 2: Write a Device-Independent `grub.cfg`
Inside the ISO, GRUB2 needs to find `/kernel` and `/ram` regardless of whether the machine booted from a real DVD, a QEMU virtual CD-ROM (`cd0`), or a Ventoy virtual optical drive (`hd0,msdos1` / `cd0`).

**Never hardcode `(cd0)` or `(hd0)`!** Instead, drop a uniquely named empty marker file (e.g., `/DIAG-MARKER`) in the ISO root and tell GRUB to search for it:

```text
search --file --set=root /DIAG-MARKER
echo "Starting diagnostic environment in RAM"
linux /kernel quiet loglevel=3 console=ttyS0,115200 console=tty0 panic=0
initrd /ram
boot
```

Notice two crucial details on the `linux` line:
- `console=ttyS0,115200 console=tty0` sends kernel logs to **both** the laptop screen (`tty0`) **and** the virtual serial port (`ttyS0`) so QEMU can capture every single boot line to a text file!
- `panic=0` keeps a kernel panic on screen (and in the serial log) instead of immediately rebooting before you can read it.

### Stage 3: Build a Standalone `BOOTX64.EFI` with `grub-mkstandalone`
Normally, GRUB2 loads `.mod` drivers and `grub.cfg` from disk at runtime — which easily breaks if paths or drive letters differ under Ventoy.

`grub-mkstandalone` solves this by bundling a tiny internal `memdisk` **inside** `BOOTX64.EFI` containing both the GRUB modules and `boot/grub/grub.cfg`:

```bash
grub-mkstandalone \
  -O x86_64-efi \
  --locales="" --fonts="" --themes="" \
  --install-modules="linux normal search search_fs_file iso9660 fat part_gpt part_msdos echo all_video" \
  --modules="iso9660 search search_fs_file linux" \
  -o iso/EFI/BOOT/BOOTX64.EFI \
  "boot/grub/grub.cfg=iso/boot/grub/grub.cfg"
```

Why these exact modules?
- `iso9660` — lets GRUB read `/kernel`, `/ram`, and `/DIAG-MARKER` from the ISO 9660 filesystem.
- `search` + `search_fs_file` — powers `search --file --set=root /DIAG-MARKER`.
- `linux` — loads the Linux bzImage kernel and `initrd`.
- `fat`, `part_gpt`, `part_msdos`, `all_video` — handles UEFI partition layouts and GOP video output across real laptops and QEMU.

### Stage 4: Create the Embedded FAT EFI Image (`efi.img`) Without `sudo`
Now we wrap `BOOTX64.EFI` inside a FAT image that UEFI firmware (and Ventoy) can read natively:

```bash
truncate -s 12M iso/efi.img
mkfs.fat iso/efi.img
mmd -i iso/efi.img ::EFI ::EFI/BOOT
mcopy -i iso/efi.img iso/EFI/BOOT/BOOTX64.EFI ::EFI/BOOT/
```

Using `mtools` (`mmd`, `mcopy`) lets us populate the FAT image completely in userspace — no root privileges and no loop mounts needed.

### Stage 5: Package with `xorriso` (Adding the Missing El Torito Catalog!)
Finally, we build the `.iso` and explicitly register `efi.img` as a **UEFI no-emulation El Torito boot image**:

```bash
xorriso -as mkisofs \
  -quiet \
  -V DIAG_LIVE \
  -e efi.img \
  -no-emul-boot \
  -o bootable-diag.iso \
  iso/
```

- `-e efi.img` — creates the El Torito Boot Record (LBA 17) and Boot Catalog entry with **Platform ID `0xEF` (UEFI)** pointing to `efi.img`.
- `-no-emul-boot` — tells UEFI *not* to emulate a legacy 1.44 MB floppy disk; mount `efi.img` directly as a FAT volume.

Now let's compare `xorriso` on the rebuilt ISO against the broken donor ISO:

```text
Boot record  : El Torito
Volume id    : 'DIAG_LIVE'
El Torito catalog  : 33  1
El Torito cat path : /boot.catalog
El Torito images   :   N  Pltf  B   Emul  Ld_seg  Hdpt  Ldsiz         LBA
El Torito boot img :   1  UEFI  y   none  0x0000  0x00  24576          34
El Torito img path :   1  /efi.img
```

Look at that line: **`1  UEFI  y  none  ...  24576  34`** (`24576 × 512-byte virtual sectors = 12 MiB` = exact size of `efi.img`!). That single line proves the ISO now satisfies Link 3, Link 4, and Link 5 of the Ventoy UEFI boot chain.

---

## 4. Always Verify in QEMU + OVMF Before Touching Real Hardware

> **[Hardware / Hobbyist Track]**  
> Never test a newly built ISO by rebooting your main laptop first. Boot it in **QEMU with OVMF** (real open-source UEFI firmware) with serial output logged to a file:
>
> ```bash
> cp /usr/share/OVMF/OVMF_VARS_4M.fd test-vars.fd
> qemu-system-x86_64 \
>   -accel tcg -cpu max -m 2048 -smp 2 -machine q35 \
>   -nic none -nographic \
>   -drive if=pflash,format=raw,readonly=on,file=/usr/share/OVMF/OVMF_CODE_4M.fd \
>   -drive if=pflash,format=raw,file=test-vars.fd \
>   -cdrom bootable-diag.iso \
>   -no-reboot
> ```
>
> **What QEMU proves:** Your El Torito catalog, `efi.img`, `BOOTX64.EFI`, `grub.cfg`, kernel decompression, and `/init` menu all work end-to-end.  
> **What QEMU does NOT prove:** Physical laptop UEFI quirks, Secure Boot, Ventoy exFAT sector mapping, or real discrete GPU hardware behavior — those still require a careful physical test once QEMU passes.

> **[Grad / Honors Extension]**  
> **Why `Ldsiz = 24576` for a 12 MiB `efi.img` when ISO 9660 sectors are 2048 bytes:**  
> El Torito stores the boot image's **start address (`LBA`)** in 2048-byte CD-ROM sectors, *but* stores the **Sector Count (`Ldsiz`)** in **512-byte virtual sectors**!
> $$\frac{12 \times 1024 \times 1024\text{ bytes}}{512\text{ bytes/sector}} = 24{,}576\text{ sectors}$$
> Note also that the 16-bit `Sector Count` field in the El Torito catalog maxes out at `65,535` (32 MiB - 512 B). If your `efi.img` exceeds 32 MiB, `Sector Count` wraps or must be set to `0` (meaning "read until end of image" per UEFI 2.x), which older firmware sometimes mishandles. Keeping `efi.img` between **4 MiB and 16 MiB** avoids this entire class of firmware bugs!

---

## Next Step
- Test your understanding with [Check Yourself](./check-yourself.md).
- Then get hands-on in [Lab 01 — Inspect, Break, and Build a Bootable UEFI ISO](../../labs/lab-01-starter/README.md).
- After that, continue with [Module 03 — What Runs Before Your Disk Is Unlocked](../03-before-the-disk-is-unlocked/lesson.md).

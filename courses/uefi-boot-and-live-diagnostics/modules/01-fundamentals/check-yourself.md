# Check Yourself — Module 01

Answer these questions in your own words before peeking at the solutions.

---

### Question 1
Why does a Ventoy USB stick use **two** partitions (`Ventoy` in exFAT + `VTOYEFI` in FAT16/FAT32) instead of one big exFAT partition?

<details>
<summary>Answer</summary>

Motherboard UEFI firmware is only guaranteed to have a built-in driver for **FAT** (FAT12/16/32), not exFAT. So UEFI needs the small `VTOYEFI` FAT partition to load Ventoy's `BOOTX64.EFI`. Once Ventoy is running, Ventoy loads its own exFAT driver to read large (>4 GiB) `.iso` files from the main `Ventoy` partition (which FAT32 could not hold because of FAT32's 4 GiB max file size).

</details>

---

### Question 2
Suppose you create an `.iso` file and place a valid `EFI/BOOT/BOOTX64.EFI` file inside its root directory. Why will UEFI firmware (and Ventoy) **still** fail to boot it?

<details>
<summary>Answer</summary>

Because UEFI firmware does **not** natively read ISO 9660 directories to look for `EFI/BOOT/BOOTX64.EFI`. To boot an ISO in UEFI mode, the ISO must contain an **El Torito Boot Record** (at LBA 17), a **Boot Catalog** with a UEFI entry (`Platform ID = 0xEF`), and an embedded **FAT filesystem image** (`efi.img`) that contains `/EFI/BOOT/BOOTX64.EFI`.

</details>

---

### Question 3
Why is a **RAM-only** diagnostic ISO (where GRUB loads both `/kernel` and the entire `/ram` initramfs into memory) much more reliable across different laptops and Ventoy versions than a standard live Linux ISO that mounts a SquashFS file from the ISO after boot?

<details>
<summary>Answer</summary>

Once the Linux kernel starts and calls `ExitBootServices()`, UEFI's virtual block device from Ventoy disappears. A normal live ISO relies on special runtime hooks (like Ventoy's `dm-linear` hook) to find the `.iso` file again from inside Linux. A RAM-only ISO has already loaded its entire root filesystem into RAM during the GRUB stage, so the kernel never needs to touch the `.iso` again after booting.

</details>

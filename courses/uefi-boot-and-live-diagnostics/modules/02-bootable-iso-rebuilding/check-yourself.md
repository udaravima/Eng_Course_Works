# Check Yourself — Module 02

Answer these questions before checking the solutions.

---

### Question 1
You run `xorriso -indev mystery.iso -report_el_torito plain` and see `No El Torito information was loaded`, even though `mystery.iso` contains `/EFI/BOOT/BOOTX64.EFI`. What kind of ISO is this, and why did it fail in Ventoy?

<details>
<summary>Answer</summary>

It is a **data-only ISO 9660 archive** (likely intended to be extracted onto a FAT32 USB stick). It failed in Ventoy because Ventoy boots ISOs as virtual optical discs via **El Torito**, and without an El Torito Boot Record + UEFI Boot Catalog entry pointing to an embedded FAT image (`efi.img`), neither UEFI nor Ventoy can find a bootable EFI image.

</details>

---

### Question 2
In `grub.cfg`, why did we use `search --file --set=root /DIAG-MARKER` instead of hardcoding `set root=(cd0)`?

<details>
<summary>Answer</summary>

Different UEFI firmwares, QEMU configurations, and Ventoy versions name the virtual optical device differently (`cd0`, `hd0`, `hd1`, etc.). Searching for a uniquely named marker file in the ISO root guarantees GRUB finds the right filesystem regardless of device numbering.

</details>

---

### Question 3
Why is it a good practice to keep `efi.img` between 4 MiB and 16 MiB (e.g., 12 MiB) instead of making it 64 MiB?

<details>
<summary>Answer</summary>

The El Torito Boot Catalog stores the boot image size in a **16-bit count of 512-byte sectors**, which caps out at `65,535 × 512 ≈ 32 MiB`. Images larger than 32 MiB rely on a special `0` ("auto-size") convention that some older UEFI firmwares mishandle. Keeping `efi.img` at 4–16 MiB is universally compatible.

</details>

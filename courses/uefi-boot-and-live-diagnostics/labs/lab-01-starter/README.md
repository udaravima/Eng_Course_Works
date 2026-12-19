# Lab 01 — Inspect, Break, and Build a Bootable UEFI ISO

> **Time:** 30–45 minutes  
> **Requires:** `python3`, `xorriso`, `dosfstools` (`mkfs.fat`), `mtools` (`mmd`, `mcopy`); optional `grub-efi-amd64-bin`, `qemu-system-x86`, `ovmf` for live VM boot testing  
> **Safety:** Runs 100% inside a local temporary directory. Zero `sudo`, zero disk writes outside `./out/`.

---

## Objectives

In this lab, you will reproduce the exact Ventoy boot failure from Module 02 on your own laptop and fix it:

1. **Build a broken "data-only" ISO** that contains `/EFI/BOOT/BOOTX64.EFI` in its ISO directory tree, just like the unbootable donor diagnostic ISO.
2. **Write a Python binary inspector (`inspect_iso.py`)** that reads Sector 16 (Primary Volume Descriptor), Sector 17 (El Torito Boot Record), and the El Torito Boot Catalog directly from raw `.iso` bytes.
3. **Fix `build_iso.sh`** to wrap `BOOTX64.EFI` inside a 12 MiB FAT image (`efi.img`) and register it with `xorriso -as mkisofs -e efi.img -no-emul-boot`.
4. **Verify** that both your Python inspector and `xorriso -report_el_torito plain` confirm a valid UEFI (`0xEF`) El Torito boot image.

---

## Step-by-Step Instructions

### Step 1 — Run the Broken Starter Build
```bash
cd starter
bash build_iso.sh
```

**Checkpoint 1:** You should see `out/broken-data-only.iso` created. Run `xorriso` on it:
```bash
xorriso -indev out/broken-data-only.iso -report_el_torito plain -report_system_area plain
```
Look for the exact failure signature from Module 02:
```text
xorriso : NOTE : No El Torito information was loaded
xorriso : NOTE : No System Area was loaded
```

### Step 2 — Complete the Raw Byte Inspector (`starter/inspect_iso.py`)
Open `starter/inspect_iso.py` and fill in the `TODO` sections:
1. Read Sector 17 (`offset = 17 * 2048`) and check:
   - Byte `0` is `0x00` (Boot Record Volume Descriptor)
   - Bytes `1..6` are `b"CD001\x01"`
   - Bytes `7..30` start with `b"EL TORITO SPECIFICATION"`
   - Bytes `71..75` (`0x47..0x4b`) decode as a little-endian 32-bit unsigned integer (`<I`) giving `catalog_lba`.
2. Read the Boot Catalog at `catalog_lba * 2048`:
   - Verify the Validation Entry (first 32 bytes): byte `0 == 0x01`, bytes `30..32 == b"\x55\xaa"`.
   - Scan subsequent 32-byte entries for a UEFI boot entry:
     - Either the Initial/Default Entry (bytes `32..64`) when the Validation Entry's Platform ID (byte `1`) is `0xEF`, **or** a Section Header (`0x90`/`0x91`) with Platform ID `0xEF` followed by a bootable Section Entry (`byte[0] == 0x88`).
   - Extract `emulation` (byte `1`), `sector_count` (`<H` at offset `6..8`), and `load_rba` (`<I` at offset `8..12`).

Test your inspector on the broken ISO:
```bash
python3 inspect_iso.py out/broken-data-only.iso
```
**Checkpoint 2:** Your script should print the Volume ID (`BROKEN_DATA_ONLY`) and report **`VERDICT: NOT UEFI-BOOTABLE (no El Torito Boot Record at LBA 17)`**.

### Step 3 — Fix `starter/build_iso.sh` to Produce a Bootable UEFI ISO
Open `starter/build_iso.sh` and complete the `TODO` block:
1. Create a 12 MiB FAT image (`out/stage_fixed/efi.img`) using `truncate -s 12M` and `mkfs.fat`.
2. Create `::EFI` and `::EFI/BOOT` inside `efi.img` with `mmd`, and copy `BOOTX64.EFI` into `::EFI/BOOT/` with `mcopy`.
3. Build `out/fixed-uefi-bootable.iso` with `xorriso -as mkisofs -V FIXED_UEFI -e efi.img -no-emul-boot ...`.

Run your fixed build and inspect it:
```bash
bash build_iso.sh
python3 inspect_iso.py out/fixed-uefi-bootable.iso
xorriso -indev out/fixed-uefi-bootable.iso -report_el_torito plain
```

**Checkpoint 3:** Both your Python inspector and `xorriso` should report:
- El Torito Boot Record present at LBA 17
- Platform ID `0xEF` (`UEFI`), Bootable (`0x88`), Emulation `none` (`0x00`)
- Boot image size `24576` 512-byte sectors (`12 MiB`) pointing to `/efi.img`

### Step 4 — Verify Against the Reference Solution
Run the automated verification suite in `solution/`:
```bash
bash ../solution/verify_lab.sh
```
**Expected output:** All checks print `[PASS]` and exit with code `0`.

---

## Optional: Boot Your ISO in QEMU + OVMF

> **[Hardware / Hobbyist Track]**  
> If you installed `grub-efi-amd64-bin`, `qemu-system-x86`, and `ovmf`, `solution/build_iso.sh` automatically embeds a real standalone GRUB2 `BOOTX64.EFI` that prints a banner over the serial port (`ttyS0`). You can boot `solution/out/fixed-uefi-bootable.iso` in QEMU + OVMF:
>
> ```bash
> cp /usr/share/OVMF/OVMF_VARS_4M.fd /tmp/lab01-vars.fd
> timeout 20 qemu-system-x86_64 \
>   -accel tcg -m 512 -machine q35 -nic none -nographic \
>   -drive if=pflash,format=raw,readonly=on,file=/usr/share/OVMF/OVMF_CODE_4M.fd \
>   -drive if=pflash,format=raw,file=/tmp/lab01-vars.fd \
>   -cdrom solution/out/fixed-uefi-bootable.iso
> ```
> You will watch OVMF discover the El Torito UEFI image, launch `BOOTX64.EFI`, find `/LAB01-MARKER`, and print the GRUB banner straight to your terminal!

---

## Tinker & Explore

Try these safe experiments after finishing the lab:

1. **Inspect a real Linux ISO on your own machine** (such as Ubuntu, Debian, or GParted) with `python3 solution/inspect_iso.py /path/to/any.iso`. Does it have *both* a Legacy BIOS entry (`0x00`) and a UEFI entry (`0xEF`)?
2. **Test the 32 MiB El Torito Sector Count limit:** Change `truncate -s 4M` to `truncate -s 40M` in `build_iso.sh` and re-run `xorriso -report_el_torito plain`. What value does `xorriso` put in `Ldsiz` once the image exceeds 32 MiB?
3. **Break the marker file:** Remove `LAB01-MARKER` from the ISO root and boot in QEMU. Watch what GRUB does when `search --file` fails — and notice how much easier it is to debug in QEMU than on a real laptop!

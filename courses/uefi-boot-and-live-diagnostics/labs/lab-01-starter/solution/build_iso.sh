#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")"
rm -rf out
mkdir -p out/stage_broken/EFI/BOOT out/stage_fixed/boot/grub out/stage_fixed/EFI/BOOT

# Marker file so GRUB finds the ISO root cleanly regardless of cd0/hd0 numbering
touch out/stage_fixed/LAB01-MARKER

cat > out/stage_fixed/boot/grub/grub.cfg <<'CFG'
serial --speed=115200 --unit=0 --word=8 --parity=no --stop=1
terminal_input console serial
terminal_output console serial
search --file --set=root /LAB01-MARKER
echo "LAB01_UEFI_BOOT_OK: Found /LAB01-MARKER via El Torito UEFI GRUB2!"
halt
CFG

# Use real grub-mkstandalone if installed; otherwise fall back to a minimal PE/COFF placeholder
if command -v grub-mkstandalone >/dev/null 2>&1 && [[ -d /usr/lib/grub/x86_64-efi ]]; then
    grub-mkstandalone \
      -O x86_64-efi \
      --locales="" --fonts="" --themes="" \
      --install-modules="normal search search_fs_file iso9660 fat part_gpt part_msdos echo serial halt all_video" \
      --modules="iso9660 search search_fs_file serial echo halt" \
      -o out/BOOTX64.EFI \
      "boot/grub/grub.cfg=out/stage_fixed/boot/grub/grub.cfg"
    echo "Built real standalone GRUB2 EFI binary: out/BOOTX64.EFI"
else
    printf 'MZ\x90\x00LAB01-DUMMY-EFI-PAYLOAD' > out/BOOTX64.EFI
    echo "Built placeholder EFI binary (install grub-efi-amd64-bin for QEMU boot): out/BOOTX64.EFI"
fi

# ---------------------------------------------------------------------------
# Part A: BROKEN data-only ISO (reproduces the donor diagnostic ISO bug)
# ---------------------------------------------------------------------------
cp out/BOOTX64.EFI out/stage_broken/EFI/BOOT/BOOTX64.EFI
xorriso -as mkisofs \
  -quiet \
  -V BROKEN_DATA_ONLY \
  -o out/broken-data-only.iso \
  out/stage_broken

echo "Built broken data-only ISO : out/broken-data-only.iso"

# ---------------------------------------------------------------------------
# Part B: FIXED UEFI-bootable ISO with embedded FAT efi.img + El Torito
# ---------------------------------------------------------------------------
cp out/BOOTX64.EFI out/stage_fixed/EFI/BOOT/BOOTX64.EFI
truncate -s 12M out/stage_fixed/efi.img
mkfs.fat out/stage_fixed/efi.img >/dev/null
mmd -i out/stage_fixed/efi.img ::EFI ::EFI/BOOT
mcopy -i out/stage_fixed/efi.img out/BOOTX64.EFI ::EFI/BOOT/

xorriso -as mkisofs \
  -quiet \
  -V FIXED_UEFI \
  -e efi.img \
  -no-emul-boot \
  -o out/fixed-uefi-bootable.iso \
  out/stage_fixed

echo "Built fixed UEFI ISO       : out/fixed-uefi-bootable.iso"

#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")"
mkdir -p out/stage_broken/EFI/BOOT out/stage_fixed

# Create a minimal placeholder EFI binary (starts with PE/COFF "MZ" header)
printf 'MZ\x90\x00LAB01-DUMMY-EFI-PAYLOAD' > out/BOOTX64.EFI

# ---------------------------------------------------------------------------
# Part A: Build a BROKEN data-only ISO (just like the donor diagnostic ISO)
# It has /EFI/BOOT/BOOTX64.EFI in the directory tree, but NO El Torito catalog.
# ---------------------------------------------------------------------------
cp out/BOOTX64.EFI out/stage_broken/EFI/BOOT/BOOTX64.EFI
xorriso -as mkisofs \
  -quiet \
  -V BROKEN_DATA_ONLY \
  -o out/broken-data-only.iso \
  out/stage_broken

echo "Built broken data-only ISO: out/broken-data-only.iso"

# ---------------------------------------------------------------------------
# Part B (TODO): Build a FIXED UEFI-bootable ISO with El Torito
# 1. Create a 12 MiB FAT image at out/stage_fixed/efi.img using truncate + mkfs.fat
# 2. Create ::EFI and ::EFI/BOOT inside efi.img with mmd, and copy out/BOOTX64.EFI with mcopy
# 3. Run xorriso -as mkisofs -V FIXED_UEFI -e efi.img -no-emul-boot -o out/fixed-uefi-bootable.iso out/stage_fixed
# ---------------------------------------------------------------------------
echo "TODO: Implement Part B to build out/fixed-uefi-bootable.iso"

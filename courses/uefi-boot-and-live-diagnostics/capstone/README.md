# Capstone — Self-Verifying Minimal Diagnostic ISO & QEMU Harness

## Goal

Combine everything from Modules 01–02, Lab 01, and Case Study 01 to build an automated, repeatable build-and-test pipeline for a RAM-only UEFI diagnostic ISO.

## Requirements

1. **Automated Build Script (`build.sh`):**
   - Packs a BusyBox `initramfs` containing a safe read-only `/init` menu (`s` = print PCI devices & kernel version, `q` = clean poweroff).
   - Supports a `--compress` toggle (`none` vs `gzip`) so you can target both stripped donor kernels and standard distribution kernels.
   - Generates a standalone `BOOTX64.EFI`, wraps it inside a 12 MiB `efi.img`, and outputs a UEFI El Torito ISO via `xorriso`.
2. **Static Gate (`inspect_iso.py`):**
   - Automatically fails the build if the output ISO lacks a valid El Torito `0xEF` no-emulation UEFI boot entry.
3. **Automated QEMU + OVMF Gate (`test-vm.sh`):**
   - Boots the ISO in headless QEMU + OVMF with `-serial file:vm.log` and a disposable virtual exFAT USB disk.
   - Fails immediately if `Kernel panic` appears in `vm.log`.
   - Passes only when the expected `READY` prompt appears in `vm.log` and the VM shuts down cleanly.

## Stretch Goal (`[Grad / Honors Extension]`)
- Add a **USB volume-serial guard** inside `/init` so the diagnostic menu refuses to write log files unless a virtual USB stick with the expected exFAT serial is attached (preventing accidental writes to any other drive).

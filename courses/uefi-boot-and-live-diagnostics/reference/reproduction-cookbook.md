# End-to-End Reproduction Cookbook

Use these copy-pasteable commands to inspect any `.iso`, rebuild a non-bootable diagnostic archive into a Ventoy-compatible UEFI ISO, and verify it in QEMU + OVMF before touching real hardware.

---

## 1. Static Preflight Check (Any `.iso`)

Always inspect an unknown ISO before copying it to Ventoy:

```bash
xorriso -indev mystery.iso -report_el_torito plain -report_system_area plain
```

- **Broken (data-only ISO):** `No El Torito information was loaded`
- **UEFI-bootable ISO:** `El Torito boot img : 1 UEFI y none ... /efi.img`

---

## 2. Build a RAM-Booting UEFI Diagnostic ISO (Rootless)

Assume `rootfs/` contains your minimal BusyBox filesystem (`bin/busybox`, `bin/sh -> busybox`, executable `init`) and `vmlinuz` is your Linux kernel:

```bash
mkdir -p iso/{EFI/BOOT,boot/grub}
cp vmlinuz iso/kernel
touch iso/DIAG-MARKER

# 1. Pack initramfs (use uncompressed cpio if donor kernel lacks CONFIG_RD_GZIP)
(cd rootfs && find . -print0 | cpio --null -o -H newc --owner=0:0) > iso/ram

# 2. Write device-independent grub.cfg
cat > iso/boot/grub/grub.cfg <<'CFG'
search --file --set=root /DIAG-MARKER
echo "Starting diagnostic environment in RAM"
linux /kernel quiet loglevel=3 console=ttyS0,115200 console=tty0 panic=0
initrd /ram
boot
CFG

# 3. Build standalone BOOTX64.EFI with embedded grub.cfg and modules
grub-mkstandalone \
  -O x86_64-efi \
  --locales="" --fonts="" --themes="" \
  --install-modules="linux normal search search_fs_file iso9660 fat part_gpt part_msdos echo all_video" \
  --modules="iso9660 search search_fs_file linux" \
  -o iso/EFI/BOOT/BOOTX64.EFI \
  "boot/grub/grub.cfg=iso/boot/grub/grub.cfg"

# 4. Wrap BOOTX64.EFI inside a 12 MiB FAT image (no sudo needed)
truncate -s 12M iso/efi.img
mkfs.fat iso/efi.img
mmd -i iso/efi.img ::EFI ::EFI/BOOT
mcopy -i iso/efi.img iso/EFI/BOOT/BOOTX64.EFI ::EFI/BOOT/

# 5. Build the final UEFI El Torito ISO
xorriso -as mkisofs \
  -quiet \
  -V DIAG_LIVE \
  -e efi.img \
  -no-emul-boot \
  -o diag-uefi.iso \
  iso
```

---

## 3. Automated QEMU + OVMF Serial Verification

```bash
cp /usr/share/OVMF/OVMF_VARS_4M.fd test-vars.fd
timeout 60 qemu-system-x86_64 \
  -accel tcg -cpu max -m 2048 -smp 2 -machine q35 \
  -nic none -display none \
  -serial file:boot.log \
  -drive if=pflash,format=raw,readonly=on,file=/usr/share/OVMF/OVMF_CODE_4M.fd \
  -drive if=pflash,format=raw,file=test-vars.fd \
  -cdrom diag-uefi.iso \
  -no-reboot || true

tail -n 30 boot.log
```

Confirm `boot.log` shows OVMF loading the DVD-ROM, GRUB printing `"Starting diagnostic environment in RAM"`, and your `/init` menu reaching its `READY` prompt with zero `Kernel panic` lines.

---

## 4. Deploy to Ventoy

1. Copy `diag-uefi.iso` to the exFAT `Ventoy` partition (Partition 1).
2. Verify checksum on the USB stick (`sha256sum diag-uefi.iso`).
3. Unmount cleanly (`sync` and eject).
4. Boot target machine -> UEFI boot menu -> select Ventoy USB -> choose `diag-uefi.iso` -> **Boot in normal mode**.

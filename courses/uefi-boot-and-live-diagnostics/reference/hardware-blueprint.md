# Hardware & Boot Architecture Blueprint

This reference preserves the exact byte offsets, partition layouts, `xorriso` flags, and QEMU + OVMF parameters used in UEFI / Ventoy diagnostic ISO engineering.

---

## 1. Ventoy USB Partition Layout

| Partition | Filesystem | Typical Size | Role |
| :--- | :--- | :--- | :--- |
| Partition 1 (`Ventoy`) | `exFAT` | Remaining drive capacity | Stores `.iso`, `.img`, and data files (>4 GiB supported) |
| Partition 2 (`VTOYEFI`) | `FAT16` / `FAT32` | 32 MiB | UEFI-readable ESP containing `/EFI/BOOT/BOOTX64.EFI` (Ventoy GRUB2 + exFAT driver) |

---

## 2. ISO 9660 & El Torito Byte-Level Map

All ISO 9660 Logical Block Addresses (LBAs) use **2048-byte sectors** (`offset = LBA * 2048`).

| LBA / Offset | Structure | Key Fields & Magic Bytes |
| :--- | :--- | :--- |
| LBA `0..15` (`0x0000..0x7FFF`) | System Area | 32 KiB; all zeros on plain ISO, or hybrid MBR/GPT on isohybrid images |
| LBA `16` (`0x8000`) | Primary Volume Descriptor (PVD) | `[0] = 0x01`, `[1..6] = "CD001\x01"`, `[40..71]` = Volume ID (ASCII) |
| LBA `17` (`0x8800`) | El Torito Boot Record Volume Descriptor | `[0] = 0x00`, `[1..6] = "CD001\x01"`, `[7..29] = "EL TORITO SPECIFICATION"`, `[71..74]` (`<I`) = Boot Catalog LBA |
| Boot Catalog LBA, bytes `0..31` | Validation Entry | `[0] = 0x01`, `[1]` = Platform ID (`0x00` x86 BIOS, `0xEF` UEFI), `[30..31] = 0x55 0xAA`, 16-bit word sum mod 65536 = `0` |
| Boot Catalog LBA, bytes `32..63` | Initial/Default Entry | `[0] = 0x88` (bootable), `[1] = 0x00` (no emulation), `[6..7]` (`<H`) = 512-byte sector count, `[8..11]` (`<I`) = Start LBA (2048-byte units) |
| Boot Catalog LBA, bytes `64+` | Optional Section Header (`0x90`/`0x91`) + Entries | Used on hybrid BIOS+UEFI ISOs to list a second `0xEF` UEFI entry after the `0x00` BIOS entry |

### Size Conversion Formula
- `Ldsiz` (El Torito Sector Count) is measured in **512-byte virtual sectors**, capped at 16-bit unsigned max (`65535` = 32 MiB - 512 B).
- Example: A **12 MiB** `efi.img` has `Ldsiz = (12 * 1024 * 1024) / 512 = 24576`.

---

## 3. Minimal GRUB2 Standalone Module Set (`x86_64-efi`)

| Module | Purpose |
| :--- | :--- |
| `iso9660` | Read `/kernel`, `/ram`, and marker file from the ISO 9660 root |
| `search`, `search_fs_file` | Locate ISO root dynamically via `search --file --set=root /MARKER` |
| `linux` | Load Linux bzImage kernel + initramfs into RAM |
| `fat`, `part_gpt`, `part_msdos` | Traverse UEFI FAT/GPT/MBR devices cleanly |
| `normal`, `echo`, `all_video` | Interactive scripting, status output, and UEFI GOP display drivers |
| `serial`, `halt` | Optional serial console output and clean QEMU shutdown |

---

## 4. QEMU + OVMF Virtual UEFI Test Harness

| Parameter | Value | Why |
| :--- | :--- | :--- |
| `-machine q35` | Modern PCIe Q35 chipset | Matches modern UEFI laptops better than legacy `i440fx` |
| `-accel tcg -cpu max -m 2048` | Software emulation, 2 GiB RAM | Works even without `/dev/kvm` privileges |
| `-drive if=pflash,format=raw,readonly=on,file=/usr/share/OVMF/OVMF_CODE_4M.fd` | OVMF UEFI code flash | Real open-source UEFI firmware |
| `-drive if=pflash,format=raw,file=test-vars.fd` | Per-run writable NVRAM copy | Prevents polluting shared firmware state |
| `-serial file:boot.log` | Virtual `ttyS0` log file | Captures every GRUB and kernel panic line reliably |
| `-nic none -no-reboot` | Offline + halt on panic | Keeps early tests isolated and preserves crash traces |

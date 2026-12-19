# Environment Setup & Verification

Everything in this course can be completed on a normal Linux laptop (or WSL2 / Linux VM) **without** rebooting your computer or risking your main operating system.

---

## 1. Software Requirements (Core Track)

To run the Python ISO 9660 / El Torito inspector in Lab 01, you only need **Python 3.8+**.

To build real UEFI-bootable `.iso` images and boot-test them in a virtual machine, install these standard open-source tools on Ubuntu/Debian:

```bash
sudo apt-get update
sudo apt-get install -y \
  python3 \
  xorriso \
  dosfstools \
  mtools \
  cpio \
  gzip \
  grub-efi-amd64-bin \
  grub-common \
  qemu-system-x86 \
  ovmf
```

| Tool / Package | What It Does |
| :--- | :--- |
| `python3` | Runs the static ISO 9660 / El Torito binary inspector and verification scripts |
| `xorriso` | Builds ISO 9660 images with El Torito boot catalogs, and inspects existing ISOs |
| `dosfstools` (`mkfs.fat`) | Formats an empty file as a FAT filesystem (`efi.img`) |
| `mtools` (`mmd`, `mcopy`) | Copies `BOOTX64.EFI` into `efi.img` **without** needing `sudo mount` |
| `grub-efi-amd64-bin` | Supplies the `x86_64-efi` GRUB modules for `grub-mkstandalone` |
| `cpio`, `gzip` | Packs a minimal Linux `initramfs` (in-RAM root filesystem) |
| `qemu-system-x86`, `ovmf` | Runs a virtual x86-64 PC with real UEFI firmware (OVMF) so you can watch your ISO boot |

---

## 2. One-Line Verification Command

Run this command to verify which tools are ready on your machine:

```bash
python3 --version && for t in xorriso mkfs.fat mcopy cpio grub-mkstandalone qemu-system-x86_64; do printf "%-20s %s\n" "$t" "$(command -v "$t" || echo MISSING)"; done && ls -1 /usr/share/OVMF/OVMF_CODE*.fd 2>/dev/null || echo "OVMF MISSING"
```

**Expected output (all tools installed):**
```text
Python 3.12.x
xorriso              /usr/bin/xorriso
mkfs.fat             /usr/bin/mkfs.fat
mcopy                /usr/bin/mcopy
cpio                 /usr/bin/cpio
grub-mkstandalone    /usr/bin/grub-mkstandalone
qemu-system-x86_64   /usr/bin/qemu-system-x86_64
/usr/share/OVMF/OVMF_CODE_4M.fd
```

> **Note:** On some Linux distributions, OVMF lives at `/usr/share/edk2/ovmf/OVMF_CODE.fd` or `/usr/share/OVMF/OVMF_CODE.fd`. Adjust the path in QEMU commands if yours differs.

---

## 3. Real Hardware Options & Safety Guardrails (Hobbyist Track)

> **[Hardware / Hobbyist Track]**  
> You do **not** need a real USB stick or target PC to finish this course, but if you want to test your finished ISO on a real Ventoy USB drive:
>
> | Option | Cost / Difficulty | Notes |
> | :--- | :--- | :--- |
> | **QEMU + OVMF (Virtual UEFI PC)** | Free / Beginner | Default path in this course. Zero risk to your host OS or BIOS. |
> | **Spare USB Stick + Ventoy** | ~$5–$10 / Beginner | Lets you copy `.iso` files directly onto an exFAT partition and boot on any spare x86-64 laptop/desktop. |
> | **Dual-Laptop Serial/SSH Test Bench** | Intermediate | Useful when diagnosing a faulty discrete GPU (dGPU) where the target laptop may freeze. |
>
> **Safety Guardrails:**
> - **Always test in QEMU + OVMF first** before booting a custom ISO on real hardware.
> - **Never flash BIOS/VBIOS** or run destructive disk tools from an unverified image.
> - **Disconnect unrelated USB drives** when testing auto-export scripts so you cannot accidentally write to the wrong volume.
> - **Keep Secure Boot in mind:** Unsigned custom `BOOTX64.EFI` binaries require Secure Boot to be disabled (or a MokManager-enrolled key) on physical hardware.

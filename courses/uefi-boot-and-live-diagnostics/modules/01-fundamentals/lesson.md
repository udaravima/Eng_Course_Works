# Module 01 — How UEFI and Ventoy Boot (From Power-On to ISO)

> **Estimated reading time:** 20 minutes  
> **Prerequisites:** Basic familiarity with files, folders, and the Linux terminal ([Foundations 00](../../../../foundations/README.md))

---

## 1. Why This Exists (The Concrete Problem)

When you buy a new laptop and plug in a **Ventoy** USB drive containing five `.iso` files (Ubuntu, Windows, GParted, a hardware diagnostic tool, etc.), something remarkable happens:

1. You never have to "burn" or re-format the USB drive for each OS.
2. You just copy `.iso` files onto the USB like ordinary documents.
3. At boot, Ventoy shows a menu of those `.iso` files and boots whichever one you pick.

Because Ventoy makes this look effortless, it is easy to assume that **any** `.iso` file containing boot files will boot in Ventoy. **That assumption is false** — and when a diagnostic ISO refuses to boot, you cannot fix it unless you understand every link in the boot chain.

---

## 2. Stage 1: What Happens When You Press Power (UEFI Boot)

Before an operating system (Linux or Windows) exists in memory, the computer runs **UEFI** (*Unified Extensible Firmware Interface*) — a small software system stored on a flash chip on the motherboard.

Unlike the old 1980s BIOS (which blindly ran 512 bytes of raw machine code from sector 0 of a disk), **UEFI understands filesystems**. Specifically, the UEFI specification requires every UEFI motherboard to understand **FAT** filesystems (FAT12, FAT16, FAT32).

Here is the exact chain when you tell UEFI to boot from a USB stick:

1. **Scan disks for partition tables:** UEFI reads the USB stick's partition table (MBR or **GPT** — *GUID Partition Table*).
2. **Find a FAT partition (the ESP):** UEFI looks for an **EFI System Partition (ESP)** formatted as FAT32 (or FAT16).
3. **Look for the fallback boot file:** When booting a removable USB drive (where no permanent OS entry is saved in motherboard NVRAM), UEFI looks for one exact file path on that FAT partition:
   - On 64-bit x86 PCs (`x86_64`): **`/EFI/BOOT/BOOTX64.EFI`**
   - On 64-bit ARM PCs (`aarch64`): `/EFI/BOOT/BOOTAA64.EFI`
4. **Execute it:** `BOOTX64.EFI` is a standard **PE/COFF executable** (the same binary format Windows `.exe` files use, compiled for UEFI). UEFI loads it into RAM and jumps to its entry point.

> **Key rule to remember:** UEFI firmware natively understands **FAT** partitions on disks. It does **not** natively understand `ext4`, `NTFS`, or `exFAT` — and for optical discs (`.iso` files), it relies on a special standard called **El Torito**.

---

## 3. Stage 2: How a Ventoy USB Drive Is Structured

When you install Ventoy onto a USB stick, Ventoy does **not** create one big partition. It creates **two** partitions with completely different jobs:

```text
+-------------------------------------------------------------------+
| Ventoy USB Stick (/dev/sdX)                                       |
+---------------------------------------------------+---------------+
| Partition 1 (exFAT — almost the whole drive)      | Partition 2   |
| Label: "Ventoy"                                   | Label:        |
|                                                   | "VTOYEFI"     |
| Holds your ordinary files:                        | (32 MiB FAT16)|
|  - ubuntu-24.04.iso                               |               |
|  - gparted-live.iso                               | Holds Ventoy: |
|  - diagnostic-tool.iso                            | /EFI/BOOT/    |
|  - notes.txt                                      |   BOOTX64.EFI |
|                                                   | /ventoy/...   |
+---------------------------------------------------+---------------+
```

Look closely at why this two-partition trick is so clever:

- **Partition 2 (`VTOYEFI`, ~32 MiB, FAT16/FAT32):** Because it is FAT, **UEFI firmware can read it directly**. UEFI loads `/EFI/BOOT/BOOTX64.EFI` from `VTOYEFI` — which is **Ventoy's customized GRUB2 bootloader** (plus Secure Boot shim if enabled).
- **Partition 1 (`Ventoy`, exFAT):** Why exFAT? Because FAT32 cannot store files larger than **4 GiB**, and modern OS ISOs (like Windows or Ubuntu Desktop) are 5–8 GiB! Once Ventoy's GRUB2 is running, **Ventoy's own exFAT driver** scans Partition 1 and lists every `.iso` file it finds in a menu.

---

## 4. Stage 3: What Ventoy Does When You Pick an `.iso` File

When you highlight `my-tool.iso` in Ventoy and press **Enter** (in UEFI Normal Mode), Ventoy does **not** extract all the files out of the ISO onto the USB stick. Instead, it performs a clever virtualization handoff:

```mermaid
flowchart TD
    A["1. Power On -> UEFI Firmware"] --> B["2. Reads VTOYEFI (FAT partition)"]
    B --> C["3. Launches Ventoy (GRUB2 + exFAT driver)"]
    C --> D["4. User picks my-tool.iso on Partition 1 (exFAT)"]
    D --> E["5. Ventoy maps ISO sectors as a Virtual Optical Drive (CD/DVD)"]
    E --> F["6. Ventoy inspects ISO 9660 + El Torito Boot Catalog"]
    F --> G{"Valid UEFI El Torito\nboot image found?"}
    G -- "Yes" --> H["7. Mounts embedded FAT image (efi.img) -> runs /EFI/BOOT/BOOTX64.EFI"]
    H --> I["8. ISO's GRUB2 loads Linux kernel + initramfs into RAM"]
    G -- "No" --> J["FAIL: Not a bootable ISO!"]
```

Wait — why does Step 6 need **El Torito**? Can't Ventoy or UEFI just open the ISO and run `/EFI/BOOT/BOOTX64.EFI`?

Let's unpack **ISO 9660** and **El Torito** — this is the exact concept most people miss.

---

## 5. Stage 4: ISO 9660 and El Torito Explained Simply

An **`.iso` file** is a byte-for-byte image of a CD/DVD filesystem called **ISO 9660** (composed of **2048-byte sectors**, called LBAs — *Logical Block Addresses*).

### Plain ISO 9660 (Data-Only Disc)
A basic ISO 9660 image has:
- **Sectors 0–15 (first 32 KiB):** The **System Area** (all zeros on a plain data disc; optionally holds a hybrid MBR/GPT on hybrid USB-bootable ISOs).
- **Sector 16 (`0x8000`):** The **Primary Volume Descriptor (PVD)** — starts with `\x01CD001\x01`, stores the volume label (like `MODS_520`) and the pointer to the root directory.
- **Sector 17+:** Either a **Volume Descriptor Set Terminator** (`\xffCD001\x01`), or additional descriptors.

Notice what is **missing** from plain ISO 9660: **a way to tell firmware how to boot!**

### El Torito (The Boot Extension for ISO 9660)
To make a CD/DVD (or `.iso` file) bootable, the industry added the **El Torito** specification. It works like a chain of three pointers:

1. **Boot Record Volume Descriptor (Sector 17, `0x8800`):**
   - Starts with byte `0x00`, followed by `CD001\x01`, followed by the exact ASCII string **`EL TORITO SPECIFICATION`**.
   - At byte offset `0x47` inside Sector 17, it stores a 32-bit little-endian integer: the **LBA of the Boot Catalog**.
2. **El Torito Boot Catalog (e.g., Sector 33):**
   - Contains a **Validation Entry** (32 bytes, header ID `0x01`, magic bytes `0x55 0xAA` at offset 30–31, checksum = 0).
   - Contains one or more **Boot Entries** (each 32 bytes) listing:
     - **Platform ID:** `0x00` = Legacy x86 BIOS, **`0xEF` = UEFI**
     - **Boot indicator:** `0x88` = bootable
     - **Media emulation type:** `0x00` = **No Emulation** (`-no-emul-boot`)
     - **Start LBA & Sector Count:** Where the boot image lives inside the `.iso`.
3. **The Embedded EFI Boot Image (`efi.img`, e.g., Sector 34):**
   - For UEFI (`Platform ID = 0xEF`), the boot image pointed to by the El Torito catalog is **a small FAT filesystem image** (commonly 4–12 MiB, named `efi.img` or `efiboot.img`) embedded *inside* the `.iso`!
   - Inside that FAT image sits **`/EFI/BOOT/BOOTX64.EFI`** (typically GRUB2 or systemd-boot).

**Why does UEFI require a FAT image *inside* the ISO?**
Because UEFI firmware only guarantees a built-in driver for **FAT**, *not* ISO 9660! By wrapping `BOOTX64.EFI` inside an El Torito FAT image (`efi.img`), UEFI firmware (and Ventoy's UEFI chainloader) can mount that FAT image directly, execute `BOOTX64.EFI`, and let GRUB2's own `iso9660` driver read the rest of the `.iso` (like `/kernel` and `/ram`).

---

## 6. Two Ventoy Modes: Normal Mode vs. GRUB2 Mode

> **[Hardware / Hobbyist Track]**  
> When you select an ISO in Ventoy, you may see **Boot in normal mode** vs. **Boot in grub2 mode**:
> - **Normal mode (default):** Ventoy maps the ISO sectors as a virtual UEFI block device (using UEFI `BlockIo` protocol hooks) and chainloads the ISO's El Torito UEFI boot image (`efi.img` -> `BOOTX64.EFI`). This is the cleanest, most standard path for Linux and Windows ISOs.
> - **GRUB2 mode:** Ventoy skips the ISO's own bootloader and tries to parse the ISO's `/boot/grub/grub.cfg` directly using Ventoy's GRUB2. It only works for Linux ISOs whose layout Ventoy recognizes — and it **still** fails if the ISO has neither an El Torito catalog nor a standard GRUB layout.

> **[Grad / Honors Extension]**  
> **Why Ventoy hooks UEFI protocols instead of RAM-copying every ISO:**  
> A Windows or Ubuntu ISO can be 6–8 GiB, which may exceed available low memory or take tens of seconds to copy. In UEFI Normal Mode, Ventoy installs a resident UEFI driver (`ventoy_x64.efi`) that intercepts `EFI_BLOCK_IO_PROTOCOL` reads to a synthetic disk handle and translates every read LBA into the corresponding physical extent(s) on the exFAT partition (`Ventoy`). For Linux ISOs, Ventoy also injects a small kernel runtime hook (`ventoy_hook`) via an appended initramfs cpio archive so the Linux kernel's `dm-linear` device mapper can still see the ISO after `ExitBootServices()` tears down UEFI runtime block services!
>
> *Crucial implication for custom RAM-only diagnostic ISOs:* If your diagnostic ISO loads its entire kernel (`/kernel`) and entire root filesystem (`/ram`) into RAM during the GRUB stage (before `ExitBootServices()`), the booted Linux kernel **never needs to read the `.iso` again after booting**. That eliminates every `dm-linear` / Ventoy-hook fragility!

---

## 7. Summary of the Complete Causal Chain

| Link | Component | What It Expects | What Happens If Missing |
| :--- | :--- | :--- | :--- |
| 1 | Motherboard UEFI | FAT partition (`VTOYEFI`) with `/EFI/BOOT/BOOTX64.EFI` | USB stick doesn't appear in UEFI boot menu |
| 2 | Ventoy | `.iso` files on Partition 1 (exFAT) | ISO doesn't appear in Ventoy menu |
| 3 | El Torito Boot Record (LBA 17) | `EL TORITO SPECIFICATION` + Boot Catalog LBA | Firmware/Ventoy sees a **data-only disc**, refuses to boot |
| 4 | El Torito UEFI Entry (`0xEF`) | LBA pointing to embedded FAT image (`efi.img`) | Legacy-only ISO won't boot on UEFI-only laptops |
| 5 | `efi.img` (FAT) | `/EFI/BOOT/BOOTX64.EFI` (standalone GRUB2) | UEFI drops back to menu or UEFI shell |
| 6 | GRUB2 (`grub.cfg`) | Finds ISO root (`search --file`), loads `/kernel` & `/ram` | Drops to `grub>` prompt |
| 7 | Linux Kernel | Matching decompressor for `/ram` (`cpio` / `gzip`) | Early `Kernel panic - not syncing: Could not decompress initial ramdisk image` |

---

## Next Step
- Check your understanding with [Check Yourself](./check-yourself.md).
- Then continue to [Module 02 — Why the Donor ISO Failed & How to Rebuild It](../02-bootable-iso-rebuilding/lesson.md).

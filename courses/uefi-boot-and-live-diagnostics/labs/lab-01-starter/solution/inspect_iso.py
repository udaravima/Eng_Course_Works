#!/usr/bin/env python3
"""Reference ISO 9660 / El Torito UEFI inspector for Lab 01.

Reads raw ISO 9660 sectors (2048 bytes each) with zero external dependencies
and determines whether an ISO image has a valid UEFI (0xEF) El Torito boot
entry suitable for Ventoy UEFI Normal Mode and OVMF/UEFI firmware.
"""

import pathlib
import struct
import sys

SECTOR_SIZE = 2048
PLATFORM_NAMES = {
    0x00: "x86 Legacy BIOS",
    0x01: "PowerPC",
    0x02: "Mac",
    0xEF: "UEFI",
}
EMUL_NAMES = {
    0x00: "none (no-emul-boot)",
    0x01: "1.2M floppy",
    0x02: "1.44M floppy",
    0x03: "2.88M floppy",
    0x04: "hard disk",
}


def read_sector(fp, lba: int) -> bytes:
    fp.seek(lba * SECTOR_SIZE)
    return fp.read(SECTOR_SIZE)


def find_el_torito_boot_record(fp):
    """Scan Volume Descriptors starting at LBA 16 for the El Torito Boot Record."""
    lba = 16
    vol_id = None
    catalog_lba = None

    while lba < 64:
        sec = read_sector(fp, lba)
        if len(sec) < SECTOR_SIZE:
            break
        vd_type = sec[0]
        if sec[1:7] != b"CD001\x01":
            break
        if vd_type == 0x01 and vol_id is None:
            vol_id = sec[40:72].decode("ascii", errors="replace").strip()
        elif vd_type == 0x00 and sec[7:30] == b"EL TORITO SPECIFICATION":
            catalog_lba = struct.unpack_from("<I", sec, 71)[0]
        elif vd_type == 0xFF:
            break
        lba += 1

    return vol_id, catalog_lba


def parse_boot_catalog(catalog: bytes):
    """Parse El Torito Validation, Initial/Default, and Section entries."""
    entries = []
    if len(catalog) < 64:
        return False, entries

    # Validation Entry (bytes 0..32)
    val = catalog[0:32]
    if val[0] != 0x01 or val[30:32] != b"\x55\xaa":
        return False, entries

    # Verify 16-bit word checksum == 0 mod 65536
    words = struct.unpack("<16H", val)
    if sum(words) % 65536 != 0:
        return False, entries

    default_platform = val[1]

    # Initial/Default Entry (bytes 32..64)
    init = catalog[32:64]
    if init[0] == 0x88:
        entries.append({
            "platform": default_platform,
            "emulation": init[1],
            "sector_count_512": struct.unpack_from("<H", init, 6)[0],
            "load_lba": struct.unpack_from("<I", init, 8)[0],
        })

    # Optional Section Headers + Section Entries (bytes 64..)
    offset = 64
    current_platform = default_platform
    while offset + 32 <= len(catalog):
        rec = catalog[offset : offset + 32]
        if rec == b"\x00" * 32:
            break
        header_id = rec[0]
        if header_id in (0x90, 0x91):
            current_platform = rec[1]
            count = struct.unpack_from("<H", rec, 2)[0]
            offset += 32
            for _ in range(count):
                if offset + 32 > len(catalog):
                    break
                sec_ent = catalog[offset : offset + 32]
                if sec_ent[0] == 0x88:
                    entries.append({
                        "platform": current_platform,
                        "emulation": sec_ent[1],
                        "sector_count_512": struct.unpack_from("<H", sec_ent, 6)[0],
                        "load_lba": struct.unpack_from("<I", sec_ent, 8)[0],
                    })
                offset += 32
            if header_id == 0x91:
                break
        else:
            break

    return True, entries


def inspect_iso(path: pathlib.Path) -> int:
    with path.open("rb") as fp:
        vol_id, catalog_lba = find_el_torito_boot_record(fp)
        if vol_id is None:
            print(f"[ERROR] {path.name}: Not a valid ISO 9660 image (missing PVD at LBA 16)")
            return 2

        print(f"ISO File       : {path.name}")
        print(f"Volume ID      : {vol_id}")

        if catalog_lba is None:
            print("El Torito      : MISSING (no Boot Record Volume Descriptor)")
            print("VERDICT        : NOT UEFI-BOOTABLE (data-only ISO 9660 image)")
            return 1

        print(f"El Torito      : FOUND (Boot Catalog at LBA {catalog_lba})")
        catalog = read_sector(fp, catalog_lba)
        valid, entries = parse_boot_catalog(catalog)
        if not valid:
            print("Boot Catalog   : INVALID (bad validation entry or checksum)")
            print("VERDICT        : NOT UEFI-BOOTABLE")
            return 1

        uefi_found = False
        for idx, ent in enumerate(entries, start=1):
            plat = PLATFORM_NAMES.get(ent["platform"], f"0x{ent['platform']:02x}")
            emul = EMUL_NAMES.get(ent["emulation"], f"0x{ent['emulation']:02x}")
            size_kib = (ent["sector_count_512"] * 512) // 1024
            print(
                f"  Boot Entry #{idx}: platform={plat} (0x{ent['platform']:02x}), "
                f"emulation={emul}, sectors_512={ent['sector_count_512']} ({size_kib} KiB), "
                f"start_LBA={ent['load_lba']}"
            )
            if ent["platform"] == 0xEF and ent["emulation"] == 0x00:
                uefi_found = True

        if uefi_found:
            print("VERDICT        : UEFI-BOOTABLE (valid El Torito 0xEF no-emul-boot image)")
            return 0

        print("VERDICT        : NOT UEFI-BOOTABLE (no UEFI 0xEF no-emul-boot entry)")
        return 1


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print(f"Usage: {sys.argv[0]} <path/to/image.iso>", file=sys.stderr)
        sys.exit(2)
    sys.exit(inspect_iso(pathlib.Path(sys.argv[1])))

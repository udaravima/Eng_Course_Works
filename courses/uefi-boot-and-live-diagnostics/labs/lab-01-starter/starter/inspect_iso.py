#!/usr/bin/env python3
"""Starter ISO 9660 / El Torito UEFI inspector for Lab 01.

Complete the TODO sections to parse:
  1. Sector 17: El Torito Boot Record Volume Descriptor
  2. El Torito Boot Catalog: Validation Entry + UEFI (0xEF) Boot Entry
"""

import pathlib
import struct
import sys

SECTOR_SIZE = 2048


def read_sector(fp, lba: int) -> bytes:
    fp.seek(lba * SECTOR_SIZE)
    return fp.read(SECTOR_SIZE)


def inspect_iso(path: pathlib.Path) -> int:
    with path.open("rb") as fp:
        # Sector 16: Primary Volume Descriptor (PVD)
        pvd = read_sector(fp, 16)
        if len(pvd) < SECTOR_SIZE or pvd[0:7] != b"\x01CD001\x01":
            print(f"[ERROR] {path.name}: Not a valid ISO 9660 image (bad PVD at LBA 16)")
            return 2

        vol_id = pvd[40:72].decode("ascii", errors="replace").strip()
        print(f"ISO File       : {path.name}")
        print(f"Volume ID      : {vol_id}")

        # TODO 1: Read Sector 17 (El Torito Boot Record Volume Descriptor)
        # Check that:
        #   - brvd[0:7] == b"\x00CD001\x01"
        #   - brvd[7:30] == b"EL TORITO SPECIFICATION"
        # Extract catalog_lba = struct.unpack_from("<I", brvd, 71)[0]
        # If missing, print VERDICT: NOT UEFI-BOOTABLE and return 1.
        print("TODO: Implement Sector 17 El Torito Boot Record check.")
        return 1

        # TODO 2: Read Boot Catalog at catalog_lba
        # Verify Validation Entry (bytes 0..32):
        #   - catalog[0] == 0x01 and catalog[30:32] == b"\x55\xaa"
        # Find the UEFI (Platform ID 0xEF) boot entry (bootable == 0x88)
        # Print emulation type, 512-byte sector count, and start LBA.
        # Return 0 if a valid UEFI boot entry is found, else 1.


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print(f"Usage: {sys.argv[0]} <path/to/image.iso>", file=sys.stderr)
        sys.exit(2)
    sys.exit(inspect_iso(pathlib.Path(sys.argv[1])))

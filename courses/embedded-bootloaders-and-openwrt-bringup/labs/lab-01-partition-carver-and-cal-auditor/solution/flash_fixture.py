#!/usr/bin/env python3
"""Deterministic synthetic 1 MiB SPI-NAND flash image generator for Lab 01.

Models the exact partition protection patterns of an EN7528 GPON/Wi-Fi gateway
at 1:256 scale so tests run in milliseconds in pure Python 3 stdlib:
  - mtd0_bootloader (0x00000, 16 KiB)
  - mtd1_romfile    (0x04000, 16 KiB, all 0xFF)
  - mtd6_extfs      (0x08000, 128 KiB: 64 KiB primary + 64 KiB backup mirror)
      * Slot 0: RI         (valid=1, 256 B, all 0xFF)
      * Slot 1: SECURITY   (valid=1, 512 B, KV records + valid inverted CRC-32)
      * Slot 2: WIFI_2GCAL (valid=1, 580 B, all 0xFF, stored_crc32=0 -> blank trap!)
      * Slot 3: WIFI_5GCAL (valid=1, 1604 B, all 0xFF, stored_crc32=0 -> blank trap!)
      * Slot 4: OLD_CAL    (valid=0, invalidated/deleted slot -> sentinel trap!)
      * Slots 5..15: 0xFF  (erased flash -> 0xFF sentinel trap!)
  - mtd7_bosa       (0x28000, 16 KiB, optical laser cal with 0xAA55 magic)
  - mtd8_flag       (0x2c000, 16 KiB)
  - mtd9_flagback   (0x30000, 16 KiB, exact mirror of mtd8_flag)
  - mtd10_ri        (0x34000, 16 KiB, board identity — contains simulated serial/MAC)
  - mtd11_riback    (0x38000, 16 KiB, exact mirror of mtd10_ri)
"""

from __future__ import annotations

import struct
import zlib

FLASH_SIZE = 0x100000  # 1 MiB synthetic flash
EXTFS_ENTRY_FMT = "<I32sIII"  # valid, name[32], offset, size, stored_crc32 (48 B)

# Simulated per-unit secrets (test_lab.py verifies NONE of these leak into manifest.json!)
SIMULATED_SECRETS = (
    "OPID_PRIVATE_99",
    "BootPwd!UltraSecret42",
    "9f86d081884c7d659a2feaa0c55ad015",
    "SN-PRIVATE-884422",
)

PARTITIONS = (
    ("mtd0_bootloader", 0x00000, 0x04000),
    ("mtd1_romfile", 0x04000, 0x04000),
    ("mtd6_extfs", 0x08000, 0x20000),
    ("mtd7_bosa", 0x28000, 0x04000),
    ("mtd8_flag", 0x2C000, 0x04000),
    ("mtd9_flagback", 0x30000, 0x04000),
    ("mtd10_ri", 0x34000, 0x04000),
    ("mtd11_riback", 0x38000, 0x04000),
)


def _inv_crc32(data: bytes) -> int:
    return (~zlib.crc32(data)) & 0xFFFFFFFF


def _pack_kv(rec_type: str, key: str, value: str) -> bytes:
    kb = key.encode("ascii")
    vb = value.encode("ascii")
    hdr = f"KV{rec_type:2s}{len(kb):02d}{len(vb):04d}".encode("ascii")
    return hdr + kb + vb


def build_synthetic_flash() -> bytes:
    img = bytearray(b"\xff" * FLASH_SIZE)

    # 1. mtd0_bootloader: mock Block A + Block B header
    boot = b"7528DRAMC V1.8\x00" + b"\x18\x00\xf0\x0b" * 64 + b"Press 'x' or 'b' key\n\x00"
    img[0x00000 : 0x00000 + len(boot)] = boot

    # 2. mtd1_romfile stays all 0xFF (blank on reference hardware)

    # 3. mtd6_extfs (64 KiB primary + 64 KiB backup mirror)
    half = bytearray(b"\xff" * 0x10000)

    kv_stream = (
        _pack_kv("01", "EXT_OPID", SIMULATED_SECRETS[0])
        + _pack_kv("01", "EXT_BOOT_PWD", SIMULATED_SECRETS[1])
        + _pack_kv("02", "EXT_MD5_VAR", SIMULATED_SECRETS[2])
    )
    sec_blob = kv_stream + b"\x00" * (512 - len(kv_stream))
    sec_crc = _inv_crc32(sec_blob)

    # Place payloads inside primary half
    # Slot 0: RI @ 0x1000 (256 B, all 0xFF)
    # Slot 1: SECURITY @ 0x1400 (512 B, populated)
    half[0x1400 : 0x1400 + len(sec_blob)] = sec_blob
    # Slot 2: WIFI_2GCAL @ 0x2000 (580 B, all 0xFF)
    # Slot 3: WIFI_5GCAL @ 0x2800 (1604 B, all 0xFF)

    dir_specs = [
        (1, b"RI", 0x1000, 256, 0x00000000),
        (1, b"SECURITY", 0x1400, 512, sec_crc),
        (1, b"WIFI_2GCAL", 0x2000, 580, 0x00000000),
        (1, b"WIFI_5GCAL", 0x2800, 1604, 0x00000000),
        # Slot 4: invalidated entry (valid == 0) to catch `valid in (0, 1)` bug!
        (0, b"DELETED_SLOT", 0x3000, 128, 0x00000000),
    ]
    for idx, (valid, name, off, sz, crc) in enumerate(dir_specs):
        packed_name = name.ljust(32, b"\x00")
        struct.pack_into(EXTFS_ENTRY_FMT, half, idx * 48, valid, packed_name, off, sz, crc)

    # Write primary @ 0x08000 and identical backup @ 0x18000
    img[0x08000:0x18000] = half
    img[0x18000:0x28000] = half

    # 4. mtd7_bosa: optical laser calibration (magic 0xAA55 LE)
    bosa = struct.pack("<HH", 0xAA55, 0x0001) + b"UX3320S0_CAL_TABLE_V1" + b"\x24" * 64
    img[0x28000 : 0x28000 + len(bosa)] = bosa

    # 5. mtd8_flag & mtd9_flagback
    flag = b"BOOT_BANK=1\nIMAGE0_VALID=1\nIMAGE1_VALID=1\n\x00"
    img[0x2C000 : 0x2C000 + len(flag)] = flag
    img[0x30000 : 0x30000 + len(flag)] = flag

    # 6. mtd10_ri & mtd11_riback (contains simulated unit serial — must never leak to manifest!)
    ri = f"HW=G1425;SN={SIMULATED_SECRETS[3]};MAC=02:00:00:00:00:01\x00".encode("ascii")
    img[0x34000 : 0x34000 + len(ri)] = ri
    img[0x38000 : 0x38000 + len(ri)] = ri

    return bytes(img)

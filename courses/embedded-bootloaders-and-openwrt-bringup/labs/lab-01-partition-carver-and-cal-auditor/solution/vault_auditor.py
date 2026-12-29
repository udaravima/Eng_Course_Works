#!/usr/bin/env python3
"""Lab 01 Reference Solution — Read-Only Flash Partition Carver & Calibration Vault Auditor."""

from __future__ import annotations

import hashlib
import json
import re
import struct
import zlib
from pathlib import Path

from flash_fixture import EXTFS_ENTRY_FMT, PARTITIONS

KEY_ALLOWLIST_RE = re.compile(r"^[A-Z0-9_]{1,40}$")
MAX_EXTFS_ENTRIES = 16
ENTRY_SIZE = struct.calcsize(EXTFS_ENTRY_FMT)


def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def count_non_ff(data: bytes) -> int:
    return len(data) - data.count(0xFF)


def inverted_crc32(data: bytes) -> int:
    """Bitwise-inverted IEEE CRC-32 used by embedded extfs containers."""
    return (~zlib.crc32(data)) & 0xFFFFFFFF


def check_mirror_pair(primary: bytes, backup: bytes) -> dict:
    """Compare redundant flash mirrors and report non-0xFF occupancy."""
    non_ff = count_non_ff(primary)
    return {
        "matches": primary == backup,
        "size": len(primary),
        "non_ff_bytes": non_ff,
        "all_ff": non_ff == 0,
    }


def parse_extfs_entries(extfs_bytes: bytes) -> list[dict]:
    """Parse active (`valid == 1`) directory entries from the primary half of `extfs`."""
    half_len = len(extfs_bytes) // 2
    primary = extfs_bytes[:half_len]
    entries: list[dict] = []

    for idx in range(MAX_EXTFS_ENTRIES):
        valid, raw_name, data_offset, data_size, stored_crc32 = struct.unpack_from(
            EXTFS_ENTRY_FMT, primary, idx * ENTRY_SIZE
        )
        # Strict positive sentinel: ignore both deleted (0) and erased (0xFFFFFFFF) slots.
        if valid != 1:
            continue
        if data_size == 0 or data_offset + data_size > half_len:
            raise ValueError(f"extfs slot {idx} out of bounds: off={data_offset:#x} size={data_size:#x}")

        name = raw_name.split(b"\x00", 1)[0].decode("ascii")
        payload = primary[data_offset : data_offset + data_size]
        non_ff = count_non_ff(payload)
        crc_ok = inverted_crc32(payload) == stored_crc32

        if non_ff == 0:
            status = "BLANK_FF_NEEDS_LIVE_DUMP"
        elif crc_ok:
            status = "VALID"
        else:
            status = "CRC_MISMATCH"

        entries.append(
            {
                "name": name,
                "offset": data_offset,
                "size": data_size,
                "non_ff_bytes": non_ff,
                "crc_ok": crc_ok,
                "status": status,
                "sha256": sha256_hex(payload),
            }
        )
    return entries


def extract_security_kv_keys(sec_bytes: bytes) -> list[str]:
    """Extract ONLY validated key names from `KV<2-type><2-klen><4-vlen><key><val>` records."""
    keys: list[str] = []
    pos = 0
    while pos + 10 <= len(sec_bytes) and sec_bytes[pos : pos + 2] == b"KV":
        # Exact widths prevent off-by-two slicing across secret values!
        _rec_type = sec_bytes[pos + 2 : pos + 4].decode("ascii")
        klen = int(sec_bytes[pos + 4 : pos + 6].decode("ascii"))
        vlen = int(sec_bytes[pos + 6 : pos + 10].decode("ascii"))
        end_rec = pos + 10 + klen + vlen
        if end_rec > len(sec_bytes):
            raise ValueError(f"Truncated KV record at offset {pos}")

        key = sec_bytes[pos + 10 : pos + 10 + klen].decode("ascii")
        if not KEY_ALLOWLIST_RE.fullmatch(key):
            raise ValueError(f"Rejected suspicious KV key name: {key!r}")
        keys.append(key)
        pos = end_rec
    return keys


def carve_and_audit_vault(flash_image: bytes, out_dir: Path | None = None) -> dict:
    """Carve all critical partitions and produce a redacted JSON-serializable audit manifest."""
    carved: dict[str, bytes] = {}
    partitions_report: dict[str, dict] = {}

    for name, offset, size in PARTITIONS:
        if offset + size > len(flash_image):
            raise ValueError(f"Partition {name} exceeds flash image size")
        blob = flash_image[offset : offset + size]
        carved[name] = blob
        non_ff = count_non_ff(blob)
        partitions_report[name] = {
            "offset": offset,
            "size": size,
            "non_ff_bytes": non_ff,
            "all_ff": non_ff == 0,
            "sha256": sha256_hex(blob),
        }
        if out_dir is not None:
            out_dir.mkdir(parents=True, exist_ok=True)
            (out_dir / f"{name}.bin").write_bytes(blob)

    extfs_blob = carved["mtd6_extfs"]
    half = len(extfs_blob) // 2
    mirrors = {
        "extfs_internal": check_mirror_pair(extfs_blob[:half], extfs_blob[half:]),
        "flag_pair": check_mirror_pair(carved["mtd8_flag"], carved["mtd9_flagback"]),
        "ri_pair": check_mirror_pair(carved["mtd10_ri"], carved["mtd11_riback"]),
    }

    extfs_entries = parse_extfs_entries(extfs_blob)
    kv_keys: list[str] = []
    warnings: list[str] = []

    for entry in extfs_entries:
        if entry["name"] == "SECURITY" and entry["status"] == "VALID":
            sec_slice = extfs_blob[entry["offset"] : entry["offset"] + entry["size"]]
            kv_keys = extract_security_kv_keys(sec_slice)
        if entry["name"].startswith("WIFI_") and entry["status"] == "BLANK_FF_NEEDS_LIVE_DUMP":
            warnings.append(f"{entry['name']} is all 0xFF in flash — capture live PCIe radio eFuse before flashing!")

    manifest = {
        "partitions": partitions_report,
        "mirrors": mirrors,
        "extfs_entries": extfs_entries,
        "security_kv_keys": kv_keys,
        "warnings": warnings,
    }
    if out_dir is not None:
        (out_dir / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return manifest

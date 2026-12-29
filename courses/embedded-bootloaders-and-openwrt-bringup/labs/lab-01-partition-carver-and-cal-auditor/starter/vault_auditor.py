#!/usr/bin/env python3
"""Lab 01 Starter — Read-Only Flash Partition Carver & Calibration Vault Auditor."""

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


def sha256_hex(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def count_non_ff(data: bytes) -> int:
    return len(data) - data.count(0xFF)


def inverted_crc32(data: bytes) -> int:
    """TODO 1: Return the 32-bit bitwise-inverted IEEE CRC-32 of `data`."""
    raise NotImplementedError("TODO 1: Implement inverted_crc32(data)")


def check_mirror_pair(primary: bytes, backup: bytes) -> dict:
    """TODO 2: Compare `primary` and `backup` mirrors and summarize flash occupancy.

    Return a dict with exact keys:
      - "matches": bool (True iff len and bytes of primary == backup)
      - "size": int (len(primary))
      - "non_ff_bytes": int (count of bytes != 0xFF in primary)
      - "all_ff": bool (True iff non_ff_bytes == 0)
    """
    raise NotImplementedError("TODO 2: Implement check_mirror_pair(primary, backup)")


def parse_extfs_entries(extfs_bytes: bytes) -> list[dict]:
    """TODO 3: Parse active (`valid == 1`) directory entries from the primary half of `extfs`.

    Layout:
      - `half_len = len(extfs_bytes) // 2`; `primary = extfs_bytes[:half_len]`
      - Up to `MAX_EXTFS_ENTRIES` (16) records at offset `idx * 48`, format `EXTFS_ENTRY_FMT` ("<I32sIII"):
          `(valid, raw_name, data_offset, data_size, stored_crc32)`
      - Rules:
          1. Ignore any entry where `valid != 1` (do NOT accept `valid == 0` or `0xFFFFFFFF`!).
          2. Verify bounds: `0 < data_size` and `data_offset + data_size <= half_len` (raise ValueError if out of bounds).
          3. Decode `name = raw_name.split(b"\\x00", 1)[0].decode("ascii")`.
          4. Extract `payload = primary[data_offset : data_offset + data_size]`, compute `non_ff = count_non_ff(payload)`,
             and `crc_ok = (inverted_crc32(payload) == stored_crc32)`.
          5. Set `status`:
               - `"BLANK_FF_NEEDS_LIVE_DUMP"` if `non_ff == 0`
               - `"VALID"` if `crc_ok`
               - `"CRC_MISMATCH"` otherwise
      - Return a list of dicts, each containing:
          `{"name": name, "offset": data_offset, "size": data_size, "non_ff_bytes": non_ff,
            "crc_ok": crc_ok, "status": status, "sha256": sha256_hex(payload)}`
    """
    raise NotImplementedError("TODO 3: Implement parse_extfs_entries(extfs_bytes)")


def extract_security_kv_keys(sec_bytes: bytes) -> list[str]:
    """TODO 4: Extract ONLY public key names from `KV<2-type><2-klen><4-vlen><key><val>` records.

    Rules:
      - Walk `pos` from 0 while `pos + 10 <= len(sec_bytes)` and `sec_bytes[pos:pos+2] == b"KV"`.
      - Bytes `pos+2 : pos+4` = 2-digit type (ASCII)
      - Bytes `pos+4 : pos+6` = 2-digit decimal `klen`
      - Bytes `pos+6 : pos+10` = 4-digit decimal `vlen`
      - Slice `key = sec_bytes[pos+10 : pos+10+klen].decode("ascii")`.
      - Validate `KEY_ALLOWLIST_RE.fullmatch(key)` (raise ValueError if invalid — prevents secret leaks!).
      - Advance `pos += 10 + klen + vlen` (discarding the secret value bytes completely).
    """
    raise NotImplementedError("TODO 4: Implement extract_security_kv_keys(sec_bytes)")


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

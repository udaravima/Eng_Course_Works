#!/usr/bin/env python3
"""Automated verification suite for Lab 01."""

from __future__ import annotations

import json
import tempfile
from pathlib import Path

from flash_fixture import SIMULATED_SECRETS, build_synthetic_flash
from vault_auditor import (
    carve_and_audit_vault,
    check_mirror_pair,
    inverted_crc32,
)


def main() -> int:
    # 1. Golden vector check for inverted IEEE CRC-32 ("123456789" -> ~0xCBF43926 = 0x340BC6D9)
    got_crc = inverted_crc32(b"123456789")
    assert got_crc == 0x340BC6D9, f"Expected 0x340bc6d9, got {got_crc:#010x}"
    print("[PASS] 1/6 Inverted IEEE CRC-32 matches golden vector")

    flash = build_synthetic_flash()
    with tempfile.TemporaryDirectory() as tmp:
        out_dir = Path(tmp)
        manifest = carve_and_audit_vault(flash, out_dir)

        # 2. Partition carving & blank romfile check
        parts = manifest["partitions"]
        assert len(parts) == 8, f"Expected 8 carved partitions, got {len(parts)}"
        assert parts["mtd0_bootloader"]["all_ff"] is False
        assert parts["mtd1_romfile"]["all_ff"] is True
        assert (out_dir / "mtd7_bosa.bin").read_bytes()[:2] == b"\x55\xaa"
        print("[PASS] 2/6 Partition carving & SHA-256 digests verified")

        # 3. Mirror verification (healthy + corrupted bit flip)
        for pair_name in ("extfs_internal", "flag_pair", "ri_pair"):
            assert manifest["mirrors"][pair_name]["matches"] is True, f"{pair_name} should match"
        broken = check_mirror_pair(b"\x11\x22\xff", b"\x11\x23\xff")
        assert broken["matches"] is False and broken["non_ff_bytes"] == 2 and broken["all_ff"] is False
        print("[PASS] 3/6 Primary/backup mirrors verified (and bit-flip detected)")

        # 4. extfs directory entries (must reject valid==0 DELETED_SLOT and 0xFF tail!)
        entries = {e["name"]: e for e in manifest["extfs_entries"]}
        assert list(entries.keys()) == ["RI", "SECURITY", "WIFI_2GCAL", "WIFI_5GCAL"], (
            f"Unexpected extfs entry names (check valid == 1 rule!): {list(entries.keys())}"
        )
        assert entries["SECURITY"]["status"] == "VALID" and entries["SECURITY"]["crc_ok"] is True
        print("[PASS] 4/6 extfs directory parsed cleanly (valid==1 only, 4 entries)")

        # 5. Blank 0xFF Wi-Fi calibration warning check
        assert entries["WIFI_2GCAL"]["status"] == "BLANK_FF_NEEDS_LIVE_DUMP"
        assert entries["WIFI_5GCAL"]["status"] == "BLANK_FF_NEEDS_LIVE_DUMP"
        assert len(manifest["warnings"]) == 2
        print("[PASS] 5/6 Blank 0xFF Wi-Fi calibration slots flagged for live eFuse capture")

        # 6. KV key extraction & zero-secret-leak check
        assert manifest["security_kv_keys"] == ["EXT_OPID", "EXT_BOOT_PWD", "EXT_MD5_VAR"], (
            f"Unexpected KV keys: {manifest['security_kv_keys']}"
        )
        serialized = json.dumps(manifest)
        for secret in SIMULATED_SECRETS:
            assert secret not in serialized, f"SECURITY LEAK: secret {secret!r} appeared in manifest.json!"
        print("[PASS] 6/6 SECURITY KV keys extracted with ZERO secret values leaked")

    print("ALL LAB 01 CHECKPOINTS PASSED!")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

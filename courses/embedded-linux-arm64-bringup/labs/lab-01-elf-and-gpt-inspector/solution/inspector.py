"""Lab 01 Solution: Boot-Chain ELF & Safe GPT Partition Inspector."""

from __future__ import annotations
import struct
from typing import Any

SECTOR_SIZE = 512

MACHINE_MAP = {
    0x0028: "EM_ARM",
    0x00B7: "EM_AARCH64",
}


def parse_elf_header(raw_bytes: bytes) -> dict[str, Any]:
    """Inspect the first 64 bytes of a raw firmware partition."""
    if not raw_bytes or all(b == 0 for b in raw_bytes):
        return {"status": "empty", "bits": 0, "machine": "NONE"}

    if len(raw_bytes) < 20 or raw_bytes[0:4] != b"\x7fELF":
        return {"status": "not-elf", "bits": 0, "machine": "UNKNOWN"}

    ei_class = raw_bytes[4]
    bits = 32 if ei_class == 1 else (64 if ei_class == 2 else 0)
    (e_machine,) = struct.unpack("<H", raw_bytes[18:20])
    machine = MACHINE_MAP.get(e_machine, "UNKNOWN")
    return {"status": "elf", "bits": bits, "machine": machine}


def can_boot_arm64(aboot_bytes: bytes, tz_bytes: bytes) -> bool:
    """Return True only when aboot is valid ELF and TrustZone is ELF64 AArch64."""
    aboot = parse_elf_header(aboot_bytes)
    tz = parse_elf_header(tz_bytes)
    if aboot["status"] != "elf":
        return False
    return tz["status"] == "elf" and tz["bits"] == 64 and tz["machine"] == "EM_AARCH64"


def validate_gpt_merge(
    partitions: list[dict[str, Any]],
    target_numbers: list[int],
    sacred_names: set[str],
) -> tuple[bool, int | str]:
    """Verify whether merging target_numbers partitions is 100% safe."""
    if not target_numbers:
        return False, "No target partitions specified"

    target_set = set(target_numbers)
    targets = [p for p in partitions if p["number"] in target_set]
    others = [p for p in partitions if p["number"] not in target_set]

    if len(targets) != len(target_set):
        return False, "One or more target partition numbers not found"

    for p in targets:
        if p["name"] in sacred_names:
            return False, f"Target partition p{p['number']} ({p['name']}) is sacred"
        if p["end"] < p["start"]:
            return False, f"Invalid sector range on p{p['number']}"

    targets.sort(key=lambda p: p["start"])
    min_start = targets[0]["start"]
    max_end = targets[-1]["end"]

    # Check that no non-target partition sits inside or overlaps [min_start, max_end]
    for other in others:
        if other["start"] <= max_end and other["end"] >= min_start:
            return (
                False,
                f"Non-target partition p{other['number']} ({other['name']}) "
                f"[{other['start']}..{other['end']}] overlaps target span [{min_start}..{max_end}]",
            )

    # Check contiguity of targets (no unexplained gaps or overlaps)
    for prev, nxt in zip(targets, targets[1:]):
        if nxt["start"] != prev["end"] + 1:
            return (
                False,
                f"Targets are not contiguous between p{prev['number']} (end={prev['end']}) "
                f"and p{nxt['number']} (start={nxt['start']})",
            )

    total_bytes = (max_end - min_start + 1) * SECTOR_SIZE
    return True, total_bytes

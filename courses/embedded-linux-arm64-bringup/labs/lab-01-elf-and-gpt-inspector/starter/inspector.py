"""Lab 01 Starter: Boot-Chain ELF & Safe GPT Partition Inspector.

Complete the three TODO functions below so all checks in test_lab01.py pass.
"""

from __future__ import annotations
import struct
from typing import Any

SECTOR_SIZE = 512


def parse_elf_header(raw_bytes: bytes) -> dict[str, Any]:
    """Inspect the first 64 bytes of a raw firmware partition.

    Returns a dictionary with keys:
      - status: "elf", "empty", or "not-elf"
      - bits: 32, 64, or 0
      - machine: "EM_ARM", "EM_AARCH64", "NONE", or "UNKNOWN"
    """
    # TODO 1:
    # 1. If raw_bytes is empty or all zero bytes, return empty status.
    # 2. Check bytes [0:4] == b"\x7fELF". If not, return not-elf status.
    # 3. Read byte 4 (EI_CLASS): 1 -> 32 bits, 2 -> 64 bits.
    # 4. Read little-endian uint16 at bytes [18:20] (e_machine):
    #    0x0028 -> "EM_ARM", 0x00B7 -> "EM_AARCH64", else "UNKNOWN".
    raise NotImplementedError("Implement parse_elf_header()")


def can_boot_arm64(aboot_bytes: bytes, tz_bytes: bytes) -> bool:
    """Return True if this device can safely switch from aboot into 64-bit Linux.

    Remember the Module 01 causal chain: aboot may be 32-bit, but TrustZone (tz)
    MUST be 64-bit ELF64 (EM_AARCH64) so EL3 can perform the 32->64-bit handoff.
    """
    # TODO 2: Use parse_elf_header() on aboot_bytes and tz_bytes.
    raise NotImplementedError("Implement can_boot_arm64()")


def validate_gpt_merge(
    partitions: list[dict[str, Any]],
    target_numbers: list[int],
    sacred_names: set[str],
) -> tuple[bool, int | str]:
    """Verify whether merging target_numbers partitions is 100% safe.

    Each partition dict has: {"number": int, "name": str, "start": int, "end": int}.
    Sector ranges [start, end] are inclusive (512 bytes per sector).

    Returns:
      - (True, total_reclaimed_bytes) if safe
      - (False, reason_string) if unsafe
    """
    # TODO 3:
    # 1. Split partitions into target partitions vs non-target partitions.
    # 2. Reject if any requested target number is missing or has a sacred name.
    # 3. Sort target partitions by start sector and verify contiguity
    #    (next.start == prev.end + 1) and no empty/inverted ranges.
    # 4. Compute [min_start, max_end] and verify NO non-target partition overlaps it.
    # 5. Compute total reclaimed bytes = (max_end - min_start + 1) * SECTOR_SIZE.
    raise NotImplementedError("Implement validate_gpt_merge()")

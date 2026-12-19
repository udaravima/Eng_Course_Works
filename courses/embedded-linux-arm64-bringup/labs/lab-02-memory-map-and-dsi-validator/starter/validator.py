"""Lab 02 Starter: Reserved Memory Map, Boot Offset & MIPI-DSI Validator."""

from __future__ import annotations
from typing import Any


def check_boot_offsets(boot_cfg: dict[str, int]) -> tuple[bool, int | str]:
    """Check whether the uncompressed kernel fits before tags_offset and ramdisk_offset.

    Keys in boot_cfg:
      base, kernel_offset, uncompressed_kernel_bytes, tags_offset, ramdisk_offset.
    Returns (True, headroom_bytes) if valid, or (False, reason) if colliding.
    """
    # TODO 1: Compute kernel_end, dtb_addr, ramdisk_addr and check for collisions.
    raise NotImplementedError("Implement check_boot_offsets()")


def check_reserved_memory(mem_cfg: dict[str, Any]) -> tuple[bool, int | str]:
    """Validate co-processor reserved-memory sizes, pool capacity, and fixed overlaps.

    Returns (True, pool_free_bytes) if valid, or (False, reason) on error.
    """
    # TODO 2:
    # 1. Verify every region has size >= min_required_size.
    # 2. Sum sizes of regions with in_pool == True and verify sum <= pool_size.
    # 3. Sort fixed-address regions (base is not None) and reject any overlap.
    raise NotImplementedError("Implement check_reserved_memory()")


def compute_dsi_timings(
    disp_cfg: dict[str, int], tolerance_pct: float = 1.0
) -> dict[str, Any]:
    """Compute htotal, vtotal, pixel_clock_hz, dsi_bit_clock_hz, error_pct, matches."""
    # TODO 3: Implement MIPI-DSI porch and serial bit-clock math from Module 04.
    raise NotImplementedError("Implement compute_dsi_timings()")

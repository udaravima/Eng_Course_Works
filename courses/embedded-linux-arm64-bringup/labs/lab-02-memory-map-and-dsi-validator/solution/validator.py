"""Lab 02 Solution: Reserved Memory Map, Boot Offset & MIPI-DSI Validator."""

from __future__ import annotations
from typing import Any


def check_boot_offsets(boot_cfg: dict[str, int]) -> tuple[bool, int | str]:
    """Check whether the uncompressed kernel fits before tags_offset and ramdisk_offset."""
    base = boot_cfg["base"]
    kernel_start = base + boot_cfg["kernel_offset"]
    kernel_end = kernel_start + boot_cfg["uncompressed_kernel_bytes"]
    dtb_addr = base + boot_cfg["tags_offset"]
    ramdisk_addr = base + boot_cfg["ramdisk_offset"]

    if kernel_end > dtb_addr:
        overlap = kernel_end - dtb_addr
        return False, f"Uncompressed kernel overwrites DTB by {overlap:,} bytes"
    if kernel_end > ramdisk_addr:
        overlap = kernel_end - ramdisk_addr
        return False, f"Uncompressed kernel overwrites initramfs by {overlap:,} bytes"
    if dtb_addr >= ramdisk_addr:
        return False, "DTB tags_offset must sit strictly before ramdisk_offset"

    return True, dtb_addr - kernel_end


def check_reserved_memory(mem_cfg: dict[str, Any]) -> tuple[bool, int | str]:
    """Validate co-processor reserved-memory sizes, pool capacity, and fixed overlaps."""
    pool_size = mem_cfg["pool_size"]
    regions = mem_cfg["regions"]

    pool_used = 0
    fixed: list[dict[str, Any]] = []

    for reg in regions:
        if reg["size"] < reg["min_required_size"]:
            return (
                False,
                f"{reg['name']} too small ({reg['size'] // (1024*1024)} MiB < "
                f"{reg['min_required_size'] // (1024*1024)} MiB required)",
            )
        if reg.get("in_pool"):
            pool_used += reg["size"]
        if reg.get("base") is not None:
            fixed.append(reg)

    if pool_used > pool_size:
        return (
            False,
            f"PIL pool overflow ({pool_used // (1024*1024)} MiB > "
            f"{pool_size // (1024*1024)} MiB available)",
        )

    fixed.sort(key=lambda r: r["base"])
    for prev, nxt in zip(fixed, fixed[1:]):
        if prev["base"] + prev["size"] > nxt["base"]:
            return (
                False,
                f"Fixed region {prev['name']} overlaps {nxt['name']}",
            )

    return True, pool_size - pool_used


def compute_dsi_timings(
    disp_cfg: dict[str, int], tolerance_pct: float = 1.0
) -> dict[str, Any]:
    """Compute htotal, vtotal, pixel_clock_hz, dsi_bit_clock_hz, error_pct, matches."""
    htotal = disp_cfg["width"] + disp_cfg["hfp"] + disp_cfg["hpw"] + disp_cfg["hbp"]
    vtotal = disp_cfg["height"] + disp_cfg["vfp"] + disp_cfg["vpw"] + disp_cfg["vbp"]
    pixel_clock_hz = htotal * vtotal * disp_cfg["fps"]
    dsi_bit_clock_hz = (pixel_clock_hz * disp_cfg["bpp"]) / disp_cfg["lanes"]
    vendor_hz = disp_cfg["vendor_clock_hz"]
    error_pct = abs(dsi_bit_clock_hz - vendor_hz) / vendor_hz * 100.0
    return {
        "htotal": htotal,
        "vtotal": vtotal,
        "pixel_clock_hz": pixel_clock_hz,
        "dsi_bit_clock_hz": dsi_bit_clock_hz,
        "error_pct": error_pct,
        "matches": error_pct <= tolerance_pct,
    }

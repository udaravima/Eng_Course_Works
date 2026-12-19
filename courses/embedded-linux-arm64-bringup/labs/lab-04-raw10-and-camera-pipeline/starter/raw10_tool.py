"""Lab 04 Part A Starter: MIPI RAW10 Bayer Unpacker & CSI-2 Bandwidth Tool."""

from __future__ import annotations
from pathlib import Path
from typing import Any


def compute_csi2_metrics(
    width: int, height: int, llp: int, fll: int, fps: int, bpp: int, lanes: int
) -> dict[str, Any]:
    """Compute RAW10 stride, frame size, pixel rate, per-lane Mbps, and DDR link freq (MHz)."""
    # TODO 1: Implement exact formulas from Module 09.
    # Return dict with keys:
    #   stride_bytes, frame_bytes, pixel_rate_hz, lane_mbps, ddr_link_freq_mhz
    raise NotImplementedError("Implement compute_csi2_metrics()")


def unpack_raw10_row(row_bytes: bytes, width: int) -> list[int]:
    """Unpack one row of MIPI RAW10 packed bytes (5 bytes -> 4 10-bit pixels)."""
    # TODO 2: Validate width % 4 == 0 and len(row_bytes) == (width * 5) // 4,
    # then unpack every 5-byte group into four 10-bit integers (0..1023).
    raise NotImplementedError("Implement unpack_raw10_row()")


def debayer_gbrg_2x2(pixels_2d: list[list[int]]) -> list[list[tuple[int, int, int]]]:
    """Debayer a 10-bit GBRG Bayer frame into an 8-bit half-res RGB image.

    Each 2x2 Bayer cell:
      (y,   x)   = G1    (y,   x+1) = B
      (y+1, x)   = R     (y+1, x+1) = G2
    Convert 10-bit values to 8-bit by shifting right by 2 (val >> 2).
    """
    # TODO 3: Implement 2x2 GBRG -> RGB888 conversion.
    raise NotImplementedError("Implement debayer_gbrg_2x2()")


def write_ppm(path: Path, rgb_2d: list[list[tuple[int, int, int]]]) -> None:
    """Write an 8-bit RGB 2D array to a plain P3 PPM image file (provided)."""
    h = len(rgb_2d)
    w = len(rgb_2d[0]) if h else 0
    lines = [f"P3\n{w} {h}\n255\n"]
    for row in rgb_2d:
        lines.append(" ".join(f"{r} {g} {b}" for r, g, b in row) + "\n")
    path.write_text("".join(lines), encoding="utf-8")

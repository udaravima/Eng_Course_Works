"""Lab 04 Part A Solution: MIPI RAW10 Bayer Unpacker & CSI-2 Bandwidth Tool."""

from __future__ import annotations
from pathlib import Path
from typing import Any


def compute_csi2_metrics(
    width: int, height: int, llp: int, fll: int, fps: int, bpp: int, lanes: int
) -> dict[str, Any]:
    """Compute RAW10 stride, frame size, pixel rate, per-lane Mbps, and DDR link freq (MHz)."""
    stride_bytes = (width * bpp) // 8
    frame_bytes = stride_bytes * height
    pixel_rate_hz = llp * fll * fps
    lane_mbps = (pixel_rate_hz * bpp) / lanes / 1e6
    ddr_link_freq_mhz = lane_mbps / 2.0
    return {
        "stride_bytes": stride_bytes,
        "frame_bytes": frame_bytes,
        "pixel_rate_hz": pixel_rate_hz,
        "lane_mbps": lane_mbps,
        "ddr_link_freq_mhz": ddr_link_freq_mhz,
    }


def unpack_raw10_row(row_bytes: bytes, width: int) -> list[int]:
    """Unpack one row of MIPI RAW10 packed bytes (5 bytes -> 4 10-bit pixels)."""
    if width % 4 != 0:
        raise ValueError(f"MIPI RAW10 width must be divisible by 4, got {width}")
    expected_len = (width * 5) // 4
    if len(row_bytes) != expected_len:
        raise ValueError(f"Expected {expected_len} bytes, got {len(row_bytes)}")

    out: list[int] = []
    for i in range(0, expected_len, 5):
        b0, b1, b2, b3, b4 = row_bytes[i : i + 5]
        out.append((b0 << 2) | (b4 & 0x03))
        out.append((b1 << 2) | ((b4 >> 2) & 0x03))
        out.append((b2 << 2) | ((b4 >> 4) & 0x03))
        out.append((b3 << 2) | ((b4 >> 6) & 0x03))
    return out


def debayer_gbrg_2x2(pixels_2d: list[list[int]]) -> list[list[tuple[int, int, int]]]:
    """Debayer a 10-bit GBRG Bayer frame into an 8-bit half-res RGB image."""
    height = len(pixels_2d)
    width = len(pixels_2d[0]) if height else 0
    rgb: list[list[tuple[int, int, int]]] = []

    for y in range(0, height - 1, 2):
        row_out: list[tuple[int, int, int]] = []
        for x in range(0, width - 1, 2):
            g1 = pixels_2d[y][x]
            b = pixels_2d[y][x + 1]
            r = pixels_2d[y + 1][x]
            g2 = pixels_2d[y + 1][x + 1]
            row_out.append((r >> 2, ((g1 + g2) // 2) >> 2, b >> 2))
        rgb.append(row_out)
    return rgb


def write_ppm(path: Path, rgb_2d: list[list[tuple[int, int, int]]]) -> None:
    """Write an 8-bit RGB 2D array to a plain P3 PPM image file."""
    h = len(rgb_2d)
    w = len(rgb_2d[0]) if h else 0
    lines = [f"P3\n{w} {h}\n255\n"]
    for row in rgb_2d:
        lines.append(" ".join(f"{r} {g} {b}" for r, g, b in row) + "\n")
    path.write_text("".join(lines), encoding="utf-8")

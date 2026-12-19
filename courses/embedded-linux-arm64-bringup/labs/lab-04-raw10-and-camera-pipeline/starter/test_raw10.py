"""Automated checkpoint verification for Lab 04 Part A."""

from __future__ import annotations
from pathlib import Path
import sys

from raw10_tool import compute_csi2_metrics, debayer_gbrg_2x2, unpack_raw10_row, write_ppm

FIXTURES = Path(__file__).resolve().parent.parent / "fixtures"
WIDTH, HEIGHT = 64, 16

EXPECTED_BARS = [
    ("White",   (255, 255, 255)),
    ("Yellow",  (255, 255,   0)),
    ("Cyan",    (  0, 255, 255)),
    ("Green",   (  0, 255,   0)),
    ("Magenta", (255,   0, 255)),
    ("Red",     (255,   0,   0)),
    ("Blue",    (  0,   0, 255)),
    ("Black",   (  0,   0,   0)),
]


def run_tests() -> int:
    failures = 0

    def check(name: str, fn) -> None:
        nonlocal failures
        try:
            detail = fn()
            print(f"[PASS] {name}" + (f" ({detail})" if detail else ""))
        except Exception as exc:  # noqa: BLE001
            failures += 1
            print(f"[FAIL] {name}: {exc}")

    def test_math() -> str:
        # 2-lane binned 1632x1224
        m2 = compute_csi2_metrics(1632, 1224, 3800, 1263, 30, 10, 2)
        assert m2["stride_bytes"] == 2040, m2
        assert m2["frame_bytes"] == 2_496_960, m2
        # 4-lane full 8 MP 3264x2448@30fps
        m4 = compute_csi2_metrics(3264, 2448, 3800, 2526, 30, 10, 4)
        assert m4["stride_bytes"] == 4080, m4
        assert m4["frame_bytes"] == 9_987_840, m4
        assert 359.0 <= m4["ddr_link_freq_mhz"] <= 361.0, m4
        return f"8 MP stride={m4['stride_bytes']} B, frame={m4['frame_bytes']:,} B, DDR={m4['ddr_link_freq_mhz']:.1f} MHz"

    check("Test 1: 8 MP 4-lane CSI2 bandwidth & stride math", test_math)

    def test_unpack() -> str:
        # 4 known 10-bit pixels: 1023 (0x3FF), 512 (0x200), 257 (0x101), 3 (0x003)
        # MSBs: 0xFF, 0x80, 0x40, 0x00; LSB byte4: (3<<6)|(1<<4)|(0<<2)|3 = 0xD3
        packed = bytes([0xFF, 0x80, 0x40, 0x00, 0xD3])
        unpacked = unpack_raw10_row(packed, 4)
        assert unpacked == [1023, 512, 257, 3], f"Got {unpacked}"
        return "4 exact 10-bit pixels decoded [1023, 512, 257, 3]"

    check("Test 2: MIPI RAW10 (5 bytes -> 4 pixels) row unpacker", test_unpack)

    def test_debayer() -> str:
        raw = (FIXTURES / "colorbars_64x16_sgbrg10p.raw").read_bytes()
        stride = (WIDTH * 5) // 4
        assert len(raw) == stride * HEIGHT
        rows = [unpack_raw10_row(raw[y * stride : (y + 1) * stride], WIDTH) for y in range(HEIGHT)]
        rgb = debayer_gbrg_2x2(rows)
        assert len(rgb) == HEIGHT // 2 and len(rgb[0]) == WIDTH // 2

        # 8 vertical bars across width=32 -> 4 RGB pixels wide each
        for bar_idx, (bar_name, exp_rgb) in enumerate(EXPECTED_BARS):
            sample = rgb[2][bar_idx * 4 + 1]
            assert sample == exp_rgb, f"Bar {bar_name}: expected {exp_rgb}, got {sample}"

        out_ppm = Path(__file__).resolve().parent / "colorbars_out.ppm"
        write_ppm(out_ppm, rgb)
        return f"all 8 SMPTE bars verified; wrote {out_ppm.name}"

    check("Test 3: GBRG debayering matches all 8 SMPTE color bars", test_debayer)

    if failures == 0:
        print("\nALL LAB 04 PART A CHECKPOINTS PASSED!")
        return 0
    print(f"\n{failures} check(s) failed. Fix starter/raw10_tool.py and re-run.")
    return 1


if __name__ == "__main__":
    sys.exit(run_tests())

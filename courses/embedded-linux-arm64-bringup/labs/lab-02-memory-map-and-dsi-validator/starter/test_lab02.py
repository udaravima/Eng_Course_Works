"""Automated checkpoint verification for Lab 02."""

from __future__ import annotations
import json
from pathlib import Path
import sys

from validator import check_boot_offsets, check_reserved_memory, compute_dsi_timings

FIXTURES = Path(__file__).resolve().parent.parent / "fixtures"


def run_tests() -> int:
    buggy = json.loads((FIXTURES / "board_buggy.json").read_text(encoding="utf-8"))
    fixed = json.loads((FIXTURES / "board_fixed.json").read_text(encoding="utf-8"))
    failures = 0

    def check(name: str, fn) -> None:
        nonlocal failures
        try:
            detail = fn()
            print(f"[PASS] {name}" + (f" ({detail})" if detail else ""))
        except Exception as exc:  # noqa: BLE001
            failures += 1
            print(f"[FAIL] {name}: {exc}")

    def test_boot() -> str:
        ok_b, reason = check_boot_offsets(buggy["boot"])
        assert ok_b is False, f"Buggy 16 MiB tags_offset MUST fail, got {reason}"
        ok_f, headroom = check_boot_offsets(fixed["boot"])
        assert ok_f is True and isinstance(headroom, int), f"Fixed boot offsets failed: {headroom}"
        assert headroom == 9_961_472, f"Unexpected headroom: {headroom}"
        return f"buggy caught, fixed headroom={headroom / (1024*1024):.1f} MiB"

    check("Test 1: Boot offset collision checker", test_boot)

    def test_mem() -> str:
        ok_b, reason = check_reserved_memory(buggy["reserved_memory"])
        assert ok_b is False, f"17 MiB adsp_mem MUST fail, got {reason}"
        ok_f, free_bytes = check_reserved_memory(fixed["reserved_memory"])
        assert ok_f is True and free_bytes == 4 * 1024 * 1024, f"Unexpected result: {(ok_f, free_bytes)}"
        # Also test explicit fixed-region overlap
        overlap_cfg = {
            "pool_start": 0x86800000,
            "pool_size": 0x8000000,
            "regions": [
                {"name": "r1", "base": 0x86800000, "size": 0x200000, "min_required_size": 0x100000, "in_pool": False},
                {"name": "r2", "base": 0x86900000, "size": 0x200000, "min_required_size": 0x100000, "in_pool": False},
            ],
        }
        ok_ov, _ = check_reserved_memory(overlap_cfg)
        assert ok_ov is False, "Overlapping fixed regions MUST be rejected"
        return f"adsp overflow & fixed overlap caught; fixed pool spare={free_bytes // (1024*1024)} MiB"

    check("Test 2: Reserved-memory & PIL pool validator", test_mem)

    def test_dsi() -> str:
        res_b = compute_dsi_timings(buggy["display"])
        assert res_b["matches"] is False, f"1-lane mismatch MUST fail: {res_b}"
        res_f = compute_dsi_timings(fixed["display"])
        assert res_f["htotal"] == 710 and res_f["vtotal"] == 976, res_f
        assert res_f["pixel_clock_hz"] == 41_577_600, res_f
        assert res_f["matches"] is True and res_f["error_pct"] < 0.3, res_f
        return f"41.58 MHz pixel clk -> {res_f['dsi_bit_clock_hz']/1e6:.2f} MHz/lane ({res_f['error_pct']:.2f}% err)"

    check("Test 3: MIPI-DSI pixel & bit-clock verifier", test_dsi)

    if failures == 0:
        print("\nALL LAB 02 CHECKPOINTS PASSED!")
        return 0
    print(f"\n{failures} check(s) failed. Fix starter/validator.py and re-run.")
    return 1


if __name__ == "__main__":
    sys.exit(run_tests())

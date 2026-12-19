"""Automated checkpoint verification for Lab 01."""

from __future__ import annotations
import json
from pathlib import Path
import sys

from inspector import can_boot_arm64, parse_elf_header, validate_gpt_merge

FIXTURES = Path(__file__).resolve().parent.parent / "fixtures"
SACRED = {
    "sbl1", "aboot", "tz", "hyp", "efs",
    "modemst1", "modemst2", "fsg", "fsc", "persist",
    "boot", "recovery", "dsp", "modem", "apnhlos",
}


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

    # Test 1: ELF Header Parsing
    def test_elf() -> str:
        aboot = parse_elf_header((FIXTURES / "aboot.bin").read_bytes())
        assert aboot == {"status": "elf", "bits": 32, "machine": "EM_ARM"}, aboot

        tz64 = parse_elf_header((FIXTURES / "tz_64bit.bin").read_bytes())
        assert tz64 == {"status": "elf", "bits": 64, "machine": "EM_AARCH64"}, tz64

        tz32 = parse_elf_header((FIXTURES / "tz_32bit.bin").read_bytes())
        assert tz32 == {"status": "elf", "bits": 32, "machine": "EM_ARM"}, tz32

        hyp = parse_elf_header((FIXTURES / "hyp_empty.bin").read_bytes())
        assert hyp == {"status": "empty", "bits": 0, "machine": "NONE"}, hyp
        return "aboot=ELF32, tz64=ELF64, tz32=ELF32, hyp=empty"

    check("Test 1: ELF header parser", test_elf)

    # Test 2: ARM64 Boot Capability
    def test_arm64() -> str:
        aboot_b = (FIXTURES / "aboot.bin").read_bytes()
        tz64_b = (FIXTURES / "tz_64bit.bin").read_bytes()
        tz32_b = (FIXTURES / "tz_32bit.bin").read_bytes()
        assert can_boot_arm64(aboot_b, tz64_b) is True, "32-bit aboot + 64-bit tz MUST allow ARM64"
        assert can_boot_arm64(aboot_b, tz32_b) is False, "32-bit tz MUST reject ARM64"
        return "64-bit TZ accepted, 32-bit TZ rejected"

    check("Test 2: ARM64 boot eligibility decision", test_arm64)

    # Test 3: Safe GPT Merge
    def test_gpt_safe() -> str:
        parts = json.loads((FIXTURES / "gpt_safe.json").read_text(encoding="utf-8"))
        ok, result = validate_gpt_merge(parts, [45, 46, 47, 48], SACRED)
        assert ok is True, f"Expected safe merge, got: {result}"
        assert result == 15_430_823_936, f"Unexpected byte count: {result}"
        gib = result / (1024 ** 3)
        return f"{result:,} bytes / {gib:.2f} GiB"

    check("Test 3: Safe GPT merge accepted", test_gpt_safe)

    # Test 4: Unsafe Interleaved GPT Merge
    def test_gpt_unsafe() -> str:
        parts = json.loads((FIXTURES / "gpt_unsafe_interleaved.json").read_text(encoding="utf-8"))
        ok, reason = validate_gpt_merge(parts, [45, 46, 47, 48], SACRED)
        assert ok is False, "Interleaved sacred modem partition MUST be rejected!"
        assert isinstance(reason, str) and len(reason) > 0, reason
        return f"rejected safely: {reason}"

    check("Test 4: Unsafe interleaved GPT merge rejected", test_gpt_unsafe)

    if failures == 0:
        print("\nALL LAB 01 CHECKPOINTS PASSED!")
        return 0
    print(f"\n{failures} check(s) failed. Fix starter/inspector.py and re-run.")
    return 1


if __name__ == "__main__":
    sys.exit(run_tests())

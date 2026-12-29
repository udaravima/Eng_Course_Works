#!/usr/bin/env python3
"""Automated 5-checkpoint verification suite for Lab 03."""

from __future__ import annotations

import sys

from arch_sim import (
    PREFIX,
    Mips1004KcMemorySystem,
    make_hello_stub,
    simulate_gated_rx,
)
from student_fix import FifoShadowEncoder, decode_cache_address, sync_icache_dcache


def test_1_break_it_first() -> None:
    # Naive 2x prefix passes (clean timeout -> NAK) on 6 wire bytes, hangs on 8+ wire bytes
    w6 = bytes([PREFIX, 0x78, PREFIX, 0x01, PREFIX, 0xFE])
    ok6, _, _ = simulate_gated_rx(w6, depth=8, expected_logical=134)
    assert ok6, "Expected 6 wire bytes to time out cleanly to NAK"

    w10 = w6 + bytes([PREFIX, 0x01, PREFIX, 0xFF])
    ok10, _, msg10 = simulate_gated_rx(w10, depth=8, expected_logical=134)
    assert not ok10 and "HUNG" in msg10, f"Expected hang at byte 8+, got ok={ok10} {msg10}"

    # Order-swap control: 0xff first passes, 0xfe second hangs
    w6_flip = bytes([PREFIX, 0x78, PREFIX, 0x01, PREFIX, 0xFF])
    ok_flip1, _, _ = simulate_gated_rx(w6_flip, depth=8, expected_logical=134)
    ok_flip2, _, _ = simulate_gated_rx(w6_flip + bytes([PREFIX, 0x01, PREFIX, 0xFE]), depth=8, expected_logical=134)
    assert ok_flip1 and not ok_flip2, "Order-swap control must pass on test1 and hang on test2"
    print("[PASS] 1. Break-it-first: naive 0x5a uploader wedges at wire byte 8 & order-swap disproves electrical theory")


def test_2_fifo_shadow_64k() -> None:
    enc = FifoShadowEncoder(depth=8)
    trigger = bytes([PREFIX, 0x78])
    enc.record_wire(trigger)

    # Simulate 64 XMODEM-1K packets (64 * 1029 = 65,856 logical bytes) including literal 0x5a bytes!
    logical_payload = bytes([(i * 37 + 0x5A) & 0xFF for i in range(65856)])
    wire_payload = enc.encode_logical(logical_payload)
    assert enc.skipped > 5000, f"Expected thousands of skipped stale-0x5a prefixes, got {enc.skipped}"

    ok, got, msg = simulate_gated_rx(trigger + wire_payload, depth=8, expected_logical=1 + len(logical_payload))
    assert ok, f"FifoShadowEncoder failed: {msg}"
    assert got == b"x" + logical_payload, "Decoded logical bytes do not match input!"
    print(f"[PASS] 2. FifoShadowEncoder transfers 65,856 B ({len(wire_payload)} wire B, skipped {enc.skipped} stale 0x5a) with zero desyncs")


def test_3_cache_address_decode() -> None:
    # 0x80080000 -> offset=0, set=0, tag=0x80080000 >> 13 = 0x40040
    assert decode_cache_address(0x80080000) == (0x40040, 0, 0)
    # Stride of 8 KiB (0x2000) hits the exact same set (0) with tag + 1!
    assert decode_cache_address(0x80082000) == (0x40041, 0, 0)
    # 0x8008005F -> line 2 (set 2), offset 31
    assert decode_cache_address(0x8008005F) == (0x40040, 2, 31)
    # Last byte of set 255
    assert decode_cache_address(0x80081FFF) == (0x40040, 255, 31)
    print("[PASS] 3. decode_cache_address slices 32 KiB 4-way 32B-line addresses accurately")


def test_4_cache_eviction_64k() -> None:
    # Unpadded 128 B stub stays dirty in L1 D-Cache -> hits 0x80000180 exception sled
    mem1 = Mips1004KcMemorySystem()
    mem1.xmodem_store_to_ram(0x80080000, make_hello_stub(128))
    out1, _ = mem1.jalr_execute(0x80080000)
    assert "Press 'x' or 'b' key" in out1, f"Expected Stage-1 restart via exception sled, got: {out1}"

    # 64 KiB padded upload evicts all 4 ways of 32 KiB L1 D-Cache into unified L2 -> runs HELLO!
    mem2 = Mips1004KcMemorySystem()
    mem2.xmodem_store_to_ram(0x80080000, make_hello_stub(65536))
    out2, _ = mem2.jalr_execute(0x80080000)
    assert "HELLO FROM UNSIGNED RAM" in out2, f"Expected HELLO after 64KiB eviction, got: {out2}"
    print("[PASS] 4. Unflushed 128 B stub hits 0x80000180 exception sled; 64 KiB padding evicts L1 D-Cache -> HELLO!")


def test_5_explicit_cache_sync() -> None:
    mem = Mips1004KcMemorySystem()
    # Warm L1 I-Cache with stale DRAM first so we also test I-Cache invalidation!
    out_before, _ = mem.jalr_execute(0x80080000)
    assert "Press 'x' or 'b' key" in out_before

    # Load unpadded 128 B stub (no 64 KiB padding!) and synchronize explicitly
    mem.xmodem_store_to_ram(0x80080000, make_hello_stub(128))
    lines = sync_icache_dcache(mem, 0x80080000, 128)
    assert lines == 4, f"Expected 4 cache lines (128 / 32), got {lines}"

    out_after, _ = mem.jalr_execute(0x80080000)
    assert "HELLO FROM UNSIGNED RAM" in out_after, f"Expected HELLO after sync_icache_dcache, got: {out_after}"
    print("[PASS] 5. sync_icache_dcache() makes even an unpadded 128 B stub execute cleanly (with warm I-Cache!) -> HELLO!")


def main() -> int:
    tests = [
        test_1_break_it_first,
        test_2_fifo_shadow_64k,
        test_3_cache_address_decode,
        test_4_cache_eviction_64k,
        test_5_explicit_cache_sync,
    ]
    failed = 0
    for fn in tests:
        try:
            fn()
        except Exception as exc:
            failed += 1
            print(f"[FAIL] {fn.__name__}: {exc}")
    if failed:
        print(f"\n{failed} checkpoint(s) failed. Edit student_fix.py and re-run!")
        return 1
    print("\nALL 5 CHECKPOINTS PASSED!")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

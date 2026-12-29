#!/usr/bin/env python3
"""Hardware behavioral simulator for Lab 03:

1. TC3162-style 8-byte circular UART RX FIFO where serial_tstc() reads RBR
   without checking LSR.DR (returning stale fifo[tail] when empty).
2. MIPS 1004Kc memory hierarchy:
   - Split 32 KiB 4-way write-back L1 D-Cache (32 B line)
   - Split 32 KiB 4-way read-only L1 I-Cache (32 B line)
   - Unified 256 KiB L2 backing store + DDR3 DRAM
   - Mini MIPS execution core with BEV=0 exception vector at 0x80000180
     sliding down 64 nops (0x00000000) to Block B _start at 0x80000280.
"""

from __future__ import annotations

import argparse
import struct
from dataclasses import dataclass

PREFIX = 0x5A
MAGIC_HELLO_INSN = 0x3C08BFBF  # lui $t0, 0xbfbf (first word of our hello stub)
NOP_INSN = 0x00000000
STALE_DRAM_WORD = 0xDEADBEEF  # uninitialized DRAM -> triggers ReservedInstruction


class CircularUartRxFifo:
    """Models a D-byte circular UART RX FIFO with unguarded RBR reads."""

    def __init__(self, depth: int = 8) -> None:
        self.depth = depth
        self.fifo = [0x00] * depth
        self.head = 0
        self.tail = 0
        self.count = 0

    def push_wire_byte(self, b: int) -> None:
        self.fifo[self.head] = b & 0xFF
        self.head = (self.head + 1) % self.depth
        self.count = min(self.count + 1, self.depth)

    def lsr_dr(self) -> bool:
        return self.count > 0

    def serial_tstc(self) -> bool:
        """Buggy Block B serial_tstc(): reads RBR without checking LSR.DR!"""
        val = self.fifo[self.tail]
        if self.count > 0:
            self.tail = (self.tail + 1) % self.depth
            self.count -= 1
        return val == PREFIX

    def serial_getc_try(self) -> int | None:
        """Models serial_getc() waiting for LSR.DR == 1 (None = hung forever)."""
        if not self.lsr_dr():
            return None
        val = self.fifo[self.tail]
        self.tail = (self.tail + 1) % self.depth
        self.count -= 1
        return val


def simulate_gated_rx(wire_stream: bytes, depth: int = 8, expected_logical: int = 1) -> tuple[bool, bytes, str]:
    """Feed wire_stream one byte at a time into the simulated bootloader RX loop.

    Assumes the host already sent 'Zx' (0x5a, 0x78) as the first two bytes of
    wire_stream, matching a cold boot where the FIFO is not reset between Zx and 'C'.
    """
    uart = CircularUartRxFifo(depth=depth)
    received = bytearray()
    waiting_for_data = False
    idx = 0

    def poll_before_next_byte() -> None:
        nonlocal waiting_for_data
        # CPU runs at 900 MHz: between wire bytes, serial_tstc() polls RBR
        # even when the FIFO is empty!
        if not waiting_for_data and not uart.lsr_dr():
            if uart.serial_tstc():
                waiting_for_data = True

    while idx < len(wire_stream):
        if len(received) < expected_logical:
            poll_before_next_byte()
        uart.push_wire_byte(wire_stream[idx])
        idx += 1

        if waiting_for_data:
            b = uart.serial_getc_try()
            assert b is not None
            received.append(b)
            waiting_for_data = False
        else:
            if uart.serial_tstc():
                waiting_for_data = True

    # If the receiver is still waiting for more bytes of the packet, it keeps
    # polling serial_tstc() on the empty FIFO — catching a stale-0x5a hang!
    if len(received) < expected_logical:
        poll_before_next_byte()
    if waiting_for_data:
        return (
            False,
            bytes(received),
            f"HUNG in serial_getc() after {idx} wire bytes (fifo tail={uart.tail}, "
            f"slot value=0x{uart.fifo[uart.tail]:02x}, received {len(received)}/{expected_logical} logical bytes)",
        )
    if len(received) < expected_logical:
        return (
            True,
            bytes(received),
            f"CLEAN TIMEOUT -> NAK (received {len(received)}/{expected_logical} logical bytes, fifo tail={uart.tail} != 0x5a)",
        )
    return True, bytes(received), "OK"


@dataclass
class CacheLine:
    valid: bool = False
    dirty: bool = False
    tag: int = 0
    lru_tick: int = 0
    data: bytearray | None = None


class SetAssociativeCache:
    """Clean, educational set-associative cache (exact LRU replacement)."""

    def __init__(self, size_bytes: int, ways: int, line_size: int = 32, write_back: bool = True) -> None:
        self.size_bytes = size_bytes
        self.ways = ways
        self.line_size = line_size
        self.write_back = write_back
        self.num_sets = size_bytes // (ways * line_size)
        self.offset_bits = line_size.bit_length() - 1
        self.index_bits = self.num_sets.bit_length() - 1
        self.sets: list[list[CacheLine]] = [
            [CacheLine(data=bytearray(line_size)) for _ in range(ways)]
            for _ in range(self.num_sets)
        ]
        self.tick = 0
        self.evictions = 0
        self.writebacks = 0

    def _slice(self, addr: int) -> tuple[int, int, int]:
        offset = addr & (self.line_size - 1)
        set_idx = (addr >> self.offset_bits) & (self.num_sets - 1)
        tag = addr >> (self.offset_bits + self.index_bits)
        return tag, set_idx, offset

    def _line_base(self, tag: int, set_idx: int) -> int:
        return ((tag << self.index_bits) | set_idx) << self.offset_bits

    def _find_line(self, tag: int, set_idx: int) -> CacheLine | None:
        for line in self.sets[set_idx]:
            if line.valid and line.tag == tag:
                return line
        return None

    def _allocate(self, tag: int, set_idx: int, lower_mem: dict[int, bytearray]) -> CacheLine:
        self.tick += 1
        bucket = self.sets[set_idx]
        victim = next((ln for ln in bucket if not ln.valid), None)
        if victim is None:
            victim = min(bucket, key=lambda ln: ln.lru_tick)
            self.evictions += 1
            if victim.dirty and self.write_back:
                old_base = self._line_base(victim.tag, set_idx)
                lower_mem[old_base] = bytearray(victim.data)
                self.writebacks += 1
        base = self._line_base(tag, set_idx)
        src = lower_mem.get(base)
        if src is None:
            # Uninitialized DRAM filled with STALE_DRAM_WORD pattern
            src = bytearray(struct.pack("<I", STALE_DRAM_WORD) * (self.line_size // 4))
        victim.valid = True
        victim.dirty = False
        victim.tag = tag
        victim.lru_tick = self.tick
        victim.data = bytearray(src)
        return victim

    def write_bytes(self, addr: int, payload: bytes, lower_mem: dict[int, bytearray]) -> None:
        pos = 0
        while pos < len(payload):
            cur = addr + pos
            tag, set_idx, offset = self._slice(cur)
            line = self._find_line(tag, set_idx)
            if line is None:
                line = self._allocate(tag, set_idx, lower_mem)
            self.tick += 1
            line.lru_tick = self.tick
            take = min(self.line_size - offset, len(payload) - pos)
            line.data[offset : offset + take] = payload[pos : pos + take]
            if self.write_back:
                line.dirty = True
            else:
                base = self._line_base(tag, set_idx)
                lower_mem[base] = bytearray(line.data)
            pos += take

    def read_word(self, addr: int, lower_mem: dict[int, bytearray]) -> int:
        tag, set_idx, offset = self._slice(addr)
        line = self._find_line(tag, set_idx)
        if line is None:
            line = self._allocate(tag, set_idx, lower_mem)
        self.tick += 1
        line.lru_tick = self.tick
        return struct.unpack_from("<I", line.data, offset)[0]

    def writeback_line(self, addr: int, lower_mem: dict[int, bytearray]) -> bool:
        tag, set_idx, _ = self._slice(addr)
        line = self._find_line(tag, set_idx)
        if line is not None and line.dirty:
            base = self._line_base(tag, set_idx)
            lower_mem[base] = bytearray(line.data)
            line.dirty = False
            self.writebacks += 1
            return True
        return False

    def invalidate_line(self, addr: int) -> bool:
        tag, set_idx, _ = self._slice(addr)
        line = self._find_line(tag, set_idx)
        if line is not None:
            line.valid = False
            line.dirty = False
            return True
        return False


class Mips1004KcMemorySystem:
    """Models split 32KiB L1 I/D caches, unified L2/DRAM, and BEV=0 exception sled."""

    def __init__(self) -> None:
        self.l1i = SetAssociativeCache(size_bytes=32768, ways=4, line_size=32, write_back=False)
        self.l1d = SetAssociativeCache(size_bytes=32768, ways=4, line_size=32, write_back=True)
        # Unified L2 + DRAM backing store keyed by 32-byte line base physical address
        self.unified_l2_ram: dict[int, bytearray] = {}
        # Pre-populate Block B's 0x80000000..0x8000027c nop sled and _start @ 0x80000280
        for line_addr in range(0x80000000, 0x80000280, 32):
            self.unified_l2_ram[line_addr] = bytearray(32)  # all 0x00000000 = nop
        start_line = bytearray(32)
        struct.pack_into("<I", start_line, 0, 0x3C1A8000)  # lui $k0, 0x8000 (Block B _start)
        self.unified_l2_ram[0x80000280] = start_line

    def xmodem_store_to_ram(self, dest_addr: int, payload: bytes) -> None:
        """XMODEM copies received bytes via cached KSEG0 writes (L1 D-Cache)."""
        self.l1d.write_bytes(dest_addr, payload, self.unified_l2_ram)

    def dcache_writeback_line(self, addr: int) -> bool:
        return self.l1d.writeback_line(addr, self.unified_l2_ram)

    def icache_invalidate_line(self, addr: int) -> bool:
        return self.l1i.invalidate_line(addr)

    def jalr_execute(self, target_pc: int) -> tuple[str, list[str]]:
        """Execute starting at target_pc through L1 I-Cache, handling BEV=0 exceptions."""
        trace: list[str] = []
        pc = target_pc
        for _ in range(128):
            word = self.l1i.read_word(pc, self.unified_l2_ram)
            if word == MAGIC_HELLO_INSN:
                trace.append(f"0x{pc:08x}: fetched 0x{word:08x} (lui $t0, 0xbfbf) -> VALID HELLO STUB")
                return "*** HELLO FROM UNSIGNED RAM @0x80080000 (EN7528) ***", trace
            if word == NOP_INSN:
                if pc in (0x80000180, 0x8000027C):
                    trace.append(f"0x{pc:08x}: fetched 0x00000000 (nop)")
                pc += 4
                continue
            if pc == 0x80000280 and word == 0x3C1A8000:
                trace.append("0x80000280: reached Block B _start (re-prints Stage-1 prompt!)")
                return "Press 'x' or 'b' key in 1 secs to enter or skip bootloader upgrade.", trace
            # Invalid / uninitialized DRAM word -> MIPS ReservedInstruction exception (BEV=0)
            trace.append(
                f"0x{pc:08x}: L1 I-Cache fetched stale DRAM 0x{word:08x} -> "
                f"ReservedInstruction exception -> jump to BEV=0 vector 0x80000180"
            )
            pc = 0x80000180
        return "HALT", trace


def make_hello_stub(pad_bytes: int = 128) -> bytes:
    """Create a synthetic stub starting with lui $t0, 0xbfbf followed by padding."""
    stub = struct.pack("<I", MAGIC_HELLO_INSN) + b"\x00" * 124
    if pad_bytes > len(stub):
        stub += b"\x00" * (pad_bytes - len(stub))
    return stub


def demo_bugs() -> None:
    print("=== DEMO 1: 8-Byte Circular RX FIFO Wrap (Naive 2x 0x5a Uploader) ===")
    for n_logical, label in [(2, "2 logical B (6 wire B w/ Zx)"), (4, "4 logical B (10 wire B w/ Zx)")]:
        logical = bytes([0x78, 0x01, 0x01, 0xFE, 0xBF][: 1 + n_logical])
        naive_wire = b"".join(bytes([PREFIX, b]) for b in logical)
        ok, got, msg = simulate_gated_rx(naive_wire, depth=8, expected_logical=134)
        print(f"  {label}: ok={ok} ({msg})")

    print("\n=== DEMO 2: Order-Swap A/B Control Test (Falsifies Electrical RC Theory) ===")
    for order_name, t1, t2 in [
        ("0xfe first, 0xff second", 0xFE, 0xFF),
        ("0xff first, 0xfe second", 0xFF, 0xFE),
    ]:
        # Test 1 alone (Zx + SOH + t1 = 6 wire bytes)
        w1 = bytes([PREFIX, 0x78, PREFIX, 0x01, PREFIX, t1])
        ok1, _, _ = simulate_gated_rx(w1, depth=8, expected_logical=134)
        # Test 1 + Test 2 in same boot (10 wire bytes)
        w12 = w1 + bytes([PREFIX, 0x01, PREFIX, t2])
        ok2, _, msg2 = simulate_gated_rx(w12, depth=8, expected_logical=134)
        print(f"  [{order_name}] test1(0x{t1:02x})={'PASS' if ok1 else 'HANG'} | test2(0x{t2:02x})={'PASS' if ok2 else 'HANG'} ({msg2})")

    print("\n=== DEMO 3: Harvard L1 Write-Back Cache Incoherency -> 0x80000180 Exception Sled ===")
    sys_mem = Mips1004KcMemorySystem()
    sys_mem.xmodem_store_to_ram(0x80080000, make_hello_stub(128))
    out, trace = sys_mem.jalr_execute(0x80080000)
    for line in trace:
        print("  " + line)
    print(f"  UART output: {out}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--demo-bugs", action="store_true", help="Demonstrate both real silicon bugs locally")
    args = ap.parse_args()
    if args.demo_bugs:
        demo_bugs()
    else:
        ap.print_help()

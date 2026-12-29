#!/usr/bin/env python3
"""Reference solution for Lab 03: FIFO shadow encoder & L1 I/D cache synchronization."""

from __future__ import annotations

PREFIX = 0x5A


class FifoShadowEncoder:
    """Tracks the D-byte circular UART RX FIFO to avoid stale-0x5a desyncs."""

    def __init__(self, depth: int = 8) -> None:
        self.depth = depth
        self.fifo = [0x00] * depth
        self.tail = 0
        self.skipped = 0

    def record_wire(self, wire: bytes) -> None:
        """Record wire bytes already transmitted (such as the initial 'Zx' trigger)."""
        for b in wire:
            self.fifo[self.tail] = b
            self.tail = (self.tail + 1) % self.depth

    def encode_logical(self, raw: bytes) -> bytes:
        out = bytearray()
        for b in raw:
            if self.fifo[self.tail] == PREFIX:
                # Stale 0x5a in fifo[tail] already satisfied serial_tstc();
                # send only the raw data byte so serial_getc() receives it directly.
                self.skipped += 1
                out.append(b)
                self.fifo[self.tail] = b
                self.tail = (self.tail + 1) % self.depth
            else:
                # fifo[tail] != 0x5a: send 0x5a first to trigger serial_tstc(),
                # then send the logical data byte for serial_getc().
                out.append(PREFIX)
                self.fifo[self.tail] = PREFIX
                self.tail = (self.tail + 1) % self.depth
                out.append(b)
                self.fifo[self.tail] = b
                self.tail = (self.tail + 1) % self.depth
        return bytes(out)


def decode_cache_address(addr: int, line_size: int = 32, num_sets: int = 256) -> tuple[int, int, int]:
    """Slice a 32-bit address into (tag, set_index, offset)."""
    offset_bits = line_size.bit_length() - 1
    index_bits = num_sets.bit_length() - 1
    offset = addr & ((1 << offset_bits) - 1)
    set_index = (addr >> offset_bits) & ((1 << index_bits) - 1)
    tag = addr >> (offset_bits + index_bits)
    return tag, set_index, offset


def sync_icache_dcache(mem_sys, start_addr: int, length: int) -> int:
    """Explicitly push dirty L1 D-Cache lines to L2 and invalidate L1 I-Cache lines."""
    if length <= 0:
        return 0
    line_size = mem_sys.l1d.line_size
    first_line = start_addr & ~(line_size - 1)
    end_addr = start_addr + length
    count = 0
    line_addr = first_line
    while line_addr < end_addr:
        # Order matters: write back D-Cache to unified L2 BEFORE invalidating I-Cache
        mem_sys.dcache_writeback_line(line_addr)
        mem_sys.icache_invalidate_line(line_addr)
        count += 1
        line_addr += line_size
    return count

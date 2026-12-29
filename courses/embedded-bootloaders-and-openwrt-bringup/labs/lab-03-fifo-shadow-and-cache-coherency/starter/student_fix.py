#!/usr/bin/env python3
"""Starter template for Lab 03: implement the 3 focused TODOs."""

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
        """Encode logical bytes into wire bytes using the 8-byte FIFO shadow model.

        TODO 1:
        For each byte b in raw:
          - If self.fifo[self.tail] == PREFIX (0x5a):
              The bootloader's serial_tstc() already false-triggered on the stale 0x5a!
              Increment self.skipped, append ONLY b (no 0x5a prefix), update
              self.fifo[self.tail] = b, and advance self.tail modulo self.depth.
          - Otherwise:
              Append PREFIX, record PREFIX into self.fifo[self.tail] and advance self.tail;
              then append b, record b into self.fifo[self.tail] and advance self.tail.
        Return bytes(out).
        """
        raise NotImplementedError("TODO 1: implement FifoShadowEncoder.encode_logical()")


def decode_cache_address(addr: int, line_size: int = 32, num_sets: int = 256) -> tuple[int, int, int]:
    """Slice a 32-bit address into (tag, set_index, offset).

    TODO 2:
    Compute:
      offset_bits = line_size.bit_length() - 1
      index_bits  = num_sets.bit_length() - 1
      offset      = lowest offset_bits of addr
      set_index   = next index_bits of addr
      tag         = remaining upper bits of addr
    Return (tag, set_index, offset).
    """
    raise NotImplementedError("TODO 2: implement decode_cache_address()")


def sync_icache_dcache(mem_sys, start_addr: int, length: int) -> int:
    """Explicitly synchronize L1 D-Cache and L1 I-Cache over [start_addr, start_addr + length).

    TODO 3:
    Walk every cache line (step = mem_sys.l1d.line_size, starting aligned down to
    line_size) that overlaps [start_addr, start_addr + length):
      1. Call mem_sys.dcache_writeback_line(line_addr)
      2. Call mem_sys.icache_invalidate_line(line_addr)
    Return the number of cache lines processed.
    """
    raise NotImplementedError("TODO 3: implement sync_icache_dcache()")

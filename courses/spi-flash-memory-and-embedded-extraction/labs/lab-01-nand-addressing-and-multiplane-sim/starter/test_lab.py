"""Verification tests for Lab 01 (run with: python3 test_lab.py)."""

import unittest

from nand_lab import (
    QUAD_FALLBACK_LIMIT,
    NandSequencer,
    classify_odd_blocks,
    nand_cache_column,
    nand_plane_bit,
    nand_row_addr,
)
from sim_nand import SimNand, sim_page


class TestLab01(unittest.TestCase):
    def test_row_addr_no_16bit_overflow(self):
        # Micron MT29F2G01: 2048 blocks, 64 pages/block (page_addr_bits=6)
        self.assertEqual(nand_row_addr(0, 0, 6), 0)
        self.assertEqual(nand_row_addr(1024, 0, 6), 65536)
        self.assertNotEqual(nand_row_addr(1024, 0, 6), nand_row_addr(0, 0, 6))
        self.assertEqual(nand_row_addr(1025, 7, 6), 0x010047)
        # Page mask prevents overflowing into next block
        self.assertEqual(nand_row_addr(1, 64, 6), nand_row_addr(1, 0, 6))

    def test_plane_bit_and_column(self):
        self.assertEqual(nand_plane_bit(2048), 12)
        self.assertEqual(nand_plane_bit(4096), 13)
        self.assertEqual(nand_plane_bit(64), 7)
        # Single-plane always returns column 0
        self.assertEqual(nand_cache_column(nand_row_addr(3, 5, 6), 6, 1, 12), 0)
        # 2-plane: even block -> plane 0, odd block -> plane 1 (bit 12 = 0x1000)
        self.assertEqual(nand_cache_column(nand_row_addr(2, 5, 6), 6, 2, 12), 0x0000)
        self.assertEqual(nand_cache_column(nand_row_addr(3, 5, 6), 6, 2, 12), 0x1000)

    def test_two_plane_reads_match_array(self):
        sim = SimNand(planes=2, page_size=64, pages_per_block=8, page_addr_bits=3, plane_bit=7)
        seq = NandSequencer(sim, planes=2, page_addr_bits=3, main_size=64)
        for block in range(4):
            for page in range(8):
                row = nand_row_addr(block, page, 3)
                status, data = seq.read_page_verified(row, 64, max_retries=0)
                self.assertEqual(status, "OK")
                self.assertEqual(data, sim_page(row, 64))
        self.assertEqual(seq.retries, 0)

    def test_quad_fallback_after_limit(self):
        sim = SimNand(planes=2, page_size=64, pages_per_block=8, page_addr_bits=3, plane_bit=7)
        sim.quad_noisy = True
        seq = NandSequencer(sim, planes=2, page_addr_bits=3, main_size=64)
        seq.set_quad(True)

        # First QUAD_FALLBACK_LIMIT pages fail quad and recover on single from the SAME cache
        for i in range(QUAD_FALLBACK_LIMIT):
            row = nand_row_addr(0, i, 3)
            status, data = seq.read_page_verified(row, 64, max_retries=2)
            self.assertEqual(status, "OK_SINGLE")
            self.assertEqual(data, sim_page(row, 64))
        self.assertFalse(seq.quad)
        self.assertEqual(sim.page_reads, QUAD_FALLBACK_LIMIT)

        # Next page skips quad completely
        quad_before = sim.quad_reads
        status, data = seq.read_page_verified(nand_row_addr(1, 0, 3), 64, max_retries=2)
        self.assertEqual(status, "OK")
        self.assertEqual(data, sim_page(nand_row_addr(1, 0, 3), 64))
        self.assertEqual(sim.quad_reads, quad_before)

    def test_single_noisy_row_keeps_quad(self):
        sim = SimNand(planes=2, page_size=64, pages_per_block=8, page_addr_bits=3, plane_bit=7)
        sim.noisy_row = nand_row_addr(0, 2, 3)
        seq = NandSequencer(sim, planes=2, page_addr_bits=3, main_size=64)
        seq.set_quad(True)

        status, _ = seq.read_page_verified(nand_row_addr(0, 2, 3), 64, max_retries=2)
        self.assertEqual(status, "OK_SINGLE")
        self.assertTrue(seq.quad)
        self.assertEqual(seq.quad_fallbacks, 1)

    def test_classify_odd_blocks_signature(self):
        ps, ppb = 16, 4
        # Build 6 blocks:
        #   block 0 -> data, block 1 -> buggy mirror of block 0's last page (affected)
        #   block 2 -> data, block 3 -> independent data (clean)
        #   block 4 -> erased 0xFF, block 5 -> erased 0xFF (inconclusive)
        b0 = b"".join(bytes([i]) * ps for i in range(ppb))
        b1_buggy = b0[-ps:] * ppb
        b2 = b"".join(bytes([0x20 + i]) * ps for i in range(ppb))
        b3_clean = b"".join(bytes([0x30 + i]) * ps for i in range(ppb))
        b4_erased = b"\xFF" * (ps * ppb)
        b5_erased = b"\xFF" * (ps * ppb)
        dump = b0 + b1_buggy + b2 + b3_clean + b4_erased + b5_erased

        affected, clean, inconclusive = classify_odd_blocks(dump, ps, ppb)
        self.assertEqual(affected, [1])
        self.assertEqual(clean, [3])
        self.assertEqual(inconclusive, [5])


if __name__ == "__main__":
    unittest.main(verbosity=2)

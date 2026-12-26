"""Verification tests for Lab 04 (run with: python3 test_lab.py)."""

import struct
import unittest

from power_lab import (
    ONFI_PAGE_SIZE,
    S_ACK,
    S_NAK,
    PingPongRing,
    SerprogFirewall,
    onfi_crc16,
    parse_onfi_copies,
)


def build_onfi_page() -> bytes:
    page = bytearray(ONFI_PAGE_SIZE)
    page[0:4] = b"ONFI"
    page[44:64] = b"MT29F2G01ABAGD".ljust(20, b" ")
    struct.pack_into("<I", page, 80, 2048)   # main_size
    struct.pack_into("<H", page, 84, 128)    # spare_size
    struct.pack_into("<I", page, 92, 64)     # pages_per_block
    struct.pack_into("<I", page, 96, 2048)   # blocks_per_lun
    page[100] = 1
    page[110] = 1  # 2 planes
    page[112] = 8  # 8-bit ECC
    struct.pack_into("<H", page, 254, onfi_crc16(bytes(page[:254])))
    return bytes(page)


class TestLab04(unittest.TestCase):
    def test_onfi_crc16_deterministic(self):
        c1 = onfi_crc16(b"ONFI" + b"\x00" * 250)
        c2 = onfi_crc16(b"ONFI" + b"\x00" * 250)
        self.assertEqual(c1, c2)
        self.assertNotEqual(c1, onfi_crc16(b"XNFI" + b"\x00" * 250))

    def test_onfi_recovers_from_corrupt_copy0(self):
        good = build_onfi_page()
        corrupt = bytearray(good)
        corrupt[80] ^= 0xFF
        parsed = parse_onfi_copies(bytes(corrupt) + good + good)
        self.assertIsNotNone(parsed)
        self.assertEqual(parsed["model"], "MT29F2G01ABAGD")
        self.assertEqual(parsed["main_size"], 2048)
        self.assertEqual(parsed["spare_size"], 128)
        self.assertEqual(parsed["planes"], 2)
        self.assertEqual(parsed["ecc_bits"], 8)

    def test_onfi_rejects_all_bad_copies(self):
        bad = bytearray(build_onfi_page())
        bad[254] ^= 0x01
        self.assertIsNone(parse_onfi_copies(bytes(bad) * 3))

    def test_serprog_allows_reads(self):
        calls = []
        fw = SerprogFirewall(lambda tx, rlen: (calls.append(tx), b"\xEF\x40\x18"[:rlen])[1])
        status, data = fw.handle_spiop(b"\x9F", 3)
        self.assertEqual(status, S_ACK)
        self.assertEqual(data, b"\xEF\x40\x18")
        self.assertEqual(calls, [b"\x9F"])

    def test_serprog_blocks_all_write_opcodes(self):
        calls = []
        fw = SerprogFirewall(lambda tx, rlen: (calls.append(tx), b"")[1], allow_writes=False)
        for op in (0x01, 0x02, 0x06, 0x1F, 0x20, 0x60, 0xC7, 0xD8):
            status, data = fw.handle_spiop(bytes([op]), 0)
            self.assertEqual(status, S_NAK, f"opcode 0x{op:02X} should be blocked")
            self.assertEqual(data, b"")
        self.assertEqual(calls, [])

    def test_ping_pong_ring_fifo_and_backpressure(self):
        ring = PingPongRing()
        self.assertIsNone(ring.try_pop())
        self.assertTrue(ring.try_push(b"AAA"))
        self.assertTrue(ring.try_push(b"BBB"))
        self.assertFalse(ring.try_push(b"CCC"))  # both slots full
        self.assertEqual(ring.try_pop(), b"AAA")
        self.assertTrue(ring.try_push(b"CCC"))   # slot 0 reused!
        self.assertEqual(ring.try_pop(), b"BBB")
        self.assertEqual(ring.try_pop(), b"CCC")
        self.assertIsNone(ring.try_pop())
        ring.close()
        self.assertFalse(ring.try_push(b"DDD"))


if __name__ == "__main__":
    unittest.main(verbosity=2)

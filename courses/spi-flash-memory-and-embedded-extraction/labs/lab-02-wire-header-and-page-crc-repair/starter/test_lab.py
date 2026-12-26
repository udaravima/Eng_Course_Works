"""Verification tests for Lab 02 (run with: python3 test_lab.py)."""

import unittest

from wire_lab import (
    choose_page_sources,
    crc32_u32,
    frame_stream,
    majority_bytes,
    pack_header,
    parse_header,
    repair_dumps,
    verify_framed_stream,
)

MICRON_GEOM = {
    "page_size": 2176,
    "spare_size": 128,
    "pages_per_block": 64,
    "total_blocks": 2048,
    "total_pages": 2048 * 64,
    "total_bytes": 2048 * 64 * 2176,
    "mfr_id": 0x2C,
    "dev_id": 0x24,
    "page_addr_bits": 6,
    "flags": 0,
    "proto_version": 2,
}

# Exact 32-byte image produced by the C dump_header_pack() on MT29F2G01.
GOLDEN_MICRON_HEX = "4e414e444d5002008008800040000008000002002c2406000000001103ace564"


class TestLab02(unittest.TestCase):
    def test_golden_bytes_micron(self):
        self.assertEqual(pack_header(MICRON_GEOM).hex(), GOLDEN_MICRON_HEX)

    def test_roundtrip_micron(self):
        packed = pack_header(MICRON_GEOM)
        self.assertEqual(parse_header(packed), MICRON_GEOM)

    def test_rejects_bad_magic_and_crc(self):
        good = bytearray(pack_header(MICRON_GEOM))
        bad_magic = bytes(b"XXXXXX" + good[6:])
        with self.assertRaises(ValueError):
            parse_header(bad_magic)

        bad_crc = bytearray(good)
        bad_crc[8] ^= 0xFF
        with self.assertRaises(ValueError):
            parse_header(bytes(bad_crc))

        with self.assertRaises(ValueError):
            parse_header(bytes(good[:16]))

    def test_verify_framed_stream_preserves_bad_page(self):
        ps, n_pages = 32, 4
        original = b"".join(bytes([(p * 17 + i) & 0xFF for i in range(ps)]) for p in range(n_pages))
        framed = bytearray(frame_stream(original, ps))
        # Flip one bit in page 2's payload (frame stride = ps + 4 = 36)
        framed[2 * (ps + 4) + 5] ^= 0x01

        decoded, bad_pages = verify_framed_stream(bytes(framed), ps, n_pages)
        self.assertEqual(bad_pages, [2])
        self.assertEqual(len(decoded), len(original))
        # Pages 0, 1, 3 are untouched at their exact original offsets
        self.assertEqual(decoded[: 2 * ps], original[: 2 * ps])
        self.assertEqual(decoded[3 * ps :], original[3 * ps :])
        # Corrupted byte is still preserved in page 2 (not skipped)
        self.assertEqual(decoded[2 * ps + 5], original[2 * ps + 5] ^ 0x01)
        # Re-computing CRC on page 2 fails
        self.assertNotEqual(
            crc32_u32(decoded[2 * ps : 3 * ps]), crc32_u32(original[2 * ps : 3 * ps])
        )

    def test_choose_sources_and_majority(self):
        sources = choose_page_sources(4, [{1, 3}, {0, 1, 3}, {3}])
        self.assertEqual(sources, [0, 2, 0, None])
        self.assertEqual(majority_bytes([b"abc", b"axc", b"abc"]), b"abc")
        # Tie resolves to first variant
        self.assertEqual(majority_bytes([b"AZ", b"BZ"]), b"AZ")

    def test_repair_dumps_recovers_original(self):
        ps, n_pages = 16, 4
        truth = b"".join(bytes([(p * 33 + i) & 0xFF for i in range(ps)]) for p in range(n_pages))
        d0 = bytearray(truth)
        d1 = bytearray(truth)
        d2 = bytearray(truth)
        # Page 1: corrupted identically in d0 & d1 (majority would lose!), clean in d2!
        d0[1 * ps : 2 * ps] = b"\x00" * ps
        d1[1 * ps : 2 * ps] = b"\x00" * ps
        # Page 3: ALL three dumps flagged bad, but each corrupted at a different byte
        d0[3 * ps + 0] ^= 0xFF
        d1[3 * ps + 5] ^= 0xFF
        d2[3 * ps + 9] ^= 0xFF
        badsets = [{1, 3}, {1, 3}, {3}]

        repaired, taken_good, maj_used = repair_dumps(
            [bytes(d0), bytes(d1), bytes(d2)], badsets, ps, n_pages
        )
        self.assertEqual(taken_good, 3)  # pages 0, 1, 2
        self.assertEqual(maj_used, 1)  # page 3 only
        self.assertEqual(repaired, truth)


if __name__ == "__main__":
    unittest.main(verbosity=2)

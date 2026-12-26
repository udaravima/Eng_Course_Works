"""Verification tests for Lab 03 (run with: python3 test_lab.py)."""

import unittest

from stripper_lab import (
    DS35_BBM,
    DS35_ECC_MAP,
    MICRON_BBM,
    MICRON_ECC_MAP,
    decode_ecc_status,
    is_block_bad,
    marker_pages,
    strip_oob,
)


def make_page(fill_main: int, spare: bytes, main_size: int = 16, spare_size: int = 8) -> bytes:
    assert len(spare) == spare_size
    return bytes([fill_main]) * main_size + spare


class TestLab03(unittest.TestCase):
    def test_marker_pages(self):
        self.assertEqual(marker_pages({"pages": ("first",)}, 64), [0])
        self.assertEqual(marker_pages({"pages": ("first", "last")}, 64), [0, 63])
        self.assertEqual(marker_pages({"pages": ("last", "first", "second")}, 4), [0, 1, 3])
        self.assertEqual(marker_pages({"pages": ("second", "last")}, 1), [0])

    def test_micron_single_byte_bbm(self):
        main_size, spare_size, ppb = 16, 8, 4
        good_spare = b"\xFF" * spare_size
        bad_spare = b"\x00" + b"\xFF" * (spare_size - 1)
        b0 = b"".join(make_page(0x10 + p, good_spare, main_size, spare_size) for p in range(ppb))
        b1 = make_page(0x20, bad_spare, main_size, spare_size) + b"".join(
            make_page(0x20 + p, good_spare, main_size, spare_size) for p in range(1, ppb)
        )
        b2 = b"".join(make_page(0x30 + p, good_spare, main_size, spare_size) for p in range(ppb))

        clean, bad = strip_oob(b0 + b1 + b2, main_size + spare_size, spare_size, ppb, MICRON_BBM)
        self.assertEqual(bad, [1])
        self.assertEqual(len(clean), 3 * ppb * main_size)
        # Block 1 is replaced with 0xFF padding; block 2 stays aligned
        self.assertEqual(clean[ppb * main_size : 2 * ppb * main_size], b"\xFF" * (ppb * main_size))
        self.assertEqual(clean[2 * ppb * main_size : 2 * ppb * main_size + main_size], b"\x30" * main_size)

    def test_dosilicon_two_byte_bbm(self):
        main_size, spare_size, ppb = 16, 8, 4
        good_spare = b"\xFF" * spare_size
        # Byte 0 is 0xFF, byte 1 is 0x00 -> ONLY a 2-byte marker catches this!
        ds35_bad_spare = b"\xFF\x00" + b"\xFF" * (spare_size - 2)
        b0 = b"".join(make_page(0xAA, good_spare, main_size, spare_size) for _ in range(ppb))
        b1 = make_page(0xBB, ds35_bad_spare, main_size, spare_size) + b"".join(
            make_page(0xBB, good_spare, main_size, spare_size) for _ in range(1, ppb)
        )
        raw = b0 + b1
        _, bad_ds35 = strip_oob(raw, main_size + spare_size, spare_size, ppb, DS35_BBM)
        _, bad_micron = strip_oob(raw, main_size + spare_size, spare_size, ppb, MICRON_BBM)
        self.assertEqual(bad_ds35, [1])
        self.assertEqual(bad_micron, [])  # 1-byte marker misses byte 1!

    def test_last_page_bbm_condemns_whole_block(self):
        main_size, spare_size, ppb = 16, 8, 4
        good_spare = b"\xFF" * spare_size
        bad_spare = b"\x00" + b"\xFF" * (spare_size - 1)
        last_bbm = {"offset": 0, "length": 1, "good": 0xFF, "pages": ("last",)}
        b0 = b"".join(
            make_page(0x40 + p, bad_spare if p == ppb - 1 else good_spare, main_size, spare_size)
            for p in range(ppb)
        )
        clean, bad = strip_oob(b0, main_size + spare_size, spare_size, ppb, last_bbm)
        self.assertEqual(bad, [0])
        self.assertEqual(clean, b"\xFF" * (ppb * main_size))

        # Out-of-bounds marker must raise ValueError
        bad_cfg = {"offset": 7, "length": 2, "good": 0xFF, "pages": ("first",)}
        with self.assertRaises(ValueError):
            is_block_bad([b0[: main_size + spare_size]], bad_cfg, main_size, spare_size, ppb)

    def test_ecc_status_decoding_vendor_difference(self):
        # Status register C0h = 0x50 means DIFFERENT things on Micron vs Dosilicon!
        self.assertEqual(decode_ecc_status(0x50, 4, 0x07, MICRON_ECC_MAP), "corrected_refresh")
        self.assertEqual(decode_ecc_status(0x50, 4, 0x03, DS35_ECC_MAP), "corrected")
        self.assertEqual(decode_ecc_status(0x20, 4, 0x07, MICRON_ECC_MAP), "uncorrectable")
        self.assertEqual(decode_ecc_status(0x20, 4, 0x03, DS35_ECC_MAP), "uncorrectable")


if __name__ == "__main__":
    unittest.main(verbosity=2)

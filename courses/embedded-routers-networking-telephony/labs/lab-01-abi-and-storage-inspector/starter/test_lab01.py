"""Automated checkpoint tests for Lab 01."""
import json
import pathlib
import unittest

import inspector

FIXTURES = pathlib.Path(__file__).resolve().parent.parent / "fixtures"


class TestLab01(unittest.TestCase):
    def test_encode_iowr_alsa_status_32bit(self):
        # ALSA 'A' (0x41), nr 0x20 (SNDRV_PCM_IOCTL_STATUS), 32-bit struct size = 108
        cmd = inspector.encode_iowr(ord("A"), 0x20, 108)
        self.assertEqual(cmd, 0xC06C4120)

    def test_abi_mismatch_time64_detected(self):
        ok, msg = inspector.check_kernel44_abi(ord("A"), 0x20, userspace_size=152, kernel_size=108)
        self.assertFalse(ok)
        self.assertIn("ENOTTY", msg)

    def test_abi_match_time32_passes(self):
        ok, msg = inspector.check_kernel44_abi(ord("A"), 0x20, userspace_size=108, kernel_size=108)
        self.assertTrue(ok)
        self.assertEqual(msg, "OK")

    def test_mtd_safe_layout(self):
        data = json.loads((FIXTURES / "mtd_safe.json").read_text())
        errors = inspector.validate_mtd_layout(data["partitions"], data["erase_size"])
        self.assertEqual(errors, [])

    def test_mtd_overlap_and_unaligned(self):
        data = json.loads((FIXTURES / "mtd_overlap.json").read_text())
        errors = inspector.validate_mtd_layout(data["partitions"], data["erase_size"])
        self.assertTrue(any("overlap" in e.lower() for e in errors), errors)
        self.assertTrue(any("align" in e.lower() for e in errors), errors)

    def test_find_alsa_card_handles_boot_swap(self):
        boot_a = {0: "sprdphone\n", 1: "saudiovoip\n", 2: "saudiolte\n"}
        boot_b = {0: "sprdphone\n", 2: "saudiovoip\n", 3: "saudiolte\n"}
        self.assertEqual(inspector.find_alsa_card_by_id(boot_a, "saudiolte"), 2)
        self.assertEqual(inspector.find_alsa_card_by_id(boot_b, "saudiolte"), 3)
        self.assertEqual(inspector.find_alsa_card_by_id(boot_b, "missing"), -1)


if __name__ == "__main__":
    unittest.main()

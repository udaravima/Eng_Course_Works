"""Automated checkpoint tests for Lab 05.

All steps:   python3 test_lab05.py
One step:    python3 test_lab05.py TestStep1Walk
"""
import pathlib
import sys
import unittest

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))    # for make_log.py

import chiplog
import make_log
from chiplog import KeyLine, Record

DATA, ANSWERS = make_log.make_log()
P, S = chiplog.KIND_PROGRAM, chiplog.KIND_SIGNAL


def packet(key, first=False):
    return KeyLine("packet", key, first)


def keys(presses):
    return "".join(p.key for p in presses)


class TestStep1Walk(unittest.TestCase):
    def test_reads_two_simple_records(self):
        data = make_log.text_record(41, ["hello"]) + make_log.text_record(42, ["a", "bc"])
        got = chiplog.walk_records(data)
        self.assertEqual([(r.kind, r.counter, r.texts) for r in got],
                         [(P, 41, ["hello"]), (P, 42, ["a", "bc"])])
        self.assertEqual(got[1].offset, len(make_log.text_record(41, ["hello"])))

    def test_binary_records_have_no_text(self):
        data = make_log.binary_record(5, b"\x01\x02\x03\x04") + make_log.record(S, 6, b"\0" * 2004)
        got = chiplog.walk_records(data)
        self.assertEqual([(r.kind, r.counter, r.texts) for r in got], [(P, 5, []), (S, 6, [])])

    def test_does_not_trust_a_mark_inside_a_record(self):
        inside = make_log.text_record(4242, ["I am only a copy"])
        data = make_log.binary_record(1, inside) + make_log.text_record(2, ["real"])
        self.assertEqual([r.counter for r in chiplog.walk_records(data)], [1, 2])

    def test_finds_its_place_again_after_a_cut_start(self):
        data = make_log.text_record(1, ["cut"])[7:] + make_log.text_record(2, ["whole"])
        self.assertEqual([r.counter for r in chiplog.walk_records(data)], [2])

    def test_leaves_out_a_cut_last_record(self):
        data = make_log.text_record(1, ["whole"]) + make_log.text_record(2, ["cut off here"])[:-3]
        self.assertEqual([r.counter for r in chiplog.walk_records(data)], [1])

    def test_whole_log(self):
        self.assertEqual(len(chiplog.walk_records(DATA)), ANSWERS["whole_records"])


class TestStep2Lost(unittest.TestCase):
    def test_nothing_lost(self):
        self.assertEqual(chiplog.count_lost([Record(0, P, 10), Record(9, P, 11), Record(18, P, 12)]), 0)

    def test_counts_the_missing_numbers(self):
        # 11 is missing, then 13, 14 and 15
        self.assertEqual(chiplog.count_lost([Record(0, P, 10), Record(9, P, 12), Record(18, P, 16)]), 4)

    def test_signal_records_have_their_own_counter(self):
        mixed = [Record(0, P, 10), Record(9, S, 700), Record(18, P, 11), Record(27, S, 705)]
        self.assertEqual(chiplog.count_lost(mixed), 0)


class TestStep3SkipOld(unittest.TestCase):
    def test_skips_by_amount(self):
        records = [Record(0, P, 1), Record(900, P, 2), Record(1000, P, 3), Record(1100, P, 4)]
        self.assertEqual([r.counter for r in chiplog.skip_old(records, 1000)], [3, 4])

    def test_lost_records_of_the_call_only(self):
        fresh = chiplog.skip_old(chiplog.walk_records(DATA))
        self.assertEqual(chiplog.count_lost(fresh), ANSWERS["lost"])


class TestStep4ParseKeyLine(unittest.TestCase):
    def test_first_packet(self):
        line = "[IMS]ve: [DTMF] Decode digit=1, coderType=8 status:0 playDtmf:1"
        self.assertEqual(chiplog.parse_key_line(line), KeyLine("packet", "1", True))

    def test_star_and_hash(self):
        line = "[IMS]ve: [DTMF] Decode digit={}, coderType=8 status:256 playDtmf:1"
        self.assertEqual(chiplog.parse_key_line(line.format(10)), KeyLine("packet", "*", False))
        self.assertEqual(chiplog.parse_key_line(line.format(11)), KeyLine("packet", "#", False))

    def test_both_stop_lines(self):
        for line in ("[IMS]ve: [DTMF]: Stop DTMF playing, status=256", "[IMS]ve: [DTMF]Stop Play: isStarted=1"):
            self.assertEqual(chiplog.parse_key_line(line), KeyLine("stop"))

    def test_other_lines_are_none(self):
        for line in ("demo: ordinary line 7", "", "[IMS]ve: [DTMF]Start Play: dtmf_key:1,duration:1000,isStarted:0"):
            self.assertIsNone(chiplog.parse_key_line(line))


class TestStep5Group(unittest.TestCase):
    def test_nine_lines_are_one_press(self):
        lines = [(0, packet("1", True))] + [(20 * n, packet("1")) for n in range(1, 9)]
        got = chiplog.group_presses(lines, 200)
        self.assertEqual([(p.key, p.lines, p.saw_first) for p in got], [("1", 9, True)])

    def test_same_key_twice_told_by_a_first_line(self):
        lines = [(0, packet("0", True)), (20, packet("0")), (60, packet("0", True)), (80, packet("0"))]
        self.assertEqual(keys(chiplog.group_presses(lines, 200)), "00")

    def test_same_key_twice_told_by_a_stop_line(self):
        lines = [(0, packet("0")), (20, KeyLine("stop")), (20, KeyLine("stop")), (60, packet("0"))]
        self.assertEqual(keys(chiplog.group_presses(lines, 200)), "00")

    def test_same_key_twice_told_by_a_long_silence(self):
        lines = [(0, packet("0")), (20, packet("0")), (500, packet("0")), (520, packet("0"))]
        self.assertEqual(keys(chiplog.group_presses(lines, 200)), "00")

    def test_one_single_line_is_still_a_press(self):
        lines = [(0, packet("3")), (600, packet("4")), (1200, packet("5"))]
        got = chiplog.group_presses(lines, 200)
        self.assertEqual([(p.key, p.lines) for p in got], [("3", 1), ("4", 1), ("5", 1)])


class TestStep6WholeLog(unittest.TestCase):
    def test_synthetic_call(self):
        got = chiplog.presses_in_log(DATA)
        self.assertEqual(keys(got), ANSWERS["keys"], "a 7 or 9 at the start is a key of an EARLIER call")
        self.assertEqual([p.lines for p in got], ANSWERS["lines_per_key"])

    def test_real_call(self):
        got = chiplog.presses_in_real_lines()
        self.assertEqual(keys(got), "100" + "123456789*0#")
        self.assertEqual([p.lines for p in got], [9, 9, 9, 4, 4, 5, 1, 3, 7, 3, 7, 3, 5, 5, 8])


if __name__ == "__main__":
    unittest.main()

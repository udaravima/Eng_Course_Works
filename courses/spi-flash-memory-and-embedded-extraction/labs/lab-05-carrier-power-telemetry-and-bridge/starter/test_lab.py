"""Unit tests for Lab 05: Carrier power, telemetry, OLED fail-fast & UART bridge."""
import unittest
from carrier_lab import (
    OledDisplay,
    check_dropout_margin,
    classify_rail,
    power_cycle_step,
    uart_bridge_tick,
    vbat_percent,
    vtgt_from_adc_mv,
)


class TestCarrierLab(unittest.TestCase):
    def test_vtgt_divider_and_classify(self) -> None:
        self.assertEqual(vtgt_from_adc_mv(0), 0)
        self.assertEqual(vtgt_from_adc_mv(900), 1800)
        self.assertEqual(vtgt_from_adc_mv(1650), 3300)
        self.assertEqual(classify_rail(0), "OFF")
        self.assertEqual(classify_rail(399), "OFF")
        self.assertEqual(classify_rail(400), "FAULT")
        self.assertEqual(classify_rail(1800), "1.8V")
        self.assertEqual(classify_rail(3300), "3.3V")
        self.assertEqual(classify_rail(3651), "FAULT")

    def test_vbat_percent_boundaries(self) -> None:
        self.assertEqual(vbat_percent(0), 0)
        self.assertEqual(vbat_percent(3300), 0)
        self.assertEqual(vbat_percent(3500), 25)
        self.assertEqual(vbat_percent(3700), 50)
        self.assertEqual(vbat_percent(3701), 50)
        self.assertEqual(vbat_percent(3940), 75)
        self.assertEqual(vbat_percent(4179), 99)
        self.assertEqual(vbat_percent(4180), 100)
        self.assertEqual(vbat_percent(4250), 100)

    def test_dropout_margin_schottky_vs_ideal(self) -> None:
        # 3.7 V LiPo through B5819W (0.4 V) + AP2112K (0.1 V) cannot hold 3.3 V
        ok, margin = check_dropout_margin(3700, diode_vf_mv=400, ldo_drop_mv=100, target_mv=3300)
        self.assertFalse(ok)
        self.assertEqual(margin, -100)
        # Same cell stays regulated on 1.8 V target
        ok18, margin18 = check_dropout_margin(3700, diode_vf_mv=400, ldo_drop_mv=100, target_mv=1800)
        self.assertTrue(ok18)
        self.assertEqual(margin18, 1400)
        # Ideal diode (20 mV drop) recovers 3.3 V regulation at 3.7 V
        ok_id, margin_id = check_dropout_margin(3700, diode_vf_mv=20, ldo_drop_mv=100, target_mv=3300)
        self.assertTrue(ok_id)
        self.assertEqual(margin_id, 280)

    def test_power_cycle_fails_closed_on_fault(self) -> None:
        self.assertEqual(power_cycle_step(3300), (True, "POWER CYCLED", "ok"))
        self.assertEqual(power_cycle_step(1800), (True, "POWER CYCLED", "ok"))
        self.assertEqual(power_cycle_step(2500), (False, "FAULT - PWR OFF", "fault"))
        self.assertEqual(power_cycle_step(0), (False, "FAULT - PWR OFF", "fault"))

    def test_oled_ok_and_fail_fast_on_disconnect(self) -> None:
        oled = OledDisplay(present=True)
        seen = []
        ok = oled.show(("A", "B", "C", "D"), lambda i, t: (seen.append((i, t)) or True))
        self.assertTrue(ok)
        self.assertEqual(oled.tx_attempts, 4)
        self.assertEqual(oled.last_lines, ("A", "B", "C", "D"))

        # Simulate unplugged OLED failing on line 1
        oled2 = OledDisplay(present=True)

        def failing_write(idx: int, text: str) -> bool:
            return idx == 0

        self.assertFalse(oled2.show(("A", "B", "C", "D"), failing_write))
        self.assertFalse(oled2.present)
        self.assertEqual(oled2.tx_attempts, 2)
        # Subsequent call sends zero transactions
        self.assertFalse(oled2.show(("X", "Y"), failing_write))
        self.assertEqual(oled2.tx_attempts, 2)

    def test_uart_bridge_escape_not_starved(self) -> None:
        flood = b"A" * 10000
        to_tgt, to_host, exited, rem = uart_bridge_tick(b"ls\x1dignored", flood, max_target_burst=64)
        self.assertEqual(to_tgt, b"ls")
        self.assertTrue(exited)
        self.assertEqual(len(to_host), 0)
        self.assertEqual(len(rem), 10000)

    def test_uart_bridge_caps_target_burst(self) -> None:
        flood = b"B" * 200
        to_tgt, to_host, exited, rem = uart_bridge_tick(b"hi", flood, max_target_burst=64)
        self.assertEqual(to_tgt, b"hi")
        self.assertFalse(exited)
        self.assertEqual(len(to_host), 64)
        self.assertEqual(len(rem), 136)


if __name__ == "__main__":
    unittest.main()

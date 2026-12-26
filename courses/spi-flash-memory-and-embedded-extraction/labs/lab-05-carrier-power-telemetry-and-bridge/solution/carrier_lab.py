"""Lab 05 solution: Carrier power, telemetry, OLED fail-fast & UART bridge."""
from __future__ import annotations


def vtgt_from_adc_mv(adc_mv: int) -> int:
    """Double the 10k/10k voltage-divider reading to recover V_TGT in mV."""
    return adc_mv * 2


def classify_rail(vtgt_mv: int) -> str:
    """Classify V_TGT: <400 OFF, 1500..2100 1.8V, 2900..3650 3.3V, else FAULT."""
    if vtgt_mv < 400:
        return "OFF"
    if 1500 <= vtgt_mv <= 2100:
        return "1.8V"
    if 2900 <= vtgt_mv <= 3650:
        return "3.3V"
    return "FAULT"


def vbat_percent(vbat_mv: int) -> int:
    """Piecewise-linear 1S LiPo percentage (<=3300->0, 3700->50, >=4180->100)."""
    if vbat_mv <= 3300:
        return 0
    if vbat_mv >= 4180:
        return 100
    if vbat_mv <= 3700:
        return ((vbat_mv - 3300) * 50) // 400
    return 50 + ((vbat_mv - 3700) * 50) // 480


def check_dropout_margin(
    vbat_mv: int,
    diode_vf_mv: int = 400,
    ldo_drop_mv: int = 100,
    target_mv: int = 3300,
) -> tuple[bool, int]:
    """Return (regulated_ok, headroom_mv) after Schottky + LDO drops."""
    headroom_mv = vbat_mv - diode_vf_mv - ldo_drop_mv - target_mv
    return (headroom_mv >= 0, headroom_mv)


def power_cycle_step(post_vtgt_mv: int) -> tuple[bool, str, str]:
    """Decide (power_on, status_text, beep_kind) after a 700 ms power cycle."""
    rail = classify_rail(post_vtgt_mv)
    if rail in ("FAULT", "OFF"):
        return (False, "FAULT - PWR OFF", "fault")
    return (True, "POWER CYCLED", "ok")


class OledDisplay:
    """Minimal SSD1306-style display state machine that fails fast on NACK."""

    def __init__(self, present: bool = True) -> None:
        self.present = present
        self.tx_attempts = 0
        self.last_lines: tuple[str, ...] = ()

    def show(self, lines: tuple[str, ...], write_fn) -> bool:
        if not self.present:
            return False
        for idx, text in enumerate(lines):
            self.tx_attempts += 1
            if not write_fn(idx, text):
                self.present = False
                return False
        self.last_lines = tuple(lines)
        return True


def uart_bridge_tick(
    host_rx: bytes,
    target_rx: bytes,
    max_target_burst: int = 64,
) -> tuple[bytes, bytes, bool, bytes]:
    """Process one non-blocking UART bridge iteration."""
    esc = host_rx.find(0x1D)
    if esc != -1:
        return (host_rx[:esc], b"", True, target_rx)
    chunk = target_rx[:max_target_burst]
    rem = target_rx[max_target_burst:]
    return (host_rx, chunk, False, rem)

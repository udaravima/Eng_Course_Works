"""Lab 05 starter: Carrier power, telemetry, OLED fail-fast & UART bridge."""
from __future__ import annotations


def vtgt_from_adc_mv(adc_mv: int) -> int:
    """Double the 10k/10k voltage-divider reading to recover V_TGT in mV."""
    # TODO: return adc_mv * 2
    raise NotImplementedError("TODO: vtgt_from_adc_mv")


def classify_rail(vtgt_mv: int) -> str:
    """Classify V_TGT: <400 OFF, 1500..2100 1.8V, 2900..3650 3.3V, else FAULT."""
    # TODO: implement exact thresholds
    raise NotImplementedError("TODO: classify_rail")


def vbat_percent(vbat_mv: int) -> int:
    """Piecewise-linear 1S LiPo percentage (<=3300->0, 3700->50, >=4180->100)."""
    # TODO: implement integer floor piecewise-linear mapping
    raise NotImplementedError("TODO: vbat_percent")


def check_dropout_margin(
    vbat_mv: int,
    diode_vf_mv: int = 400,
    ldo_drop_mv: int = 100,
    target_mv: int = 3300,
) -> tuple[bool, int]:
    """Return (regulated_ok, headroom_mv) after Schottky + LDO drops."""
    # TODO: headroom_mv = vbat_mv - diode_vf_mv - ldo_drop_mv - target_mv
    raise NotImplementedError("TODO: check_dropout_margin")


def power_cycle_step(post_vtgt_mv: int) -> tuple[bool, str, str]:
    """Decide (power_on, status_text, beep_kind) after a 700 ms power cycle.

    Fail closed: if rail is FAULT or OFF, turn power OFF, return
    (False, "FAULT - PWR OFF", "fault"). Otherwise (True, "POWER CYCLED", "ok").
    """
    # TODO: reuse classify_rail()
    raise NotImplementedError("TODO: power_cycle_step")


class OledDisplay:
    """Minimal SSD1306-style display state machine that fails fast on NACK."""

    def __init__(self, present: bool = True) -> None:
        self.present = present
        self.tx_attempts = 0
        self.last_lines: tuple[str, ...] = ()

    def show(self, lines: tuple[str, ...], write_fn) -> bool:
        """Send each line via write_fn(idx, text) -> bool.

        If not present, send nothing and return False.
        On the first False from write_fn, set self.present = False and stop.
        """
        # TODO: implement fail-fast refresh
        raise NotImplementedError("TODO: OledDisplay.show")


def uart_bridge_tick(
    host_rx: bytes,
    target_rx: bytes,
    max_target_burst: int = 64,
) -> tuple[bytes, bytes, bool, bytes]:
    """Process one non-blocking UART bridge iteration.

    Returns (to_target, to_host, exited, remaining_target_rx).
    Stop immediately and set exited=True if Ctrl+] (0x1D) appears in host_rx.
    Never forward more than max_target_burst bytes from target_rx in one tick.
    """
    # TODO: handle host_rx (stopping on 0x1D) and cap target_rx forwarding
    raise NotImplementedError("TODO: uart_bridge_tick")

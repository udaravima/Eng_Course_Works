"""Automated checkpoint & fault-injection tests for Lab 05."""

from __future__ import annotations

from csi_driver import CSIDriver
from virtual_slic import (
    CMD_ENABLE_PCM,
    CMD_GET_FW_VER,
    REG_BOOT_CFG,
    REG_IRQ_MASK0,
    REG_IRQ_MASK1,
    REG_SYS_CTRL,
    SlicHardwareFault,
    VirtualSLICBus,
)


def test_bring_up_and_wire_framing() -> None:
    bus = VirtualSLICBus()
    drv = CSIDriver(bus)
    boot_stat = drv.bring_up_hardware()
    assert (boot_stat & 0xFF) >= 0x10, f"Expected BOOT_STAT >= 0x10, got 0x{boot_stat:04x}"
    assert bus.regs[REG_IRQ_MASK0] == 0x0801
    assert bus.regs[REG_IRQ_MASK1] == 0x0300
    assert bus.regs[REG_BOOT_CFG] == 0x0000
    assert bus.csi_mode is True and not bus.esd_tripped

    # Verify CSI single-word padding quirk was sent on wire for SYS_CTRL = 0x0084
    expected_reset_frame = bytes([0x7E, REG_SYS_CTRL, 0x00, 0x84, 0x00, 0x84])
    assert ("W", expected_reset_frame) in bus.wire_log, "Missing 6-byte padded CSI write for 0x0084!"
    print("[PASS] 1. Clock-first bring-up, CSI 4-byte padding quirk, and BOOT_STAT poll")


def test_mailbox_fw_version() -> None:
    bus = VirtualSLICBus()
    drv = CSIDriver(bus)
    drv.bring_up_hardware()
    drv.mailbox_write_cmd([CMD_GET_FW_VER])
    resp = drv.mailbox_read_response()
    assert resp == [0x80010008, 0x02010018], f"Unexpected FW version response: {[hex(x) for x in resp]}"
    print("[PASS] 2. Mailbox halfword-swapped 32-bit write & FW version readback")


def test_mailbox_enable_pcm() -> None:
    bus = VirtualSLICBus()
    drv = CSIDriver(bus)
    drv.bring_up_hardware()
    drv.mailbox_write_cmd([CMD_ENABLE_PCM, 0x00010000])
    resp = drv.mailbox_read_response()
    assert resp == [0x00020004]
    assert bus.pcm_enabled is True
    print("[PASS] 3. Multi-word mailbox command (chunked <=4B bursts) enables PCM TDM")


def test_break_it_esd_on_missing_clocks() -> None:
    bus = VirtualSLICBus()
    try:
        bus.set_resetq(0, 10_000)
        bus.set_resetq(1, 2_500)  # clocks NOT started!
        raise AssertionError("Releasing RESETQ before clocks MUST trigger ESD!")
    except SlicHardwareFault as exc:
        assert "ESD" in str(exc) and bus.esd_tripped
    print("[PASS] 4. Break-It-On-Purpose: releasing RESETQ before clocks trips ESD")


def test_break_it_soft_reset_drops_csi_mode() -> None:
    bus = VirtualSLICBus()
    drv = CSIDriver(bus)
    drv.bring_up_hardware()
    # Writing 0x0080 (bit 2 = 0) instead of 0x0084 drops CSI mode!
    drv.csi_write_words(REG_SYS_CTRL, [0x0080])
    assert bus.csi_mode is False
    try:
        drv.csi_read_words(REG_IRQ_MASK0, 1)
        raise AssertionError("Subsequent CSI read must fail after dropping CSI mode!")
    except SlicHardwareFault as exc:
        assert "CSI mode" in str(exc)
    print("[PASS] 5. Break-It-On-Purpose: writing 0x0080 instead of 0x0084 cuts off CSI link")


def test_break_it_unpadded_short_write_rejected() -> None:
    bus = VirtualSLICBus()
    drv = CSIDriver(bus)
    drv.bring_up_hardware()
    try:
        bus.csi_transfer_write(bytes([0x7E, REG_IRQ_MASK0, 0x08, 0x01]))  # missing 2-byte duplicate!
        raise AssertionError("Unpadded 2-byte non-FIFO CSI write must be rejected!")
    except SlicHardwareFault as exc:
        assert "4-byte padded" in str(exc)
    print("[PASS] 6. Break-It-On-Purpose: unpadded 2-byte non-FIFO write rejected by CSI bus")


def main() -> None:
    test_bring_up_and_wire_framing()
    test_mailbox_fw_version()
    test_mailbox_enable_pcm()
    test_break_it_esd_on_missing_clocks()
    test_break_it_soft_reset_drops_csi_mode()
    test_break_it_unpadded_short_write_rejected()
    print("\nALL CHECKPOINTS PASSED!")


if __name__ == "__main__":
    main()

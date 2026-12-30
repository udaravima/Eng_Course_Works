"""Lab 05 Solution: EN7528 CSI Framer & DXS101 SLIC Host Driver."""

from __future__ import annotations

import struct

from virtual_slic import (
    REG_BOOT_CFG,
    REG_BOOT_STAT,
    REG_IRQ_MASK0,
    REG_IRQ_MASK1,
    REG_MBX_FIFO,
    REG_MBX_STAT,
    REG_SYS_CTRL,
    VirtualSLICBus,
)


class CSIDriver:
    def __init__(self, bus: VirtualSLICBus) -> None:
        self.bus = bus

    def csi_write_words(self, reg: int, words16: list[int]) -> None:
        """Frame 16-bit big-endian words into <=4-byte CSI write bursts (0x7e)."""
        payload = b"".join(struct.pack(">H", w & 0xFFFF) for w in words16)
        # CSI single-word padding quirk: non-FIFO 2-byte writes duplicate the halfword
        if reg != REG_MBX_FIFO and len(payload) == 2:
            payload = payload + payload
        for off in range(0, len(payload), 4):
            chunk = payload[off : off + 4]
            self.bus.csi_transfer_write(bytes([0x7E, reg]) + chunk)

    def csi_read_words(self, reg: int, num_words: int) -> list[int]:
        """Read `num_words` 16-bit big-endian words in <=2-word CSI bursts (0xbe)."""
        out: list[int] = []
        remaining = num_words
        while remaining > 0:
            chunk_words = min(2, remaining)
            raw = self.bus.csi_transfer_read(bytes([0xBE, reg]), chunk_words * 2)
            for i in range(0, len(raw), 2):
                out.append(struct.unpack_from(">H", raw, i)[0])
            remaining -= chunk_words
        return out

    def bring_up_hardware(self, max_boot_polls: int = 20) -> int:
        """Enforce clocks-before-reset -> PLL lock -> IRQ masks -> CSI soft reset -> boot poll."""
        # 1. Start PCM1 clocks BEFORE releasing RESETQ (prevents ESD!)
        self.bus.configure_pcm_clocks(fsc_hz=8000, pclk_hz=2048000)
        # 2. Assert active-low RESETQ >= 20 us, release high, wait >= 2 ms for PLL lock
        self.bus.set_resetq(0, hold_us=10_000)
        self.bus.set_resetq(1, hold_us=2_500)
        # 3. Configure default interrupt masks
        self.csi_write_words(REG_IRQ_MASK0, [0x0801])
        self.csi_write_words(REG_IRQ_MASK1, [0x0300])
        # 4. Enter boot mode and trigger soft reset while keeping bit 2 (CSI mode) set
        self.csi_write_words(REG_BOOT_CFG, [0x0003])
        self.csi_write_words(REG_SYS_CTRL, [0x0084])
        # 5. Poll BOOT_STAT until low byte >= 0x10
        for _ in range(max_boot_polls):
            stat = self.csi_read_words(REG_BOOT_STAT, 1)[0]
            if (stat & 0xFF) >= 0x10:
                self.csi_write_words(REG_BOOT_CFG, [0x0000])
                return stat
        raise TimeoutError("Timed out waiting for DXS101 BOOT_STAT >= 0x10")

    def mailbox_write_cmd(self, words32: list[int]) -> None:
        """Check MBX_STAT free inbox bytes and write halfword-swapped 32-bit words."""
        need_bytes = len(words32) * 4
        stat = self.csi_read_words(REG_MBX_STAT, 1)[0]
        free_bytes = (stat & 0xFF) << 1
        if free_bytes < need_bytes:
            raise RuntimeError(f"Mailbox inbox full: need {need_bytes} B, only {free_bytes} B free")
        wire_words16: list[int] = []
        for w in words32:
            # DXS101 mailbox transmits lower 16-bit halfword first, then upper halfword
            wire_words16.append(w & 0xFFFF)
            wire_words16.append((w >> 16) & 0xFFFF)
        self.csi_write_words(REG_MBX_FIFO, wire_words16)

    def mailbox_read_response(self) -> list[int]:
        """Read pending outbox 16-bit words and reassemble 32-bit response words."""
        stat = self.csi_read_words(REG_MBX_STAT, 1)[0]
        out_words16 = (stat >> 8) & 0xFF
        if out_words16 == 0:
            return []
        if out_words16 % 2 != 0:
            raise RuntimeError(f"Expected even 16-bit word count in outbox, got {out_words16}")
        raw16 = self.csi_read_words(REG_MBX_FIFO, out_words16)
        return [(raw16[i + 1] << 16) | raw16[i] for i in range(0, len(raw16), 2)]

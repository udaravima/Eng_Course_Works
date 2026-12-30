"""Behavioral simulator of an EN7528 PCM1/CSI bus wired to a DXS101-class FXS SLIC.

Provided for Lab 05 — do not edit. Models:
- Clock-before-reset & PLL-lock invariants (ESD fault if violated)
- CSI framing (0x7e write / 0xbe read, <=4 payload bytes, single-word padding quirk)
- Soft reset retaining CSI mode (0x0084 vs 0x0080)
- Mailbox FIFO (0x14) + MBX_STAT (0x18) with halfword-swapped 32-bit words
"""

from __future__ import annotations

import struct

REG_SYS_CTRL = 0x06
REG_IRQ_MASK0 = 0x08
REG_IRQ_MASK1 = 0x0A
REG_IRQ_STAT = 0x10
REG_IRQ_ACK = 0x12
REG_MBX_FIFO = 0x14
REG_MBX_STAT = 0x18
REG_BOOT_CFG = 0x20
REG_BOOT_STAT = 0x24

CMD_GET_FW_VER = 0x80010004   # Read FW version (4-byte header)
CMD_ENABLE_PCM = 0x00020008   # Enable PCM TDM timeslot (8-byte msg)


class SlicHardwareFault(RuntimeError):
    """Raised when a hardware sequencing or CSI wire-protocol invariant is violated."""


class VirtualSLICBus:
    def __init__(self) -> None:
        self.fsc_hz: int = 0
        self.pclk_hz: int = 0
        self.resetq_level: int = 0
        self.reset_low_us: int = 0
        self.pll_locked: bool = False
        self.esd_tripped: bool = False
        self.csi_mode: bool = True
        self.boot_polls_left: int = 0
        self.pcm_enabled: bool = False
        self.regs: dict[int, int] = {
            REG_SYS_CTRL: 0x0004,
            REG_IRQ_MASK0: 0x0000,
            REG_IRQ_MASK1: 0x0000,
            REG_IRQ_STAT: 0x0000,
            REG_BOOT_CFG: 0x0000,
            REG_BOOT_STAT: 0x0001,
        }
        self._inbox_words: list[int] = []
        self._outbox_words: list[int] = []
        self.inbox_capacity_words: int = 16  # 32 bytes
        self.wire_log: list[tuple[str, bytes]] = []

    def configure_pcm_clocks(self, fsc_hz: int, pclk_hz: int) -> None:
        if fsc_hz != 8000 or pclk_hz not in (2048000, 4096000):
            raise SlicHardwareFault(f"Invalid PCM clocks: FSC={fsc_hz} Hz, PCLK={pclk_hz} Hz")
        if self.resetq_level == 1 and (self.fsc_hz != 0 or self.pclk_hz != 0):
            self.esd_tripped = True
            raise SlicHardwareFault("ESD: Changing PCM clocks without hardware reset is forbidden")
        self.fsc_hz = fsc_hz
        self.pclk_hz = pclk_hz

    def set_resetq(self, level: int, hold_us: int) -> None:
        if level not in (0, 1):
            raise ValueError("RESETQ level must be 0 or 1")
        if level == 0:
            self.resetq_level = 0
            self.reset_low_us = hold_us
            self.pll_locked = False
            self.esd_tripped = False
            self.csi_mode = True
            self.regs[REG_BOOT_STAT] = 0x0001
        else:
            # Releasing RESETQ high: clocks MUST already be running!
            if self.fsc_hz != 8000 or self.pclk_hz not in (2048000, 4096000):
                self.esd_tripped = True
                self.resetq_level = 1
                raise SlicHardwareFault("ESD tripped: RESETQ released before FSC/PCLK clocks started!")
            if self.reset_low_us < 20:
                raise SlicHardwareFault(f"RESETQ low pulse too short ({self.reset_low_us} us < 20 us)")
            self.resetq_level = 1
            if hold_us >= 2000:
                self.pll_locked = True

    def wait_us(self, delay_us: int) -> None:
        if self.resetq_level == 1 and not self.esd_tripped and delay_us >= 2000:
            self.pll_locked = True

    def _check_bus_ready(self) -> None:
        if self.esd_tripped:
            raise SlicHardwareFault("SLIC is in Emergency Shutdown (ESD)")
        if not self.pll_locked:
            raise SlicHardwareFault("CSI transfer before PLL lock (>= 2 ms after RESETQ high)")
        if not self.csi_mode:
            raise SlicHardwareFault("SLIC left CSI mode (bit 2 cleared during SYS_CTRL soft reset)")

    def csi_transfer_write(self, frame: bytes) -> None:
        self._check_bus_ready()
        self.wire_log.append(("W", frame))
        if len(frame) < 4 or frame[0] != 0x7E:
            raise SlicHardwareFault(f"Invalid CSI write frame: {frame.hex()}")
        reg = frame[1]
        payload = frame[2:]
        if len(payload) > 4 or (len(payload) % 2) != 0:
            raise SlicHardwareFault(f"CSI write payload must be 2 or 4 bytes, got {len(payload)}")

        if reg != REG_MBX_FIFO:
            # Hardware quirk: non-FIFO CSI writes require 4 payload bytes (duplicated word)
            if len(payload) != 4:
                raise SlicHardwareFault(
                    f"CSI non-FIFO write to 0x{reg:02x} requires 4-byte padded payload, got {len(payload)}"
                )
            w0, w1 = struct.unpack(">HH", payload)
            if w0 != w1:
                raise SlicHardwareFault(
                    f"CSI single-word write to 0x{reg:02x} expected duplicated halfword, got 0x{w0:04x}/0x{w1:04x}"
                )
            self._handle_reg_write(reg, w0)
        else:
            words = [struct.unpack_from(">H", payload, i)[0] for i in range(0, len(payload), 2)]
            if len(self._inbox_words) + len(words) > self.inbox_capacity_words:
                raise SlicHardwareFault("Mailbox inbox overflow!")
            self._inbox_words.extend(words)
            self._process_mailbox()

    def csi_transfer_read(self, cmd: bytes, rx_len: int) -> bytes:
        self._check_bus_ready()
        self.wire_log.append(("R", cmd))
        if len(cmd) != 2 or cmd[0] != 0xBE:
            raise SlicHardwareFault(f"Invalid CSI read command: {cmd.hex()}")
        if rx_len not in (2, 4):
            raise SlicHardwareFault(f"CSI read burst must be 2 or 4 bytes, got {rx_len}")
        reg = cmd[1]
        num_words = rx_len // 2
        if reg == REG_MBX_FIFO:
            if len(self._outbox_words) < num_words:
                raise SlicHardwareFault("Mailbox outbox underflow")
            out = self._outbox_words[:num_words]
            del self._outbox_words[:num_words]
            return b"".join(struct.pack(">H", w) for w in out)
        val = self._handle_reg_read(reg)
        return struct.pack(">H", val) * num_words

    def _handle_reg_write(self, reg: int, val: int) -> None:
        if reg == REG_SYS_CTRL:
            self.regs[reg] = val
            if val & 0x0080:
                # Soft reset: bit 2 MUST remain set to stay in CSI mode
                if not (val & 0x0004):
                    self.csi_mode = False
                    return
                if self.regs.get(REG_BOOT_CFG) == 0x0003:
                    self.regs[REG_BOOT_STAT] = 0x0004
                    self.boot_polls_left = 2  # becomes >= 0x10 on 3rd poll
        elif reg == REG_IRQ_ACK:
            self.regs[REG_IRQ_STAT] &= ~val
        else:
            self.regs[reg] = val

    def _handle_reg_read(self, reg: int) -> int:
        if reg == REG_BOOT_STAT:
            if self.boot_polls_left > 0:
                self.boot_polls_left -= 1
                if self.boot_polls_left == 0:
                    self.regs[REG_BOOT_STAT] = 0x0014
            return self.regs[REG_BOOT_STAT]
        if reg == REG_MBX_STAT:
            free_words = self.inbox_capacity_words - len(self._inbox_words)
            out_words = len(self._outbox_words)
            return ((out_words & 0xFF) << 8) | (free_words & 0xFF)
        return self.regs.get(reg, 0x0000)

    def _process_mailbox(self) -> None:
        if len(self._inbox_words) < 2:
            return
        # Unswap first 32-bit header word: wire sends [lo16, hi16]
        hdr = (self._inbox_words[1] << 16) | self._inbox_words[0]
        msg_bytes = hdr & 0xFF
        needed_words = msg_bytes // 2
        if len(self._inbox_words) < needed_words:
            return
        raw_words = self._inbox_words[:needed_words]
        del self._inbox_words[:needed_words]
        words32 = [(raw_words[i + 1] << 16) | raw_words[i] for i in range(0, len(raw_words), 2)]

        if words32[0] == CMD_GET_FW_VER:
            # Reply with 2 x 32-bit words (header + fictional FW version 0x02010018)
            resp32 = [0x80010008, 0x02010018]
            for w in resp32:
                self._outbox_words.extend([w & 0xFFFF, (w >> 16) & 0xFFFF])
        elif words32[0] == CMD_ENABLE_PCM and len(words32) >= 2:
            self.pcm_enabled = True
            resp32 = [0x00020004]
            for w in resp32:
                self._outbox_words.extend([w & 0xFFFF, (w >> 16) & 0xFFFF])
        else:
            raise SlicHardwareFault(f"Unknown mailbox command header 0x{words32[0]:08x}")

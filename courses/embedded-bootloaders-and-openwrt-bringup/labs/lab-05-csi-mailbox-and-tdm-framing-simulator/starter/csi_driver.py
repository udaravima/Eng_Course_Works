"""Lab 05 Starter: EN7528 CSI Framer & DXS101 SLIC Host Driver.

Complete the 5 TODO methods and run `python3 test_lab.py` to verify each checkpoint.
"""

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
        """TODO 1: Frame and send 16-bit register/FIFO words over CSI (cmd = 0x7e).
        - Encode `words16` as big-endian 16-bit integers (`>H`).
        - CSI single-word padding quirk: if `reg != REG_MBX_FIFO` and `len(payload) == 2`,
          duplicate the 2 bytes to 4 bytes (`payload = payload + payload`).
        - Send in bursts of at most 4 payload bytes via `self.bus.csi_transfer_write`.
        """
        raise NotImplementedError("TODO 1: implement csi_write_words")

    def csi_read_words(self, reg: int, num_words: int) -> list[int]:
        """TODO 2: Read `num_words` 16-bit words from `reg` over CSI (cmd = 0xbe).
        - Request at most 2 words (4 bytes) per `self.bus.csi_transfer_read` call.
        - Unpack big-endian `>H` integers and return the full list of `num_words` ints.
        """
        raise NotImplementedError("TODO 2: implement csi_read_words")

    def bring_up_hardware(self, max_boot_polls: int = 20) -> int:
        """TODO 3: Perform the exact clock-first DXS101 bring-up sequence:
        1. Configure PCM clocks: `FSC = 8000` Hz, `PCLK = 2048000` Hz.
        2. Pulse `RESETQ`: low (`0`) for `10_000` us, high (`1`) for `2_500` us (PLL lock).
        3. Write default IRQ masks: `REG_IRQ_MASK0 = 0x0801`, `REG_IRQ_MASK1 = 0x0300`.
        4. Enter boot mode (`REG_BOOT_CFG = 0x0003`) and issue CSI-retaining soft reset
           (`REG_SYS_CTRL = 0x0084`).
        5. Poll `REG_BOOT_STAT` up to `max_boot_polls` times until `(val & 0xFF) >= 0x10`.
        6. Clear `REG_BOOT_CFG = 0x0000` and return the final `BOOT_STAT` value.
        """
        raise NotImplementedError("TODO 3: implement bring_up_hardware")

    def mailbox_write_cmd(self, words32: list[int]) -> None:
        """TODO 4: Send a 32-bit mailbox command to `REG_MBX_FIFO` (0x14).
        1. Read `REG_MBX_STAT` (0x18); compute `free_bytes = (stat & 0xFF) << 1`.
        2. Raise `RuntimeError` if `free_bytes < len(words32) * 4`.
        3. For each 32-bit word `w`, swap halfwords `[w & 0xFFFF, (w >> 16) & 0xFFFF]`
           and write them to `REG_MBX_FIFO` using `csi_write_words`.
        """
        raise NotImplementedError("TODO 4: implement mailbox_write_cmd")

    def mailbox_read_response(self) -> list[int]:
        """TODO 5: Read all pending 32-bit response words from the mailbox outbox.
        1. Read `REG_MBX_STAT` (0x18); compute `out_words16 = (stat >> 8) & 0xFF`.
        2. Read `out_words16` 16-bit words from `REG_MBX_FIFO`.
        3. Reassemble 32-bit words from each `(lo16, hi16)` pair: `(hi16 << 16) | lo16`.
        """
        raise NotImplementedError("TODO 5: implement mailbox_read_response")

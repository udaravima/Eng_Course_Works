"""Lab 04 Starter: ONFI 1.0 Parser, Read-Only serprog Firewall & Ping-Pong Ring.

Fill in every function/method marked TODO. Do not modify test_lab.py.
"""

import struct

S_ACK = 0x06
S_NAK = 0x15
ONFI_PAGE_SIZE = 256

WRITE_OPCODES = frozenset({
    0x01, 0x02, 0x06, 0x11, 0x12, 0x1F, 0x20, 0x21,
    0x31, 0x32, 0x34, 0x3E, 0x42, 0x44, 0x50, 0x52,
    0x5C, 0x60, 0xC7, 0xD8, 0xDC,
})


def onfi_crc16(buf: bytes) -> int:
    """Compute non-reflected ONFI 1.0 CRC-16 (init=0x4F4E, poly=0x8005)."""
    # TODO: XOR each byte into upper 8 bits of crc, shift 8 times with 0x8005 on MSB=1.
    raise NotImplementedError("TODO: implement onfi_crc16")


def parse_onfi_copies(buf: bytes) -> dict | None:
    """Scan consecutive 256-byte ONFI copies and return the first valid parsed dict.

    Keys: model, main_size, spare_size, pages_per_block, blocks_per_lun, planes, ecc_bits.
    Return None if no copy passes magic + CRC-16.
    """
    # TODO: check buf[off:off+4] == b"ONFI" and onfi_crc16(page[:254]) == u16 LE @ 254.
    raise NotImplementedError("TODO: implement parse_onfi_copies")


class SerprogFirewall:
    """Minimal read-only serprog handler rejecting mutating SPI opcodes."""

    def __init__(self, spi_cb, allow_writes: bool = False) -> None:
        self.spi_cb = spi_cb
        self.allow_writes = allow_writes

    def handle_spiop(self, tx: bytes, rx_len: int) -> tuple[int, bytes]:
        """Execute O_SPIOP if allowed; return (status_byte, rx_bytes).

        Block any tx[0] in WRITE_OPCODES with (S_NAK, b"") when not allow_writes,
        WITHOUT calling self.spi_cb.
        """
        # TODO: check write firewall, call self.spi_cb(tx, rx_len), return (S_ACK, rx).
        raise NotImplementedError("TODO: implement handle_spiop")


class PingPongRing:
    """Two-slot FIFO ping-pong buffer modeling producer/consumer handoff."""

    def __init__(self) -> None:
        self.slots: list[bytes | None] = [None, None]
        self.prod_idx = 0
        self.cons_idx = 0
        self.closed = False

    def try_push(self, data: bytes) -> bool:
        """Push into current producer slot if open and empty; advance prod_idx."""
        # TODO: reject if closed or current slot occupied.
        raise NotImplementedError("TODO: implement try_push")

    def try_pop(self) -> bytes | None:
        """Pop from current consumer slot if occupied; advance cons_idx."""
        # TODO: return None if empty.
        raise NotImplementedError("TODO: implement try_pop")

    def close(self) -> None:
        self.closed = True

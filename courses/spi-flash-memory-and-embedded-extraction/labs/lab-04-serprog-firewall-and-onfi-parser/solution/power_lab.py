"""Lab 04 Solution: ONFI 1.0 Parser, Read-Only serprog Firewall & Ping-Pong Ring."""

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
    crc = 0x4F4E
    for b in buf:
        crc ^= b << 8
        for _ in range(8):
            if crc & 0x8000:
                crc = ((crc << 1) ^ 0x8005) & 0xFFFF
            else:
                crc = (crc << 1) & 0xFFFF
    return crc


def parse_onfi_copies(buf: bytes) -> dict | None:
    """Scan consecutive 256-byte ONFI copies and return the first valid parsed dict."""
    for off in range(0, len(buf) - ONFI_PAGE_SIZE + 1, ONFI_PAGE_SIZE):
        page = buf[off : off + ONFI_PAGE_SIZE]
        if page[0:4] != b"ONFI":
            continue
        (expected_crc,) = struct.unpack_from("<H", page, 254)
        if onfi_crc16(page[:254]) != expected_crc:
            continue
        il_bits = page[110]
        return {
            "model": page[44:64].decode("ascii", errors="replace").rstrip(" \x00"),
            "main_size": struct.unpack_from("<I", page, 80)[0],
            "spare_size": struct.unpack_from("<H", page, 84)[0],
            "pages_per_block": struct.unpack_from("<I", page, 92)[0],
            "blocks_per_lun": struct.unpack_from("<I", page, 96)[0],
            "planes": (1 << il_bits) if il_bits <= 2 else 1,
            "ecc_bits": page[112],
        }
    return None


class SerprogFirewall:
    """Minimal read-only serprog handler rejecting mutating SPI opcodes."""

    def __init__(self, spi_cb, allow_writes: bool = False) -> None:
        self.spi_cb = spi_cb
        self.allow_writes = allow_writes

    def handle_spiop(self, tx: bytes, rx_len: int) -> tuple[int, bytes]:
        """Execute O_SPIOP if allowed; return (status_byte, rx_bytes)."""
        if not self.allow_writes and tx and tx[0] in WRITE_OPCODES:
            return S_NAK, b""
        return S_ACK, self.spi_cb(tx, rx_len)


class PingPongRing:
    """Two-slot FIFO ping-pong buffer modeling producer/consumer handoff."""

    def __init__(self) -> None:
        self.slots: list[bytes | None] = [None, None]
        self.prod_idx = 0
        self.cons_idx = 0
        self.closed = False

    def try_push(self, data: bytes) -> bool:
        if self.closed or self.slots[self.prod_idx] is not None:
            return False
        self.slots[self.prod_idx] = data
        self.prod_idx ^= 1
        return True

    def try_pop(self) -> bytes | None:
        item = self.slots[self.cons_idx]
        if item is None:
            return None
        self.slots[self.cons_idx] = None
        self.cons_idx ^= 1
        return item

    def close(self) -> None:
        self.closed = True

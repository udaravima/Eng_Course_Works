"""Behavioral simulator of a multi-plane SPI NAND flash die.

Models two key hardware behaviors from the Micron M79A / MT29F2G01 datasheet:
1. Each plane has its own cache register. PAGE READ (0x13) loads the row into
   the cache register of that row's plane: plane = (row >> page_addr_bits) & (planes - 1).
2. READ FROM CACHE (0x0B / 0x6B) reads from the cache register named by the
   column address's plane-select bit: plane = (col >> plane_bit) & (planes - 1).

Also supports fault injection on quad (x4) or single (x1) cache reads so you
can test double-read verification and automatic quad -> single fallback.
"""

NAND_OP_PAGE_READ = 0x13
NAND_OP_READ_CACHE = 0x0B
NAND_OP_READ_CACHE4 = 0x6B
NAND_OP_READ_ID = 0x9F


def sim_byte(row: int, offset: int) -> int:
    """Deterministic array byte value for (row, offset)."""
    return (row * 31 + offset * 7 + (row >> 3)) & 0xFF


def sim_page(row: int, length: int) -> bytes:
    """Deterministic full page contents for a given row."""
    return bytes(sim_byte(row, i) for i in range(length))


class SimNand:
    def __init__(
        self,
        planes: int = 2,
        page_size: int = 64,
        pages_per_block: int = 8,
        page_addr_bits: int = 3,
        plane_bit: int = 6,
    ) -> None:
        self.planes = planes
        self.page_size = page_size
        self.pages_per_block = pages_per_block
        self.page_addr_bits = page_addr_bits
        self.plane_bit = plane_bit
        # Separate cache register per plane (power-on value: all 0xFF)
        self.cache = [bytearray(b"\xFF" * page_size) for _ in range(planes)]
        self.page_reads = 0
        self.cache_reads = 0
        self.quad_reads = 0
        self.single_reads = 0
        self.last_row = 0
        self.quad_noisy = False
        self.single_noisy = False
        self.noisy_row = -1
        self.noise_tick = 0
        self.id_bytes = bytes([0x2C, 0x24, 0x2C])

    def xfer(self, cmd: int, addr: int, rx_len: int = 0, quad: bool = False) -> bytes:
        if cmd == NAND_OP_PAGE_READ:
            row = addr
            plane = (row >> self.page_addr_bits) & (self.planes - 1)
            self.cache[plane][:] = sim_page(row, self.page_size)
            self.last_row = row
            self.page_reads += 1
            return b""

        if cmd in (NAND_OP_READ_CACHE, NAND_OP_READ_CACHE4):
            # Lower 8 bits of addr are the dummy byte; upper bits are the 16-bit column.
            col = addr >> 8
            plane = (col >> self.plane_bit) & (self.planes - 1)
            off = col & ((1 << self.plane_bit) - 1)
            out = bytearray(rx_len)
            for i in range(rx_len):
                pos = off + i
                out[i] = self.cache[plane][pos] if pos < self.page_size else 0xFF
            self.cache_reads += 1
            if quad:
                self.quad_reads += 1
            else:
                self.single_reads += 1
            noisy = (
                (self.quad_noisy or self.last_row == self.noisy_row)
                if quad
                else self.single_noisy
            )
            if noisy and rx_len > 0:
                self.noise_tick += 1
                idx = self.noise_tick % rx_len
                out[idx] ^= 1 << (self.noise_tick % 8)
            return bytes(out)

        if cmd == NAND_OP_READ_ID:
            return bytes(self.id_bytes[i] if i < len(self.id_bytes) else 0 for i in range(rx_len))

        raise ValueError(f"Unsupported opcode: 0x{cmd:02X}")

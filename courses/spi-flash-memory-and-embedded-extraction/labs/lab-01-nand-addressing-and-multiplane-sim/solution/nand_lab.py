"""Lab 01 Solution: NAND Addressing, Multi-Plane Sequencing & Bug Detection."""

from sim_nand import (
    NAND_OP_PAGE_READ,
    NAND_OP_READ_CACHE,
    NAND_OP_READ_CACHE4,
    SimNand,
)

QUAD_FALLBACK_LIMIT = 3


def nand_row_addr(block: int, page: int, page_addr_bits: int) -> int:
    """Return the 32-bit unsigned linear row address for (block, page)."""
    page_mask = (1 << page_addr_bits) - 1
    # Keep full 32-bit width — narrowing to uint16_t aliases block 1024 -> row 0.
    return ((block << page_addr_bits) | (page & page_mask)) & 0xFFFFFFFF


def nand_plane_bit(main_size: int) -> int:
    """Return the bit position of the plane-select bit (fls(main_size))."""
    bit = 0
    while main_size:
        bit += 1
        main_size >>= 1
    return bit


def nand_cache_column(row: int, page_addr_bits: int, planes: int, plane_bit: int) -> int:
    """Return the READ FROM CACHE column address including the plane-select bit."""
    if planes <= 1:
        return 0
    # Plane bits sit at the bottom of the block address (e.g. RA6 on 64-page blocks).
    plane = (row >> page_addr_bits) & (planes - 1)
    return plane << plane_bit


class NandSequencer:
    """Pure read-path sequencer talking to a SimNand via xfer()."""

    def __init__(self, sim: SimNand, planes: int, page_addr_bits: int, main_size: int) -> None:
        self.sim = sim
        self.planes = planes if planes > 0 else 1
        self.page_addr_bits = page_addr_bits
        self.plane_bit = nand_plane_bit(main_size)
        self.cache_col = 0
        self.quad = False
        self.quad_fallbacks = 0
        self.retries = 0

    def set_quad(self, enabled: bool) -> None:
        self.quad = enabled
        self.quad_fallbacks = 0

    def page_read(self, row: int) -> None:
        """Issue PAGE READ (0x13) and save the plane-select column for cache reads."""
        self.cache_col = nand_cache_column(row, self.page_addr_bits, self.planes, self.plane_bit)
        self.sim.xfer(NAND_OP_PAGE_READ, row & 0xFFFFFF)

    def read_cache(self, length: int, quad: bool) -> bytes:
        """Issue READ FROM CACHE (0x0B single or 0x6B quad) with 16-bit col + 8-bit dummy."""
        cmd = NAND_OP_READ_CACHE4 if quad else NAND_OP_READ_CACHE
        return self.sim.xfer(cmd, self.cache_col << 8, rx_len=length, quad=quad)

    def _settle(self, length: int, max_retries: int, quad: bool) -> tuple[bool, bytes]:
        """Read cache until two consecutive reads agree (at most max_retries extra reads)."""
        buf = self.read_cache(length, quad)
        # Looping range(max_retries + 1) ensures max_retries == 0 still verifies once.
        for _ in range(max_retries + 1):
            nxt = self.read_cache(length, quad)
            if buf == nxt:
                return True, buf
            self.retries += 1
            buf = nxt
        return False, buf

    def read_page_verified(self, row: int, length: int, max_retries: int = 2) -> tuple[str, bytes]:
        """Read one page with double-read verify and quad -> single fallback."""
        self.page_read(row)
        ok, data = self._settle(length, max_retries, self.quad)
        if ok:
            return "OK", data
        if not self.quad:
            return "UNSTABLE", data

        # Quad failed, but the loaded cache still holds the page — re-read it single.
        ok_single, data = self._settle(length, max_retries, False)
        if not ok_single:
            return "UNSTABLE", data
        self.quad_fallbacks += 1
        if self.quad_fallbacks >= QUAD_FALLBACK_LIMIT:
            self.quad = False
        return "OK_SINGLE", data


def classify_odd_blocks(
    data: bytes, page_size: int, pages_per_block: int
) -> tuple[list[int], list[int], list[int]]:
    """Scan a dump for the missing plane-select signature on 2-plane chips."""
    block_bytes = page_size * pages_per_block
    total_blocks = len(data) // block_bytes
    erased = b"\xFF" * page_size
    affected, clean, inconclusive = [], [], []
    for blk in range(1, total_blocks, 2):
        ref_off = blk * block_bytes - page_size  # last page of preceding even block
        ref = data[ref_off : ref_off + page_size]
        base = blk * block_bytes
        mirrors = all(
            data[base + p * page_size : base + (p + 1) * page_size] == ref
            for p in range(pages_per_block)
        )
        if not mirrors:
            clean.append(blk)
        elif ref == erased:
            inconclusive.append(blk)
        else:
            affected.append(blk)
    return affected, clean, inconclusive

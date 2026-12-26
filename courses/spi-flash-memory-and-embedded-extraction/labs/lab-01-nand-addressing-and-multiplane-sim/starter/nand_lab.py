"""Lab 01 Starter: NAND Addressing, Multi-Plane Sequencing & Bug Detection.

Fill in every function/method marked TODO. Do not modify sim_nand.py or test_lab.py.
"""

from sim_nand import (
    NAND_OP_PAGE_READ,
    NAND_OP_READ_CACHE,
    NAND_OP_READ_CACHE4,
    SimNand,
)

QUAD_FALLBACK_LIMIT = 3


def nand_row_addr(block: int, page: int, page_addr_bits: int) -> int:
    """Return the 32-bit unsigned linear row address for (block, page)."""
    # TODO: mask page to page_addr_bits, shift block left, OR together, mask to 32 bits.
    raise NotImplementedError("TODO: implement nand_row_addr")


def nand_plane_bit(main_size: int) -> int:
    """Return the bit position of the plane-select bit (fls(main_size))."""
    # TODO: count right-shifts until main_size reaches 0 (e.g. 2048 -> 12).
    raise NotImplementedError("TODO: implement nand_plane_bit")


def nand_cache_column(row: int, page_addr_bits: int, planes: int, plane_bit: int) -> int:
    """Return the READ FROM CACHE column address including the plane-select bit."""
    # TODO: if planes <= 1 return 0; else extract plane from row and shift left by plane_bit.
    raise NotImplementedError("TODO: implement nand_cache_column")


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
        """Read cache until two consecutive reads agree (at most max_retries extra reads).

        NOTE: even max_retries == 0 MUST perform two reads and compare them once!
        Returns (agreed, last_bytes).
        """
        # TODO: read first sample into `buf`, loop `max_retries + 1` times reading `nxt`.
        # If buf == nxt return (True, buf). Else increment self.retries and update buf = nxt.
        raise NotImplementedError("TODO: implement _settle")

    def read_page_verified(self, row: int, length: int, max_retries: int = 2) -> tuple[str, bytes]:
        """Read one page with double-read verify and quad -> single fallback.

        Returns (status, data) where status is one of:
          - "OK":        two reads agreed in current mode
          - "OK_SINGLE": quad disagreed; two single reads from the SAME cache agreed
          - "UNSTABLE":  no two reads agreed
        After QUAD_FALLBACK_LIMIT fallback pages, sets self.quad = False.
        """
        # TODO: call self.page_read(row), settle in self.quad mode, and if quad fails,
        # re-read the SAME cache with quad=False (do NOT call page_read again!).
        raise NotImplementedError("TODO: implement read_page_verified")


def classify_odd_blocks(
    data: bytes, page_size: int, pages_per_block: int
) -> tuple[list[int], list[int], list[int]]:
    """Scan a dump for the missing plane-select signature on 2-plane chips.

    Returns (affected, clean, inconclusive) lists of odd block indices.
    """
    # TODO: mirror tools/check_planes.py:
    # For odd block `blk` (1, 3, 5, ...), compare every page in `blk` to the
    # last page of block `blk - 1`. If all mirror: inconclusive if ref is all 0xFF,
    # otherwise affected. If not all mirror: clean.
    raise NotImplementedError("TODO: implement classify_odd_blocks")

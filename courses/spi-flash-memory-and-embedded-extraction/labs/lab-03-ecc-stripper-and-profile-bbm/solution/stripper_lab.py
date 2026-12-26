"""Lab 03 Solution: Profile-Driven Bad-Block Detection, ECC Decode & OOB Stripper."""

MICRON_BBM = {"offset": 0, "length": 1, "good": 0xFF, "pages": ("first",)}
DS35_BBM = {"offset": 0, "length": 2, "good": 0xFF, "pages": ("first",)}

MICRON_ECC_MAP = {
    0: "ok",
    1: "corrected",
    2: "uncorrectable",
    3: "corrected_refresh",
    4: "corrected",
    5: "corrected_refresh",
    6: "corrected",
    7: "corrected",
}
DS35_ECC_MAP = {
    0: "ok",
    1: "corrected",
    2: "uncorrectable",
    3: "corrected_refresh",
}


def marker_pages(bbm: dict, pages_per_block: int) -> list[int]:
    """Return sorted unique page indices to inspect inside each block."""
    idx_map = {"first": 0, "second": 1, "last": pages_per_block - 1}
    return sorted({idx_map[p] for p in bbm["pages"] if idx_map[p] < pages_per_block})


def is_block_bad(
    pages: list[bytes],
    bbm: dict,
    main_size: int,
    spare_size: int,
    pages_per_block: int,
) -> bool:
    """Return True if any checked page in `pages` has a non-good bad-block marker."""
    if bbm["offset"] + bbm["length"] > spare_size:
        raise ValueError("Bad-block marker lies outside the spare area")
    lo = main_size + bbm["offset"]
    hi = lo + bbm["length"]
    good = bytes([bbm["good"]]) * bbm["length"]
    check = marker_pages(bbm, pages_per_block)
    return any(p < len(pages) and pages[p][lo:hi] != good for p in check)


def decode_ecc_status(status_byte: int, ecc_shift: int, ecc_mask: int, ecc_map: dict) -> str:
    """Decode a chip status register byte using profile shift, mask, and severity map."""
    field = (status_byte >> ecc_shift) & ecc_mask
    return ecc_map[field]


def strip_oob(
    raw_data: bytes,
    page_size: int,
    spare_size: int,
    pages_per_block: int,
    bbm: dict | None = None,
) -> tuple[bytes, list[int]]:
    """Strip spare/OOB bytes from a raw NAND dump, padding bad blocks with 0xFF."""
    bbm = bbm or MICRON_BBM
    main_size = page_size - spare_size
    if bbm["offset"] + bbm["length"] > spare_size:
        raise ValueError("Bad-block marker lies outside the spare area")
    total_pages = len(raw_data) // page_size
    bad_blocks: list[int] = []
    out = bytearray()
    block = 0
    while block * pages_per_block < total_pages:
        start_page = block * pages_per_block
        n = min(pages_per_block, total_pages - start_page)
        pages = [
            raw_data[(start_page + i) * page_size : (start_page + i + 1) * page_size]
            for i in range(n)
        ]
        # Buffer the whole block before writing so a "last" page marker condemns it all.
        if is_block_bad(pages, bbm, main_size, spare_size, pages_per_block):
            bad_blocks.append(block)
            out.extend(b"\xFF" * main_size * n)
        else:
            for pg in pages:
                out.extend(pg[:main_size])
        block += 1
    return bytes(out), bad_blocks

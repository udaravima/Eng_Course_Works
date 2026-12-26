"""Lab 03 Starter: Profile-Driven Bad-Block Detection, ECC Decode & OOB Stripper.

Fill in every function marked TODO. Do not modify test_lab.py.
"""

# Example vendor profiles (matching db/profiles/micron.yml & dosilicon.yml)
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
    # TODO: map "first"->0, "second"->1, "last"->pages_per_block-1, keep < pages_per_block.
    raise NotImplementedError("TODO: implement marker_pages")


def is_block_bad(
    pages: list[bytes],
    bbm: dict,
    main_size: int,
    spare_size: int,
    pages_per_block: int,
) -> bool:
    """Return True if any checked page in `pages` has a non-good bad-block marker."""
    # TODO: validate bbm["offset"] + bbm["length"] <= spare_size (raise ValueError if not).
    # Compare pages[p][lo:hi] against bytes([bbm["good"]]) * bbm["length"].
    raise NotImplementedError("TODO: implement is_block_bad")


def decode_ecc_status(status_byte: int, ecc_shift: int, ecc_mask: int, ecc_map: dict) -> str:
    """Decode a chip status register byte using profile shift, mask, and severity map."""
    # TODO: extract (status_byte >> ecc_shift) & ecc_mask and look it up in ecc_map.
    raise NotImplementedError("TODO: implement decode_ecc_status")


def strip_oob(
    raw_data: bytes,
    page_size: int,
    spare_size: int,
    pages_per_block: int,
    bbm: dict | None = None,
) -> tuple[bytes, list[int]]:
    """Strip spare/OOB bytes from a raw NAND dump, padding bad blocks with 0xFF.

    Returns (clean_main_bytes, bad_block_indices).
    """
    # TODO: read each block whole, call is_block_bad(), write 0xFF padding or main areas.
    raise NotImplementedError("TODO: implement strip_oob")

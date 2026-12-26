"""Lab 02 Solution: NANDMP v2 Wire Header, Per-Page CRC & Cross-Dump Repair."""

from collections import Counter
import struct
import zlib

HEADER_FMT = "<6sBBHHHHIBBBBII"
HEADER_SIZE = 32
HEADER_MAGIC = b"NANDMP"


def crc32_u32(data: bytes) -> int:
    """Standard reflected IEEE CRC32 (poly 0xEDB88320), always unsigned 32-bit."""
    return zlib.crc32(data) & 0xFFFFFFFF


def pack_header(g: dict) -> bytes:
    """Pack a geometry dict into the 32-byte little-endian NANDMP v2 header."""
    body = struct.pack(
        HEADER_FMT[:-1],
        HEADER_MAGIC,
        g.get("proto_version", 2),
        g["flags"],
        g["page_size"],
        g["spare_size"],
        g["pages_per_block"],
        g["total_blocks"],
        g["total_pages"],
        g["mfr_id"],
        g["dev_id"],
        g["page_addr_bits"],
        0,  # reserved byte
        g["total_bytes"],
    )
    return body + struct.pack("<I", crc32_u32(body))


def parse_header(buf: bytes) -> dict:
    """Validate and unpack a 32-byte NANDMP header. Raise ValueError on any error."""
    if len(buf) != HEADER_SIZE:
        raise ValueError(f"Expected {HEADER_SIZE}-byte header, got {len(buf)}")
    (
        magic,
        ver,
        flags,
        page_size,
        spare_size,
        ppb,
        total_blocks,
        total_pages,
        mfr,
        dev,
        page_addr_bits,
        _res,
        total_bytes,
        crc,
    ) = struct.unpack(HEADER_FMT, buf)
    if magic != HEADER_MAGIC:
        raise ValueError(f"Bad header magic: {magic!r}")
    if ver not in (1, 2):
        raise ValueError(f"Unsupported proto version: {ver}")
    if crc32_u32(buf[:28]) != crc:
        raise ValueError("Header CRC32 mismatch")
    return {
        "page_size": page_size,
        "spare_size": spare_size,
        "pages_per_block": ppb,
        "total_blocks": total_blocks,
        "total_pages": total_pages,
        "mfr_id": mfr,
        "dev_id": dev,
        "page_addr_bits": page_addr_bits,
        "flags": flags,
        "total_bytes": total_bytes,
        "proto_version": ver,
    }


def frame_stream(raw: bytes, page_size: int) -> bytes:
    """Wrap raw pages as [page_data][4B LE CRC32]."""
    out = bytearray()
    for off in range(0, len(raw), page_size):
        page = raw[off : off + page_size]
        out.extend(page)
        out.extend(struct.pack("<I", crc32_u32(page)))
    return bytes(out)


def verify_framed_stream(stream: bytes, page_size: int, total_pages: int) -> tuple[bytes, list[int]]:
    """Decode proto v2 framed pages, preserving bad pages in place."""
    frame_size = page_size + 4
    expected_len = total_pages * frame_size
    if len(stream) < expected_len:
        raise ValueError(f"Truncated stream: expected {expected_len} bytes, got {len(stream)}")
    raw = bytearray()
    bad_pages: list[int] = []
    for p in range(total_pages):
        base = p * frame_size
        page = stream[base : base + page_size]
        (got_crc,) = struct.unpack_from("<I", stream, base + page_size)
        if crc32_u32(page) != got_crc:
            bad_pages.append(p)
        # Always keep the page bytes to preserve offsets and assist majority voting.
        raw.extend(page)
    return bytes(raw), bad_pages


def choose_page_sources(total_pages: int, badpages_sets: list[set[int]]) -> list[int | None]:
    """Per page, pick the first dump index whose CRC passed, or None if all failed."""
    return [
        next((i for i, bad in enumerate(badpages_sets) if p not in bad), None)
        for p in range(total_pages)
    ]


def majority_bytes(variants: list[bytes]) -> bytes:
    """Byte-wise majority vote across equal-length byte sequences (first variant wins ties)."""
    n = len(variants[0])
    out = bytearray(n)
    for i in range(n):
        col = [v[i] for v in variants]
        counts = Counter(col)
        top = max(counts.values())
        out[i] = next(b for b in col if counts[b] == top)
    return bytes(out)


def repair_dumps(
    dumps: list[bytes],
    badpages_sets: list[set[int]],
    page_size: int,
    total_pages: int,
) -> tuple[bytes, int, int]:
    """Build a repaired image from multiple dumps using CRC verdicts + majority fallback."""
    sources = choose_page_sources(total_pages, badpages_sets)
    out = bytearray()
    taken_good = 0
    majority_used = 0
    for p in range(total_pages):
        lo = p * page_size
        hi = lo + page_size
        src = sources[p]
        if src is not None:
            # Prefer a CRC-passing copy verbatim over blind byte voting.
            out.extend(dumps[src][lo:hi])
            taken_good += 1
        else:
            out.extend(majority_bytes([d[lo:hi] for d in dumps]))
            majority_used += 1
    return bytes(out), taken_good, majority_used

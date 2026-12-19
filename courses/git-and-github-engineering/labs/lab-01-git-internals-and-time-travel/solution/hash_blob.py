#!/usr/bin/env python3
"""Solution: Compute a Git blob SHA-1 hash from raw file bytes."""

import hashlib
import pathlib
import sys


def git_blob_hash(data: bytes) -> str:
    header = f"blob {len(data)}\0".encode("utf-8")
    return hashlib.sha1(header + data).hexdigest()


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print(f"Usage: {sys.argv[0]} <file_path>", file=sys.stderr)
        sys.exit(2)
    raw = pathlib.Path(sys.argv[1]).read_bytes()
    print(git_blob_hash(raw))

#!/usr/bin/env python3
"""Starter: Compute a Git blob SHA-1 hash from raw file bytes."""

import hashlib
import pathlib
import sys


def git_blob_hash(data: bytes) -> str:
    # TODO: Build the Git blob header: "blob <byte_length>\0" encoded as UTF-8,
    # concatenate it with `data`, and return the SHA-1 hex digest.
    raise NotImplementedError("Implement git_blob_hash() in starter/hash_blob.py")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print(f"Usage: {sys.argv[0]} <file_path>", file=sys.stderr)
        sys.exit(2)
    raw = pathlib.Path(sys.argv[1]).read_bytes()
    print(git_blob_hash(raw))

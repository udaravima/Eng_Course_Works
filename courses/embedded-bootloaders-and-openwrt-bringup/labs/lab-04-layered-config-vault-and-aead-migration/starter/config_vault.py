"""Lab 04 Starter: Layered Embedded Config Vault & AEAD Export Migration.

Complete the 6 TODO functions using ONLY the Python 3 standard library plus the
provided `aes256_stdlib` helpers. Run `python3 test_lab.py` to check progress.
"""

from __future__ import annotations

import base64
import hashlib
import os
import re
import struct
import zlib
from dataclasses import dataclass

from aes256_stdlib import (
    aes256_cbc_decrypt,
    aes256_cbc_encrypt,
    aes256_gcm_decrypt,
    aes256_gcm_encrypt,
)

MAGIC_FLASH_DB = 0x00124124
MAGIC_EXPORT = 0x00123123
FW_MAGIC_AEAD = 0xFFFFFFFE
DEFAULT_DB_VER = 0x20240401

# Fictional 32-byte static AAD for the lab MiniONT-2024 AEAD export format
EXPORT_AAD = b"MINIONT-2024-CONFIG-AEAD-AAD-V01"

FACTORY_KEY_ORDER = (
    "EXT_WEB_PWD",
    "EXT_SSID1_PWD",
    "EXT_MD5_VAR",
    "EXT_SHA256_VAR",
    "EXT_RANDOM_VAR",
)


@dataclass(frozen=True)
class DeviceIdentity:
    serial_hex: str        # 8 lowercase hex chars, e.g. "a1b2c3d4"
    prog_date: str         # 6 ASCII digits, e.g. "240115"
    model_name: str        # e.g. "MiniONT-2024"
    operator_id: str       # e.g. "LABISP"
    static_fw_key: str     # Fictional firmware key from sec.key
    factory_kv: dict[str, bytes]


def compute_factory_hash(
    factory_kv: dict[str, bytes],
    key_order: tuple[str, ...] = FACTORY_KEY_ORDER,
) -> str:
    """TODO 1: Hash present factory KV values (1 <= len <= 63) in `key_order`
    with SHA-256 and return the Base64-encoded 44-character ASCII digest.
    """
    raise NotImplementedError("TODO 1: implement compute_factory_hash")


def derive_device_key(src0: str, src1: str, src4: str, purpose_label: str) -> bytes:
    """TODO 2: Concatenate `src0 + src1 + src4`, run PBKDF2-HMAC-SHA256 with
    `salt=purpose_label.encode('ascii')`, `iterations=100`, `dklen=64`,
    Base64-encode the result, and return the first 64 ASCII bytes.
    """
    raise NotImplementedError("TODO 2: implement derive_device_key")


def encrypt_field_value(plaintext: str, key11: bytes, salt8: bytes | None = None) -> str:
    """TODO 3a: Encrypt a single sensitive XML attribute value for flash storage.
    Format: Base64(b'\\xff' + salt8 + AES-256-CBC(plaintext.encode('utf-8') + b'\\x00'))
    where `dk = PBKDF2-HMAC-SHA256(key11, salt8, iterations=10, dklen=48)`
    (`key = dk[:32]`, `iv = dk[32:48]`).
    """
    raise NotImplementedError("TODO 3a: implement encrypt_field_value")


def decrypt_field_value(encoded_b64: str, key11: bytes) -> str:
    """TODO 3b: Reverse `encrypt_field_value`, validating leading `0xff` byte
    and stripping any trailing NUL (`\\x00`) bytes before UTF-8 decoding.
    """
    raise NotImplementedError("TODO 3b: implement decrypt_field_value")


def _transform_ckn_fields(xml_text: str, fn) -> str:
    """Helper: apply `fn(val_str)` to every non-empty `v="..."` on tags with `ckn="key3"`."""
    def _repl(match: re.Match[str]) -> str:
        tag = match.group(0)
        mv = re.search(r'(\bv=")([^"]*)(")', tag)
        if not mv or not mv.group(2):
            return tag
        new_val = fn(mv.group(2))
        return tag[: mv.start(2)] + new_val + tag[mv.end(2) :]

    return re.sub(r'<[^>]*ckn="key3"[^>]*>', _repl, xml_text)


def pack_flash_db(xml_plain: str, identity: DeviceIdentity, salt8: bytes | None = None) -> bytes:
    """TODO 4a: Build Format 1 (`MAGIC_FLASH_DB = 0x00124124`) flash config blob.
    1. Derive `src4`, `key10` (outer), and `key11` (inner).
    2. Encrypt every non-empty `ckn="key3"` attribute in `xml_plain` using `key11`.
    3. Encode to UTF-8 + trailing NUL (`b'\\x00'`), record `usz = len(raw_xml)`,
       compress with `zlib.compress(raw_xml)`.
    4. Encrypt compressed bytes with `0xff || salt8 || AES-256-CBC` using `key10`
       (`PBKDF2-HMAC-SHA256`, `iter=10`, `dklen=48`).
    5. Pack 20-byte LE header `<5I` (`MAGIC_FLASH_DB, dsz, crc32, usz, DEFAULT_DB_VER`) + payload.
    """
    raise NotImplementedError("TODO 4a: implement pack_flash_db")


def unpack_flash_db(blob: bytes, identity: DeviceIdentity) -> tuple[str, str]:
    """TODO 4b: Unpack Format 1 (`MAGIC_FLASH_DB`) blob.
    Verify magic and IEEE CRC32, decrypt outer CBC with `key10`, decompress `zlib`
    (checking `len(raw_xml) == usz`), and return `(xml_with_encrypted_ckn, xml_with_plain_ckn)`
    after decrypting all `ckn="key3"` fields with `key11` and stripping trailing NULs.
    """
    raise NotImplementedError("TODO 4b: implement unpack_flash_db")


def derive_export_kmat(identity: DeviceIdentity) -> bytes:
    """TODO 5: Compute the 64-byte raw SHA-512 key material for Format 2 AEAD export:
    `SHA-512(serial_hex.upper() + static_fw_key + operator_id + model_name)`.
    """
    raise NotImplementedError("TODO 5: implement derive_export_kmat")


def pack_aead_export(
    xml_plain: str,
    identity: DeviceIdentity,
    salt4: bytes | None = None,
    aad: bytes = EXPORT_AAD,
) -> bytes:
    """TODO 6a: Build Format 2 (`MAGIC_EXPORT = 0x00123123`, `FW_MAGIC_AEAD = 0xfffffffe`).
    1. Keep inner `ckn` fields in plaintext; encode UTF-8 + trailing NUL, record `usz`.
    2. Compress with `zlib.compress`.
    3. Derive `dk = PBKDF2-HMAC-SHA256(derive_export_kmat(identity), salt4, iter=10, dklen=44)`
       -> `key = dk[:32]`, `nonce12 = dk[32:44]`.
    4. Encrypt with `aes256_gcm_encrypt(key, nonce12, compressed, aad)` -> `(ct, tag16)`.
    5. `payload = salt4 + tag16 + ct`; wrap with `<5I` header
       `(MAGIC_EXPORT, len(payload), crc32(payload), usz, FW_MAGIC_AEAD)`.
    """
    raise NotImplementedError("TODO 6a: implement pack_aead_export")


def unpack_aead_export(blob: bytes, identity: DeviceIdentity, aad: bytes = EXPORT_AAD) -> str:
    """TODO 6b: Unpack and authenticate Format 2 (`MAGIC_EXPORT`, `FW_MAGIC_AEAD`).
    Verify magic, `fw_magic`, IEEE CRC32, AES-256-GCM tag (`aad`), and `usz`.
    Return the decrypted XML string (trailing NUL stripped).
    """
    raise NotImplementedError("TODO 6b: implement unpack_aead_export")

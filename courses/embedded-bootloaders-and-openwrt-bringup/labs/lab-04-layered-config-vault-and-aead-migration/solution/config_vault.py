"""Lab 04 Solution: Layered Embedded Config Vault & AEAD Export Migration."""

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
    serial_hex: str
    prog_date: str
    model_name: str
    operator_id: str
    static_fw_key: str
    factory_kv: dict[str, bytes]


def compute_factory_hash(
    factory_kv: dict[str, bytes],
    key_order: tuple[str, ...] = FACTORY_KEY_ORDER,
) -> str:
    """Hash present factory KV values (1 <= len <= 63) with SHA-256 -> Base64."""
    h = hashlib.sha256()
    for k in key_order:
        val = factory_kv.get(k)
        # Mirrors sec_extfs genSecHashFile length guard: 1..63 bytes
        if val and 1 <= len(val) <= 63:
            h.update(val)
    return base64.b64encode(h.digest()).decode("ascii")


def derive_device_key(src0: str, src1: str, src4: str, purpose_label: str) -> bytes:
    """Derive a 64-byte ASCII purpose key (e.g., key10 or key11) from device sources."""
    concat = f"{src0}{src1}{src4}".encode("ascii")
    dk = hashlib.pbkdf2_hmac("sha256", concat, purpose_label.encode("ascii"), 100, dklen=64)
    return base64.b64encode(dk)[:64]


def encrypt_field_value(plaintext: str, key11: bytes, salt8: bytes | None = None) -> str:
    """Encrypt one sensitive XML attribute value using 0xff + salt8 + AES-256-CBC."""
    salt = os.urandom(8) if salt8 is None else salt8
    if len(salt) != 8:
        raise ValueError("salt8 must be exactly 8 bytes")
    dk = hashlib.pbkdf2_hmac("sha256", key11, salt, 10, dklen=48)
    # Include trailing NUL to match C string encryption semantics
    ct = aes256_cbc_encrypt(dk[:32], dk[32:48], plaintext.encode("utf-8") + b"\x00")
    return base64.b64encode(b"\xff" + salt + ct).decode("ascii")


def decrypt_field_value(encoded_b64: str, key11: bytes) -> str:
    """Decrypt a Base64-encoded 0xff + salt8 + AES-256-CBC attribute value."""
    raw = base64.b64decode(encoded_b64, validate=True)
    if len(raw) < 25 or raw[0] != 0xFF:
        raise ValueError("Invalid inner field ciphertext framing (expected 0xff marker)")
    salt, ct = raw[1:9], raw[9:]
    dk = hashlib.pbkdf2_hmac("sha256", key11, salt, 10, dklen=48)
    pt = aes256_cbc_decrypt(dk[:32], dk[32:48], ct)
    return pt.rstrip(b"\x00").decode("utf-8")


def _transform_ckn_fields(xml_text: str, fn) -> str:
    def _repl(match: re.Match[str]) -> str:
        tag = match.group(0)
        mv = re.search(r'(\bv=")([^"]*)(")', tag)
        if not mv or not mv.group(2):
            return tag
        new_val = fn(mv.group(2))
        return tag[: mv.start(2)] + new_val + tag[mv.end(2) :]

    return re.sub(r'<[^>]*ckn="key3"[^>]*>', _repl, xml_text)


def pack_flash_db(xml_plain: str, identity: DeviceIdentity, salt8: bytes | None = None) -> bytes:
    """Pack Format 1 (0x00124124): inner key11 fields + zlib + outer key10 CBC."""
    src4 = compute_factory_hash(identity.factory_kv)
    key10 = derive_device_key(identity.serial_hex, identity.prog_date, src4, "key10")
    key11 = derive_device_key(identity.serial_hex, identity.prog_date, src4, "key11")

    # Inner layer: legacy attribute ckn="key3" is encrypted with per-device key11
    xml_enc_inner = _transform_ckn_fields(xml_plain, lambda v: encrypt_field_value(v, key11))
    raw_xml = xml_enc_inner.encode("utf-8") + b"\x00"
    usz = len(raw_xml)
    compressed = zlib.compress(raw_xml)

    salt = os.urandom(8) if salt8 is None else salt8
    if len(salt) != 8:
        raise ValueError("salt8 must be exactly 8 bytes")
    dk = hashlib.pbkdf2_hmac("sha256", key10, salt, 10, dklen=48)
    ct = aes256_cbc_encrypt(dk[:32], dk[32:48], compressed)
    payload = b"\xff" + salt + ct
    crc = zlib.crc32(payload) & 0xFFFFFFFF
    header = struct.pack("<5I", MAGIC_FLASH_DB, len(payload), crc, usz, DEFAULT_DB_VER)
    return header + payload


def unpack_flash_db(blob: bytes, identity: DeviceIdentity) -> tuple[str, str]:
    """Unpack Format 1 (0x00124124) -> (xml_with_encrypted_ckn, xml_with_plain_ckn)."""
    if len(blob) < 20:
        raise ValueError("Blob shorter than 20-byte header")
    magic, dsz, crc, usz, _ver = struct.unpack_from("<5I", blob, 0)
    if magic != MAGIC_FLASH_DB:
        raise ValueError(f"Unexpected magic 0x{magic:08x}, expected 0x{MAGIC_FLASH_DB:08x}")
    payload = blob[20 : 20 + dsz]
    if len(payload) != dsz:
        raise ValueError("Truncated flash DB payload")
    if (zlib.crc32(payload) & 0xFFFFFFFF) != crc:
        raise ValueError("Flash DB header CRC32 mismatch")
    if payload[0] != 0xFF:
        raise ValueError("Missing 0xff salt marker on outer payload")

    src4 = compute_factory_hash(identity.factory_kv)
    key10 = derive_device_key(identity.serial_hex, identity.prog_date, src4, "key10")
    key11 = derive_device_key(identity.serial_hex, identity.prog_date, src4, "key11")

    salt, ct = payload[1:9], payload[9:]
    dk = hashlib.pbkdf2_hmac("sha256", key10, salt, 10, dklen=48)
    compressed = aes256_cbc_decrypt(dk[:32], dk[32:48], ct)
    raw_xml = zlib.decompress(compressed)
    if len(raw_xml) != usz:
        raise ValueError(f"Uncompressed size mismatch: got {len(raw_xml)}, expected {usz}")

    xml_enc_inner = raw_xml.rstrip(b"\x00").decode("utf-8")
    xml_plain = _transform_ckn_fields(xml_enc_inner, lambda v: decrypt_field_value(v, key11))
    return xml_enc_inner, xml_plain


def derive_export_kmat(identity: DeviceIdentity) -> bytes:
    """Compute 64-byte raw SHA-512 per-device key material for AEAD export."""
    material = (
        identity.serial_hex.upper()
        + identity.static_fw_key
        + identity.operator_id
        + identity.model_name
    ).encode("ascii")
    return hashlib.sha512(material).digest()


def pack_aead_export(
    xml_plain: str,
    identity: DeviceIdentity,
    salt4: bytes | None = None,
    aad: bytes = EXPORT_AAD,
) -> bytes:
    """Pack Format 2 (0x00123123, fw_magic=0xfffffffe): plaintext XML + zlib + AES-256-GCM."""
    raw_xml = xml_plain.encode("utf-8") + b"\x00"
    usz = len(raw_xml)
    compressed = zlib.compress(raw_xml)

    salt = os.urandom(4) if salt4 is None else salt4
    if len(salt) != 4:
        raise ValueError("salt4 must be exactly 4 bytes")
    kmat = derive_export_kmat(identity)
    dk = hashlib.pbkdf2_hmac("sha256", kmat, salt, 10, dklen=44)
    ct, tag16 = aes256_gcm_encrypt(dk[:32], dk[32:44], compressed, aad)
    payload = salt + tag16 + ct
    crc = zlib.crc32(payload) & 0xFFFFFFFF
    header = struct.pack("<5I", MAGIC_EXPORT, len(payload), crc, usz, FW_MAGIC_AEAD)
    return header + payload


def unpack_aead_export(blob: bytes, identity: DeviceIdentity, aad: bytes = EXPORT_AAD) -> str:
    """Unpack and verify Format 2 (0x00123123, fw_magic=0xfffffffe) AEAD export."""
    if len(blob) < 40:
        raise ValueError("Export blob too short")
    magic, dsz, crc, usz, fw_magic = struct.unpack_from("<5I", blob, 0)
    if magic != MAGIC_EXPORT or fw_magic != FW_MAGIC_AEAD:
        raise ValueError(f"Unsupported export header magic=0x{magic:08x} fw_magic=0x{fw_magic:08x}")
    payload = blob[20 : 20 + dsz]
    if len(payload) != dsz or (zlib.crc32(payload) & 0xFFFFFFFF) != crc:
        raise ValueError("Export payload length or CRC32 mismatch")

    salt4, tag16, ct = payload[0:4], payload[4:20], payload[20:]
    kmat = derive_export_kmat(identity)
    dk = hashlib.pbkdf2_hmac("sha256", kmat, salt4, 10, dklen=44)
    # Authentication tag is verified BEFORE decompression runs
    compressed = aes256_gcm_decrypt(dk[:32], dk[32:44], ct, tag16, aad)
    raw_xml = zlib.decompress(compressed)
    if len(raw_xml) != usz:
        raise ValueError(f"Uncompressed size mismatch: got {len(raw_xml)}, expected {usz}")
    return raw_xml.rstrip(b"\x00").decode("utf-8")

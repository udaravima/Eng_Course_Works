"""Automated checkpoint & tamper test suite for Lab 04."""

from __future__ import annotations

import struct
import zlib

from aes256_stdlib import (
    aes256_cbc_decrypt,
    aes256_cbc_encrypt,
    aes256_gcm_decrypt,
    aes256_gcm_encrypt,
)
from config_vault import (
    EXPORT_AAD,
    FW_MAGIC_AEAD,
    MAGIC_EXPORT,
    MAGIC_FLASH_DB,
    DeviceIdentity,
    compute_factory_hash,
    decrypt_field_value,
    derive_device_key,
    derive_export_kmat,
    encrypt_field_value,
    pack_aead_export,
    pack_flash_db,
    unpack_aead_export,
    unpack_flash_db,
)

SAMPLE_ID = DeviceIdentity(
    serial_hex="a1b2c3d4",
    prog_date="240115",
    model_name="MiniONT-2024",
    operator_id="LABISP",
    static_fw_key="FICTIONAL-STATIC-FW-KEY-FOR-LAB-ONLY-0123456789ABCDEF",
    factory_kv={
        "EXT_OPID": b"LABISP",
        "EXT_MD5_VAR": b"ExampleFactoryVarMd5Value000000000000000000=",
        "EXT_SHA256_VAR": b"ExampleFactoryVarSha256Value000000000000000=",
        "EXT_RANDOM_VAR": b"ExampleFactoryVarRandomValue000000000000000=",
        "EXT_OVERSIZED": b"X" * 80,  # >= 64 bytes -> must be ignored
    },
)

SAMPLE_XML = (
    '<?xml version="1.0"?>\n'
    '<InternetGatewayDevice>\n'
    '  <WANPPPConnection>\n'
    '    <Username v="student@example.com"/>\n'
    '    <Password v="LabPPPoE-Pass-01" ckn="key3"/>\n'
    '    <EmptySecret v="" ckn="key3"/>\n'
    '  </WANPPPConnection>\n'
    '  <WLANConfiguration>\n'
    '    <SSID v="LabNet-5G"/>\n'
    '    <PreSharedKey v="LabWifiSecret-2024" ckn="key3"/>\n'
    '  </WLANConfiguration>\n'
    '</InternetGatewayDevice>\n'
)


def test_nist_crypto_primitives() -> None:
    # NIST SP 800-38D Test Case 15 (AES-256-GCM, 96-bit IV, 0-byte AAD)
    key = bytes.fromhex("0000000000000000000000000000000000000000000000000000000000000000")
    iv = bytes.fromhex("000000000000000000000000")
    pt = bytes.fromhex("00000000000000000000000000000000")
    ct, tag = aes256_gcm_encrypt(key, iv, pt, b"")
    assert ct.hex() == "cea7403d4d606b6e074ec5d3baf39d18", f"GCM CT mismatch: {ct.hex()}"
    assert tag.hex() == "d0d1c8a799996bf0265b98b5d48ab919", f"GCM tag mismatch: {tag.hex()}"
    assert aes256_gcm_decrypt(key, iv, ct, tag, b"") == pt

    # AES-256-CBC round-trip
    cbc_ct = aes256_cbc_encrypt(key, b"\x11" * 16, b"hello embedded world")
    assert aes256_cbc_decrypt(key, b"\x11" * 16, cbc_ct) == b"hello embedded world"
    print("[PASS] 1. NIST AES-256-GCM & AES-256-CBC primitives")


def test_key_hierarchy() -> None:
    src4 = compute_factory_hash(SAMPLE_ID.factory_kv)
    assert len(src4) == 44 and src4.endswith("=")
    k10 = derive_device_key(SAMPLE_ID.serial_hex, SAMPLE_ID.prog_date, src4, "key10")
    k11 = derive_device_key(SAMPLE_ID.serial_hex, SAMPLE_ID.prog_date, src4, "key11")
    assert len(k10) == 64 and len(k11) == 64
    assert k10 != k11, "Domain separation failed: key10 must differ from key11"
    print("[PASS] 2. Per-device key hierarchy (src4 + key10/key11 domain separation)")


def test_inner_field_encryption() -> None:
    src4 = compute_factory_hash(SAMPLE_ID.factory_kv)
    k11 = derive_device_key(SAMPLE_ID.serial_hex, SAMPLE_ID.prog_date, src4, "key11")
    enc = encrypt_field_value("LabPPPoE-Pass-01", k11, salt8=b"12345678")
    assert "LabPPPoE-Pass-01" not in enc
    dec = decrypt_field_value(enc, k11)
    assert dec == "LabPPPoE-Pass-01"
    print("[PASS] 3. Inner ckn='key3' field encryption/decryption with key11")


def test_flash_db_roundtrip() -> None:
    blob = pack_flash_db(SAMPLE_XML, SAMPLE_ID, salt8=b"ABCDEFGH")
    magic, dsz, crc, usz, ver = struct.unpack_from("<5I", blob, 0)
    assert magic == MAGIC_FLASH_DB
    assert dsz == len(blob) - 20
    assert (zlib.crc32(blob[20:]) & 0xFFFFFFFF) == crc
    assert blob[20] == 0xFF

    raw_xml, plain_xml = unpack_flash_db(blob, SAMPLE_ID)
    assert "LabPPPoE-Pass-01" not in raw_xml, "Flash DB must encrypt inner ckn fields!"
    assert "LabWifiSecret-2024" not in raw_xml
    assert plain_xml == SAMPLE_XML
    print("[PASS] 4. Format 1 Flash DB (0x00124124) pack/unpack + inner key11 decrypt")


def test_aead_export_roundtrip() -> None:
    kmat = derive_export_kmat(SAMPLE_ID)
    assert len(kmat) == 64
    blob = pack_aead_export(SAMPLE_XML, SAMPLE_ID, salt4=b"\x10\x20\x30\x40")
    magic, dsz, crc, usz, fw_magic = struct.unpack_from("<5I", blob, 0)
    assert magic == MAGIC_EXPORT
    assert fw_magic == FW_MAGIC_AEAD
    assert dsz == len(blob) - 20
    assert (zlib.crc32(blob[20:]) & 0xFFFFFFFF) == crc

    recovered = unpack_aead_export(blob, SAMPLE_ID)
    assert recovered == SAMPLE_XML
    print("[PASS] 5. Format 2 AEAD Web-UI Export (0x00123123 / 0xfffffffe) pack/unpack")


def test_tamper_cbc_vs_gcm() -> None:
    # Flip 1 bit in Format 1 (CBC) ciphertext and recompute unkeyed CRC32
    flash_blob = bytearray(pack_flash_db(SAMPLE_XML, SAMPLE_ID, salt8=b"SALT0001"))
    flash_blob[20 + 9 + 4] ^= 0x01  # flip 1 bit in first CBC block
    new_crc = zlib.crc32(flash_blob[20:]) & 0xFFFFFFFF
    struct.pack_into("<I", flash_blob, 8, new_crc)
    # Header CRC32 is completely fooled!
    assert (zlib.crc32(flash_blob[20:]) & 0xFFFFFFFF) == struct.unpack_from("<I", flash_blob, 8)[0]

    # Flip 1 bit in Format 2 (AES-256-GCM) ciphertext and recompute CRC32
    aead_blob = bytearray(pack_aead_export(SAMPLE_XML, SAMPLE_ID, salt4=b"S401"))
    aead_blob[20 + 20 + 4] ^= 0x01
    new_crc2 = zlib.crc32(aead_blob[20:]) & 0xFFFFFFFF
    struct.pack_into("<I", aead_blob, 8, new_crc2)
    try:
        unpack_aead_export(bytes(aead_blob), SAMPLE_ID)
        raise AssertionError("AES-GCM MUST reject 1-bit ciphertext tamper!")
    except ValueError as exc:
        assert "tag" in str(exc).lower()

    # Also prove AAD mismatch is rejected even when ciphertext + CRC32 are untouched
    clean_aead = pack_aead_export(SAMPLE_XML, SAMPLE_ID, salt4=b"S402")
    try:
        unpack_aead_export(clean_aead, SAMPLE_ID, aad=EXPORT_AAD[:-1] + b"X")
        raise AssertionError("AES-GCM MUST reject wrong AAD!")
    except ValueError as exc:
        assert "tag" in str(exc).lower()

    print("[PASS] 6. Break-It-On-Purpose: CRC32 fooled on CBC, GCM rejects 1-bit tamper & wrong AAD")


def test_wrong_device_identity_rejected() -> None:
    blob = pack_aead_export(SAMPLE_XML, SAMPLE_ID, salt4=b"S403")
    other_dev = DeviceIdentity(
        serial_hex="deadbeef",
        prog_date=SAMPLE_ID.prog_date,
        model_name=SAMPLE_ID.model_name,
        operator_id=SAMPLE_ID.operator_id,
        static_fw_key=SAMPLE_ID.static_fw_key,
        factory_kv=SAMPLE_ID.factory_kv,
    )
    try:
        unpack_aead_export(blob, other_dev)
        raise AssertionError("Different device serial must NOT decrypt export!")
    except ValueError:
        pass
    print("[PASS] 7. Cross-device transplant rejected (per-device key binding)")


def main() -> None:
    test_nist_crypto_primitives()
    test_key_hierarchy()
    test_inner_field_encryption()
    test_flash_db_roundtrip()
    test_aead_export_roundtrip()
    test_tamper_cbc_vs_gcm()
    test_wrong_device_identity_rejected()
    print("\nALL CHECKPOINTS PASSED!")


if __name__ == "__main__":
    main()

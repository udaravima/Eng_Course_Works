"""Pure Python 3 standard-library AES-256-CBC and AES-256-GCM primitives.

Educational, zero-dependency implementation verified against NIST SP 800-38A
and NIST SP 800-38D test vectors. Not intended for constant-time production
cryptography (use OpenSSL / cryptography in production systems).
"""

from __future__ import annotations

import hmac
import struct

# Rijndael S-box and inverse S-box
_SBOX = (
    0x63, 0x7C, 0x77, 0x7B, 0xF2, 0x6B, 0x6F, 0xC5, 0x30, 0x01, 0x67, 0x2B, 0xFE, 0xD7, 0xAB, 0x76,
    0xCA, 0x82, 0xC9, 0x7D, 0xFA, 0x59, 0x47, 0xF0, 0xAD, 0xD4, 0xA2, 0xAF, 0x9C, 0xA4, 0x72, 0xC0,
    0xB7, 0xFD, 0x93, 0x26, 0x36, 0x3F, 0xF7, 0xCC, 0x34, 0xA5, 0xE5, 0xF1, 0x71, 0xD8, 0x31, 0x15,
    0x04, 0xC7, 0x23, 0xC3, 0x18, 0x96, 0x05, 0x9A, 0x07, 0x12, 0x80, 0xE2, 0xEB, 0x27, 0xB2, 0x75,
    0x09, 0x83, 0x2C, 0x1A, 0x1B, 0x6E, 0x5A, 0xA0, 0x52, 0x3B, 0xD6, 0xB3, 0x29, 0xE3, 0x2F, 0x84,
    0x53, 0xD1, 0x00, 0xED, 0x20, 0xFC, 0xB1, 0x5B, 0x6A, 0xCB, 0xBE, 0x39, 0x4A, 0x4C, 0x58, 0xCF,
    0xD0, 0xEF, 0xAA, 0xFB, 0x43, 0x4D, 0x33, 0x85, 0x45, 0xF9, 0x02, 0x7F, 0x50, 0x3C, 0x9F, 0xA8,
    0x51, 0xA3, 0x40, 0x8F, 0x92, 0x9D, 0x38, 0xF5, 0xBC, 0xB6, 0xDA, 0x21, 0x10, 0xFF, 0xF3, 0xD2,
    0xCD, 0x0C, 0x13, 0xEC, 0x5F, 0x97, 0x44, 0x17, 0xC4, 0xA7, 0x7E, 0x3D, 0x64, 0x5D, 0x19, 0x73,
    0x60, 0x81, 0x4F, 0xDC, 0x22, 0x2A, 0x90, 0x88, 0x46, 0xEE, 0xB8, 0x14, 0xDE, 0x5E, 0x0B, 0xDB,
    0xE0, 0x32, 0x3A, 0x0A, 0x49, 0x06, 0x24, 0x5C, 0xC2, 0xD3, 0xAC, 0x62, 0x91, 0x95, 0xE4, 0x79,
    0xE7, 0xC8, 0x37, 0x6D, 0x8D, 0xD5, 0x4E, 0xA9, 0x6C, 0x56, 0xF4, 0xEA, 0x65, 0x7A, 0xAE, 0x08,
    0xBA, 0x78, 0x25, 0x2E, 0x1C, 0xA6, 0xB4, 0xC6, 0xE8, 0xDD, 0x74, 0x1F, 0x4B, 0xBD, 0x8B, 0x8A,
    0x70, 0x3E, 0xB5, 0x66, 0x48, 0x03, 0xF6, 0x0E, 0x61, 0x35, 0x57, 0xB9, 0x86, 0xC1, 0x1D, 0x9E,
    0xE1, 0xF8, 0x98, 0x11, 0x69, 0xD9, 0x8E, 0x94, 0x9B, 0x1E, 0x87, 0xE9, 0xCE, 0x55, 0x28, 0xDF,
    0x8C, 0xA1, 0x89, 0x0D, 0xBF, 0xE6, 0x42, 0x68, 0x41, 0x99, 0x2D, 0x0F, 0xB0, 0x54, 0xBB, 0x16,
)

_INV_SBOX = tuple(_SBOX.index(i) for i in range(256))
_RCON = (0x01, 0x02, 0x04, 0x08, 0x10, 0x20, 0x40, 0x80)


def _xtime(a: int) -> int:
    return ((a << 1) ^ 0x1B) & 0xFF if (a & 0x80) else (a << 1)


def _gmul(a: int, b: int) -> int:
    p = 0
    for _ in range(8):
        if b & 1:
            p ^= a
        a = _xtime(a)
        b >>= 1
    return p


def _expand_key_256(key: bytes) -> list[list[int]]:
    if len(key) != 32:
        raise ValueError(f"AES-256 requires a 32-byte key, got {len(key)}")
    w = [list(key[i : i + 4]) for i in range(0, 32, 4)]
    for i in range(8, 60):
        t = list(w[i - 1])
        if i % 8 == 0:
            t = [_SBOX[b] for b in t[1:] + t[:1]]
            t[0] ^= _RCON[(i // 8) - 1]
        elif i % 8 == 4:
            t = [_SBOX[b] for b in t]
        w.append([w[i - 8][j] ^ t[j] for j in range(4)])
    return [w[r * 4] + w[r * 4 + 1] + w[r * 4 + 2] + w[r * 4 + 3] for r in range(15)]


def _aes256_encrypt_block(rk: list[list[int]], block: bytes) -> bytes:
    s = [block[i] ^ rk[0][i] for i in range(16)]
    for r in range(1, 15):
        s = [_SBOX[b] for b in s]
        # ShiftRows (column-major state)
        s = [
            s[0], s[5], s[10], s[15],
            s[4], s[9], s[14], s[3],
            s[8], s[13], s[2], s[7],
            s[12], s[1], s[6], s[11],
        ]
        if r < 14:
            out = [0] * 16
            for c in range(0, 16, 4):
                a0, a1, a2, a3 = s[c], s[c + 1], s[c + 2], s[c + 3]
                t = a0 ^ a1 ^ a2 ^ a3
                out[c] = a0 ^ t ^ _xtime(a0 ^ a1)
                out[c + 1] = a1 ^ t ^ _xtime(a1 ^ a2)
                out[c + 2] = a2 ^ t ^ _xtime(a2 ^ a3)
                out[c + 3] = a3 ^ t ^ _xtime(a3 ^ a0)
            s = out
        kr = rk[r]
        s = [s[i] ^ kr[i] for i in range(16)]
    return bytes(s)


def _aes256_decrypt_block(rk: list[list[int]], block: bytes) -> bytes:
    s = [block[i] ^ rk[14][i] for i in range(16)]
    for r in range(13, -1, -1):
        # InvShiftRows
        s = [
            s[0], s[13], s[10], s[7],
            s[4], s[1], s[14], s[11],
            s[8], s[5], s[2], s[15],
            s[12], s[9], s[6], s[3],
        ]
        s = [_INV_SBOX[b] for b in s]
        kr = rk[r]
        s = [s[i] ^ kr[i] for i in range(16)]
        if r > 0:
            out = [0] * 16
            for c in range(0, 16, 4):
                a0, a1, a2, a3 = s[c], s[c + 1], s[c + 2], s[c + 3]
                out[c] = _gmul(a0, 14) ^ _gmul(a1, 11) ^ _gmul(a2, 13) ^ _gmul(a3, 9)
                out[c + 1] = _gmul(a0, 9) ^ _gmul(a1, 14) ^ _gmul(a2, 11) ^ _gmul(a3, 13)
                out[c + 2] = _gmul(a0, 13) ^ _gmul(a1, 9) ^ _gmul(a2, 14) ^ _gmul(a3, 11)
                out[c + 3] = _gmul(a0, 11) ^ _gmul(a1, 13) ^ _gmul(a2, 9) ^ _gmul(a3, 14)
            s = out
    return bytes(s)


def pkcs7_pad(data: bytes, block_size: int = 16) -> bytes:
    pad_len = block_size - (len(data) % block_size)
    return data + bytes([pad_len]) * pad_len


def pkcs7_unpad(data: bytes, block_size: int = 16) -> bytes:
    if not data or (len(data) % block_size) != 0:
        raise ValueError("Invalid padded ciphertext length")
    pad_len = data[-1]
    if pad_len < 1 or pad_len > block_size or data[-pad_len:] != bytes([pad_len]) * pad_len:
        raise ValueError("Invalid PKCS#7 padding")
    return data[:-pad_len]


def aes256_cbc_encrypt(key: bytes, iv: bytes, plaintext: bytes) -> bytes:
    if len(iv) != 16:
        raise ValueError(f"AES-CBC requires a 16-byte IV, got {len(iv)}")
    rk = _expand_key_256(key)
    padded = pkcs7_pad(plaintext, 16)
    out = bytearray()
    prev = iv
    for i in range(0, len(padded), 16):
        xored = bytes(padded[i + j] ^ prev[j] for j in range(16))
        ct = _aes256_encrypt_block(rk, xored)
        out.extend(ct)
        prev = ct
    return bytes(out)


def aes256_cbc_decrypt(key: bytes, iv: bytes, ciphertext: bytes) -> bytes:
    if len(iv) != 16:
        raise ValueError(f"AES-CBC requires a 16-byte IV, got {len(iv)}")
    if not ciphertext or (len(ciphertext) % 16) != 0:
        raise ValueError("AES-CBC ciphertext must be a non-empty multiple of 16 bytes")
    rk = _expand_key_256(key)
    out = bytearray()
    prev = iv
    for i in range(0, len(ciphertext), 16):
        blk = ciphertext[i : i + 16]
        dec = _aes256_decrypt_block(rk, blk)
        out.extend(dec[j] ^ prev[j] for j in range(16))
        prev = blk
    return pkcs7_unpad(bytes(out), 16)


def _gf128_mul(x: int, y: int) -> int:
    """Multiply two 128-bit elements in GF(2^128) per NIST SP 800-38D §6.3."""
    z = 0
    v = y
    for i in range(128):
        if (x >> (127 - i)) & 1:
            z ^= v
        lsb = v & 1
        v >>= 1
        if lsb:
            v ^= 0xE1000000000000000000000000000000
    return z


def _ghash(h_int: int, aad: bytes, ciphertext: bytes) -> bytes:
    y = 0
    for buf in (aad, ciphertext):
        pad_len = (-len(buf)) % 16
        padded = buf + (b"\x00" * pad_len)
        for i in range(0, len(padded), 16):
            blk = int.from_bytes(padded[i : i + 16], "big")
            y = _gf128_mul(y ^ blk, h_int)
    len_blk = ((len(aad) * 8) << 64) | (len(ciphertext) * 8)
    y = _gf128_mul(y ^ len_blk, h_int)
    return y.to_bytes(16, "big")


def _gcm_ctr(rk: list[list[int]], nonce12: bytes, data: bytes) -> bytes:
    out = bytearray()
    counter = 2  # J0 uses counter=1; payload CTR starts at 2
    for i in range(0, len(data), 16):
        cb = nonce12 + struct.pack(">I", counter & 0xFFFFFFFF)
        ks = _aes256_encrypt_block(rk, cb)
        chunk = data[i : i + 16]
        out.extend(chunk[j] ^ ks[j] for j in range(len(chunk)))
        counter += 1
    return bytes(out)


def aes256_gcm_encrypt(key: bytes, nonce12: bytes, plaintext: bytes, aad: bytes = b"") -> tuple[bytes, bytes]:
    if len(nonce12) != 12:
        raise ValueError(f"AES-GCM requires a 12-byte nonce, got {len(nonce12)}")
    rk = _expand_key_256(key)
    h_int = int.from_bytes(_aes256_encrypt_block(rk, b"\x00" * 16), "big")
    j0 = nonce12 + b"\x00\x00\x00\x01"
    s0 = _aes256_encrypt_block(rk, j0)
    ciphertext = _gcm_ctr(rk, nonce12, plaintext)
    gh = _ghash(h_int, aad, ciphertext)
    tag = bytes(gh[i] ^ s0[i] for i in range(16))
    return ciphertext, tag


def aes256_gcm_decrypt(
    key: bytes, nonce12: bytes, ciphertext: bytes, tag16: bytes, aad: bytes = b""
) -> bytes:
    if len(nonce12) != 12:
        raise ValueError(f"AES-GCM requires a 12-byte nonce, got {len(nonce12)}")
    if len(tag16) != 16:
        raise ValueError(f"AES-GCM requires a 16-byte tag, got {len(tag16)}")
    rk = _expand_key_256(key)
    h_int = int.from_bytes(_aes256_encrypt_block(rk, b"\x00" * 16), "big")
    j0 = nonce12 + b"\x00\x00\x00\x01"
    s0 = _aes256_encrypt_block(rk, j0)
    gh = _ghash(h_int, aad, ciphertext)
    expected_tag = bytes(gh[i] ^ s0[i] for i in range(16))
    if not hmac.compare_digest(expected_tag, tag16):
        raise ValueError("GCM authentication tag mismatch")
    return _gcm_ctr(rk, nonce12, ciphertext)

# Lab 04 — Layered Config Vault & AEAD Migration

> **Companion Module:** [Module 04 — Embedded Configuration Cryptography & Key Hierarchies](../../modules/04-embedded-config-cryptography-and-key-hierarchies/lesson.md)
> **Companion Case Study:** [CS-07 — Two-Bank Firmware Drift & Three-Layer Config Crypto](../../case-studies/cs-07-two-bank-firmware-drift-and-three-layer-config-crypto.md)
> **Estimated Time:** 45–60 minutes · **Dependencies:** Python 3.10+ standard library only (zero `pip` installs)

---

## Goal

Build the two-format configuration vault used by a modern embedded gateway (`MiniONT-2024`):
1. **Per-device key derivation** (`derive_device_key`) using `PBKDF2-HMAC-SHA256` + Base64 truncation to separate `key10` (outer flash DB) and `key11` (inner secret XML fields).
2. **Format 1 — Live Flash DB (`0x00124124`)**: encrypts every sensitive field marked `ckn="key3"` using **`key11`** (legacy label drift!), compresses the XML with `zlib`, wraps it in `0xff || salt[8] || AES-256-CBC`, and prepends a 20-byte Little-Endian header with `CRC32`.
3. **Format 2 — Portable AEAD Export (`0x00123123`, `fw_magic = 0xfffffffe`)**: decrypts inner secret fields back to plaintext, compresses with `zlib`, derives `(key, nonce)` from a `SHA-512` per-device key material + `salt4`, and protects the payload with **AES-256-GCM + 32-byte AAD**.
4. **Tamper Comparison ("Break It on Purpose")**: prove experimentally that a 1-bit ciphertext flip + recomputed `CRC32` slips past Format 1's header check, while Format 2's AES-GCM authentication tag rejects **any** 1-bit flip immediately.

---

## Files

- `starter/aes256_stdlib.py` — Provided NIST-verified pure-Python AES-256-CBC and AES-256-GCM primitives (no edits needed).
- `starter/config_vault.py` — Your workspace with 6 focused `TODO` functions.
- `starter/test_lab.py` — Automated checkpoint & tamper test suite.
- `solution/` — Complete verified reference implementation.

---

## Step-by-Step Instructions & Checkpoints

### Checkpoint 1 — Verify the Provided Crypto Primitives (5 min)
Run the starter test suite first to confirm Python 3 works and see which `TODO`s are pending:

```bash
python3 starter/test_lab.py
```

The NIST AES-256-CBC and AES-256-GCM self-test should pass immediately, and the vault tests should report `NotImplementedError`.

### Checkpoint 2 — Implement Per-Device Key Hierarchy (`TODO 1` & `TODO 2`) (15 min)
Open `starter/config_vault.py` and implement:
- `compute_factory_hash(factory_kv, key_order)`: hash present values (lengths `1..63`) in `key_order` with SHA-256 and return the 44-char Base64 string.
- `derive_device_key(src0, src1, src4, purpose_label)`: run `PBKDF2-HMAC-SHA256` (`iter=100`, `dklen=64`) over `f"{src0}{src1}{src4}"` with `salt = purpose_label.encode()`, then Base64-encode and slice `[:64]`.

### Checkpoint 3 — Implement Inner Field & Outer Flash DB (`TODO 3` & `TODO 4`) (15 min)
Implement:
- `encrypt_field_value` / `decrypt_field_value`: `Base64(0xff || salt8 || AES-256-CBC(plaintext + b"\x00"))` using `PBKDF2-HMAC-SHA256(key11, salt8, iter=10, dklen=48)`.
- `pack_flash_db` / `unpack_flash_db`: handle the `0x00124124` 20-byte LE header, IEEE `CRC32`, `zlib`, `key10` outer CBC, and `ckn="key3"` → `key11` inner fields.

### Checkpoint 4 — Implement AEAD Export (`TODO 5` & `TODO 6`) (15 min)
Implement:
- `derive_export_kmat(serial_hex, static_fw_key, operator_id, model_name)`: `SHA-512(serial_hex.upper() + static_fw_key + operator_id + model_name)`.
- `pack_aead_export` / `unpack_aead_export`: strip inner encryption, `zlib`-compress, derive `key[0:32]` + `nonce[32:44]` via `PBKDF2-HMAC-SHA256(kmat, salt4, iter=10, dklen=44)`, encrypt/verify with `aes256_gcm_encrypt` / `aes256_gcm_decrypt` using `EXPORT_AAD`, and wrap with `0x00123123` + `fw_magic = 0xfffffffe`.

Run all checkpoints:
```bash
python3 starter/test_lab.py
```

**Expected output:** All 7 tests pass (`ALL CHECKPOINTS PASSED`), including the Break-It-On-Purpose tamper comparison!

---

## Break It on Purpose

1. **Test 6 in `test_lab.py` (CRC32 vs. GCM tamper proof):** Inspect `test_tamper_cbc_vs_gcm` in `test_lab.py`. It flips 1 bit in the ciphertext of *both* formats and recomputes the unkeyed header `CRC32`.
   - Observe that Format 1's header `CRC32` passes with zero error (silently corrupting the decrypted stream!).
   - Observe that Format 2's `aes256_gcm_decrypt` raises `ValueError("GCM authentication tag mismatch")` before touching `zlib`.
2. **Try mutating 1 byte of `EXPORT_AAD`:** Confirm that even with an untouched ciphertext and valid `CRC32`, changing the AAD rejects the export.

---

> **[Hardware / Hobbyist Track — Tinker & Explore]**
> - Notice how `unpack_flash_db` handles trailing `\x00` bytes on decompressed XML and inside decrypted C strings (`rstrip(b"\x00")`). Try removing `.rstrip(b"\x00")` and see why Python's `xml.etree.ElementTree` raises `ParseError: not well-formed (invalid token)` at the very last line — the exact failure mode encountered on real EcoNet/Nokia configs!
> - Try migrating a fictional device from `pack_flash_db` → `unpack_flash_db` → `pack_aead_export` → `unpack_aead_export` and compare the two container byte sizes (why is the flash DB slightly larger than the AEAD export?).

---

> **[Grad / Honors Extension]**
> 1. **Upgrade Format 1 to Encrypt-then-MAC:** Add a 32-byte `HMAC-SHA256` tag over `header || 0xff || salt8 || ciphertext` using a third domain-separated key `key_mac = derive_device_key(..., "key10_mac")`, and prove your tamper test now catches CBC bit-flips *before* decryption runs (eliminating padding oracles).
> 2. **Replace `PBKDF2(iter=10)` with RFC 5869 `HKDF-SHA256`:** Implement `hkdf_extract` + `hkdf_expand` in 15 lines of stdlib Python and compare speed and nonce collision bounds when expanding a 12-byte random salt instead of `salt4`.

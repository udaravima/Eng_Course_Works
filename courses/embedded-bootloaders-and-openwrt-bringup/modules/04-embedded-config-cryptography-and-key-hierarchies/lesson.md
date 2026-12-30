# Module 04 — Embedded Configuration Cryptography & Multi-Layer Key Hierarchies

> **Prerequisites:** [Foundations (Module 00)](../../../../foundations/README.md) and [Module 01](../01-flash-partitions-and-identity-preservation/lesson.md).
> **Companion Lab:** [Lab 04 — Layered Config Vault & AEAD Migration](../../labs/lab-04-layered-config-vault-and-aead-migration/README.md)
> **Companion Case Study:** [CS-07 — Two-Bank Firmware Drift & Three-Layer Config Crypto](../../case-studies/cs-07-two-bank-firmware-drift-and-three-layer-config-crypto.md)

---

## 1. Why Should You Care? (The Concrete Stakes)

Imagine you are moving an ISP home gateway to open-source OpenWrt. Before you flash anything, you click **Backup Configuration** in the router's web page and also dump the live `config` partition from flash. You expect a readable settings file with your VLAN ID, PPPoE username, Wi-Fi names, and VoIP settings.

Instead, you open both files and see **random-looking binary noise** (`7.999` bits of entropy per byte):
- You run an older open-source decoder tool that worked on the 2022 model of the same router. It verifies the CRC32 checksum, runs AES-256-CBC with the old static key, and outputs **garbage** instead of XML.
- Worse, once you finally unlock the live flash database, you discover that the 159 passwords inside the XML are **still encrypted** — and the XML tag claims `ckn="key3"`, yet trying `key3` fails on every single one of them!

If you do not understand **how embedded devices layer keys, compression, and authentication**, you cannot safely back up your own settings, you will misdiagnose why a decoder fails, and — if you ever design an embedded product yourself — you risk shipping broken encryption that looks "encrypted" on the surface while failing silently against tampering.

---

## 2. The Intuitive Mental Model: Three Layers of Protection

A modern embedded router rarely encrypts everything with one single hardcoded password. Why? Because if **one** static key is baked into the firmware image, anyone who downloads the firmware update can decrypt **every** router of that model in the world.

Instead, production routers build a **key hierarchy** (a tree where higher-level inputs combine to produce purpose-specific keys) and apply **three distinct layers** to configuration data:

```text
  Hardware Identity (RI partition)          Factory Secret Block (extfs)
  ┌──────────────────────────────┐          ┌──────────────────────────────┐
  │ Serial + Mfg Date + Model    │          │ Factory Random Variables     │
  └──────────────┬───────────────┘          └──────────────┬───────────────┘
                 │                                         │ SHA-256 + Base64
                 └──────────────────┬──────────────────────┘
                                    v
                     ┌─────────────────────────────┐
                     │ Key Derivation (PBKDF2)     │  <-- "key10" (outer flash DB)
                     │   + Static Firmware Keys    │  <-- "key11" (inner XML fields)
                     └──────────────┬──────────────┘  <-- SHA-512 (Web-UI export)
                                    │
          ┌─────────────────────────┴─────────────────────────┐
          v                                                   v
┌──────────────────────────────┐             ┌─────────────────────────────────┐
│ Live Flash DB (on mtd4)      │             │ Web-UI Export (config.cfg)      │
│ 1. Inner: encrypt 159 secret │             │ 1. Inner: decrypt secrets to    │
│    XML fields with key11     │             │    plaintext inside XML         │
│ 2. Compress XML with zlib    │             │ 2. Compress XML with zlib       │
│ 3. Outer: AES-256-CBC(key10) │             │ 3. Outer: AES-256-GCM (AEAD)    │
│ 4. 20B header + CRC32        │             │    with 4B salt + 16B tag + AAD │
└──────────────────────────────┘             │ 4. 20B header (fw_magic = -2)   │
                                             └─────────────────────────────────┘
```

### Plain-English Definitions of Every Building Block

- **Key Derivation Function (KDF):** A mathematical mixer — here **PBKDF2-HMAC-SHA256** — that turns raw input text (like a serial number + a random salt) into fixed-length encryption keys. Repeating the hash `iter` times slows down guessing attacks.
- **Salt:** Random bytes stored *unencrypted* right next to the ciphertext (for example, 4 bytes or 8 bytes). A fresh random salt ensures that encrypting the exact same password twice produces **two completely different ciphertexts**.
- **Compression (`zlib` / DEFLATE):** Shrinks repetitive XML text from ~950 KB down to ~136 KB (~7× smaller) **before** encryption. (Encrypting first and compressing second never works because good ciphertext looks random and cannot be compressed.)
- **Block Cipher Mode — CBC (Cipher Block Chaining):** Encrypts data in fixed 16-byte blocks (AES-256). Needs an **IV** (16-byte Initialization Vector) and **PKCS#7 padding** so the input length is a multiple of 16 bytes. **Crucial weakness:** CBC provides *confidentiality* (hiding bytes), **not** *authenticity* (detecting intentional edits).
- **CRC32 (Cyclic Redundancy Check):** A fast 32-bit checksum designed to catch accidental wire/flash bit flips. It uses **no secret key**, so an attacker who edits ciphertext can simply recompute a valid CRC32. **CRC32 is NOT security.**
- **AEAD (Authenticated Encryption with Associated Data) — AES-256-GCM:** Encrypts the data **and** computes a 16-byte cryptographic **authentication tag** over both the ciphertext and extra unencrypted context called **AAD** (Additional Authenticated Data). Flipping even **one bit** in the ciphertext, the salt, the AAD, or the tag causes decryption to reject the entire message immediately.

---

## 3. Concrete Worked Example (Byte by Byte)

Let us trace a fictional router (`MiniONT-2024`) with safe placeholder values so you can see every byte and unit clearly:

- **Device inputs (fictional):**
  - `src0` (Serial): `"a1b2c3d4"` (8 ASCII bytes)
  - `src1` (Manufacturing date): `"240115"` (6 ASCII bytes)
  - `src4` (Factory hash): `Base64(SHA-256(factory_vars))` (44 ASCII bytes)
- **Step 1 — Derive per-device purpose keys (`PBKDF2-HMAC-SHA256`, `iter = 100`, `dklen = 64`):**
  ```text
  base_input = "a1b2c3d4" + "240115" + src4          # 58 bytes
  key_outer  = Base64(PBKDF2(base_input, salt=b"key10", iter=100, dklen=64))[:64]
  key_inner  = Base64(PBKDF2(base_input, salt=b"key11", iter=100, dklen=64))[:64]
  ```
  Notice **domain separation**: using `"key10"` vs. `"key11"` as the salt produces two completely independent 64-byte keys from the same hardware identity.

- **Step 2 — Encrypt one inner XML password (`"MyWifiPass"`, 10 bytes + 1 NUL byte = 11 bytes):**
  1. Generate `salt_inner` = 8 random bytes.
  2. Derive 48 bytes via `PBKDF2-HMAC-SHA256(key_inner, salt_inner, iter=10, dklen=48)`:
     - `aes_key = dk[0:32]` (32 bytes = 256 bits)
     - `aes_iv  = dk[32:48]` (16 bytes = 128 bits)
  3. Pad the 11-byte plaintext with PKCS#7 to 16 bytes (5 bytes of `0x05`).
  4. Encrypt with AES-256-CBC → 16 bytes ciphertext.
  5. Prepend the `0xff` marker byte and 8-byte salt → `1 + 8 + 16 = 25` raw bytes → Base64-encode to `36` ASCII characters and store in `v="..."`.

- **Step 3 — Wrap the outer Flash DB container (`magic = 0x00124124`):**
  1. Compress the XML (say `usz = 4,096` bytes) with `zlib.compress()` → `920` bytes.
  2. Encrypt with `key_outer` using the same `0xff || salt[8] || AES-256-CBC(PKCS#7(...))` format → `1 + 8 + 928 = 937` bytes (`dsz = 937`).
  3. Compute `crc32 = zlib.crc32(payload) & 0xffffffff`.
  4. Pack the 20-byte Little-Endian header (`struct.pack("<5I", 0x00124124, dsz, crc32, usz, ver)`) + `payload`.

- **Step 4 — Contrast with the 2024 AEAD Web-UI Export (`magic = 0x00123123`, `fw_magic = 0xfffffffe`):**
  1. **Decrypt** all inner `ckn` fields back to plaintext inside the XML first.
  2. Compress XML with `zlib.compress()`.
  3. Build 64-byte key material: `kmat = SHA-512(SERIAL_UPPER || static_fw_key || OperatorID || ModelName)`.
  4. Generate 4 random bytes `salt4`, derive `44` bytes via `PBKDF2-HMAC-SHA256(kmat, salt4, iter=10, dklen=44)`:
     - `aes_key = dk[0:32]` (32 bytes = 256 bits)
     - `nonce   = dk[32:44]` (12 bytes = 96 bits, standard GCM nonce size!)
  5. Encrypt compressed XML with **AES-256-GCM** using `aes_key`, `nonce`, and a 32-byte static AAD → produces `ciphertext` (exact same length as compressed input — no padding!) + `tag16` (16 bytes).
  6. Payload is `salt4 (4 B) || tag16 (16 B) || ciphertext`. Wrap with the 20-byte LE header (`magic = 0x00123123`, `fw_magic = 0xfffffffe`).

---

## 4. Traps, Invariants & Counterintuitive Behavior

1. **Trap 1 — "The XML says `ckn=\"key3\"`, so the key must be `key3`!"**
   - **What actually happened:** On older firmware, inner fields used static `key3`. When the vendor upgraded to per-device `key11`, they changed the C code inside `cfgmgr` to pass `"key11"` — but kept the legacy XML schema attribute `ckn="key3"` so old XML templates did not break. **Never trust a metadata label over verified code or a known-plaintext check.**
2. **Trap 2 — "CRC32 passed, so the file was not tampered with!"**
   - **What actually happens:** In CBC + CRC32 mode, flipping 1 bit in ciphertext block $C_i$ scrambles plaintext block $P_i$ and flips the exact same bit in plaintext block $P_{i+1}$. If you recalculate the unkeyed CRC32 in the header, the container check passes! In **AES-256-GCM**, any 1-bit flip anywhere in `salt4`, `tag16`, `ciphertext`, or `AAD` fails tag verification before a single byte of plaintext is trusted.
3. **Trap 3 — "The trailing NUL byte (`0x00`) breaks XML parsers!"**
   - Embedded C daemons (`strlen + 1`) frequently include the C string terminator `\x00` inside compressed XML buffers and encrypted string values. Strip trailing `\x00` bytes before passing decrypted buffers to strict XML parsers.
4. **Trap 4 — "A/B firmware banks can have completely different crypto schemes."**
   - Never assume the backup partition (`mtd2`) matches the running OS (`mtd3`). Always check the boot log (`Linux version ...` build date) or active bank flag (`mtd8`) before reversing binaries.

---

> **[Hardware / Hobbyist Track]**
> On EcoNet/Airoha `EN7528` gateways (such as the Nokia G-1425G-B running 2024 `BBDR2404` on `mtd3`), you can confirm which bank and format your device uses without touching flash:
> - Inspect the 20-byte header of an exported `config.cfg`: bytes `0..3` = `23 31 12 00` (`0x00123123`) and bytes `16..19` = `fe ff ff ff` (`0xfffffffe`) means 2024 AES-256-GCM format; `config_encryption.cfg` on `mtd4` starts with `24 41 12 00` (`0x00124124`) and payload byte `+0x14` is `0xff`.
> - Remember **privacy hygiene**: keep all extracted `RI`, `extfs`, `mtd4`, and decoded XML backups inside a gitignored local folder (`firmware/preserved/`), and never commit personal PPPoE/SIP/Wi-Fi credentials or vendor static keys to public repos.
> - See [Hardware Blueprint §7](../../reference/hardware-blueprint.md) for the exact header offsets and key-derivation flow table.

---

> **[Grad / Honors Extension]**
> ### Formal Security Analysis of This Embedded Crypto Design
> 1. **PBKDF2 iteration count (`iter = 10`) vs. key entropy:** Using `iter = 10` on a human-chosen password would be catastrophically weak against offline brute-force. Why is `iter = 10` tolerable (though still suboptimal) on the outer AES-256-GCM export? Because `kmat` is a 512-bit SHA-512 digest incorporating a 64-byte high-entropy key (`key7_2`) plus per-device identity; HKDF-Expand (RFC 5869) would be faster and cleaner than 10-round PBKDF2 for already high-entropy input key material.
> 2. **4-byte salt (`salt4`) birthday bound:** A 32-bit random salt (`2^32` space) has a 50% collision probability after `~2^16 = 65,536` exports under the same device `kmat`. In AES-GCM, **reusing `(key, nonce)` breaks both confidentiality and GHASH authenticity** (the forbidden attack, Joux 2006). For a device that exports backups a handful of times in its lifetime, `2^32` rarely collides, but a 96-bit (12-byte) random nonce or a monotonic counter is strictly safer per NIST SP 800-38D.
> 3. **Compressing before encrypting (CRIME / BREACH oracle):** `zlib` before AES-GCM is safe for *offline static backups* where no attacker can inject chosen plaintext into the config and observe ciphertext length. However, if a remote management protocol (like TR-069) allowed an untrusted party to inject data and read compressed sizes, compression side-channels would leak secret bytes.
> 4. **Threat-model boundary (white-box vs. black-box):** Because the firmware itself contains `/usr/etc/sec.key` and derives `key10`/`key11` in software from readable NAND partitions (`mtd6`/`mtd10`) without a hardware-bound key ladder (e.g., TrustZone / TEE / OTP AES engine), **any party with full flash + rootfs read access can reproduce the keys offline**. True offline resistance requires keeping root-of-trust keys inside non-extractable hardware keyslots (e.g., ARM TrustZone OP-TEE or SoC eFUSE-fed crypto engines) that perform encrypt/decrypt operations without exposing raw key bytes to Linux RAM.
>
> **Suggested Reading:**
> - NIST SP 800-38D — *Recommendation for Block Cipher Modes of Operation: Galois/Counter Mode (GCM) and GMAC*
> - RFC 5869 — *HMAC-based Extract-and-Expand Key Derivation Function (HKDF)*
> - RFC 8018 — *PKCS #5: Password-Based Cryptography Specification Version 2.1 (PBKDF2)*

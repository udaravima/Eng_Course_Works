# Case Study 07 — Two-Bank Firmware Drift, the `CS_crypt(5)` Hash & the `ckn="key3"` Misdirection

> **Domain:** Embedded Config Cryptography, Dual-Bank A/B Firmware Analysis & Known-Plaintext Verification
> **Related Module & Lab:** [Module 04](../modules/04-embedded-config-cryptography-and-key-hierarchies/lesson.md) · [Lab 04](../labs/lab-04-layered-config-vault-and-aead-migration/README.md)

---

## 1. Symptom

We had two encrypted configuration files from our own router and wanted to back up the WAN/VLAN/PPPoE, Wi-Fi, LAN, and VoIP settings before installing OpenWrt:
1. `config.cfg` (Web-UI backup export, `112,402` bytes, header `magic = 0x00123123`, `fw_magic = 0xfffffffe`).
2. `config_encryption.cfg` (live `mtd4` flash config DB, `144,749` bytes, header `magic = 0x00124124`, payload starting with `0xff`).

Every attempt to decrypt them using the reverse-engineered security binaries from our previously unpacked rootfs (`mtd2`) **failed completely**:
- `config.cfg` had no `0xff` marker byte and failed AES-256-CBC decryption with `key7`.
- `config_encryption.cfg` failed AES-256-CBC decryption with `key10` derived from `RI` + `extfs/SECURITY`.
- And even after we finally decrypted `config_encryption.cfg`'s outer layer, all 159 inner XML password elements tagged `ckn="key3"` **still failed decryption when tested with `key3`**!

---

## 2. Three Misleading Hypotheses (Stacked One After Another)

1. **Wrong firmware bank:** We started reversing `cfgmgr` and `libsec_engine.so` from `mtd2` (`image0`), assuming both A/B banks ran the same crypto code. In fact, `mtd2` was an older **2022 (`BBDR2204`, OpenSSL 1.1.0)** image, whereas the boot log showed the router was actually running **`mtd3` (`BBDR2404`, Dec 2024, OpenSSL 3.0.0)** — which had upgraded Web-UI exports from static-key CBC to per-device **AES-256-GCM**!
2. **Wrong `sec_extfs` hash encoding:** For `config_encryption.cfg`'s `key10`, we initially hashed the `extfs/SECURITY` values and encoded the SHA-256 digest as lowercase hex (`64` chars). Disassembly of `genSecHashFile()` in 2024 `sec_extfs` showed it passed the 32-byte raw digest to `CS_crypt(type=5)` — which is **Base64 (`44` chars)**, not hex — and we confirmed the exact 44-byte string format against the device's own `selog` boot logs (`mtd5`).
3. **Trusting the XML attribute name `ckn="key3"`:** Inside the decrypted live `mtd4` XML, every encrypted password node carried `ckn="key3"`. Trying the static `key3` from `/usr/etc/sec.key` failed 159 out of 159 times.

---

## 3. Ground-Truth Evidence

### Breakthrough 1 — Reversing the *Active* 2024 `mtd3` Rootfs
Once live Linux 6.18 gave us a clean dump of `mtd3` ([CS-06](./cs-06-scu-reset-gating-and-spi-nand-plane-aliasing.md)), unpacking 2024 `cfgmgr` and `libsec_engine.so` immediately revealed `SE_aesGcmDe` (`0x26124`) and `cfgUtl_genUniqueKey` (`0x14dc5c`):
- `config.cfg` (`fw_magic = 0xfffffffe`) was **AES-256-GCM**: `4-byte salt` + `16-byte tag` + `ciphertext`, using `PBKDF2-HMAC-SHA256(SHA-512(...), salt4, iter=10, dklen=44)` and a 32-byte static AAD.
- Running that exact routine verified the 16-byte GCM authentication tag and decompressed **952,560 bytes** of valid XML (exact match with header `usz = 952560`) — **with all 159 `ckn="key3"` passwords already in plaintext!**

### Breakthrough 2 — Decrypting `config_encryption.cfg` with `key10`
Matching `secmulti`'s `assembleKeySrc` inputs (`src0` = 8-char serial, `src1` = 6-char date, `src4` = 44-char Base64 SHA-256 from `sec_extfs`) derived `key10` via `SE_deriveKeyStr(src0 || src1 || src4, "key10", iter=100)`. Decrypting `config_encryption.cfg` with `PBKDF2-HMAC-SHA256(key10, salt8, iter=10, dklen=48)` yielded `0x78 0x9c` (`zlib` header!) and decompressed to **956,613 bytes** (`usz = 956614` including trailing NUL).

### Breakthrough 3 — Known-Plaintext Verification Unmasks `ckn="key3"` → `key11`
Because the Web-UI export XML gave us the **known plaintext** of all 159 `ckn="key3"` fields (for example, default `<FtpPassword>`), we tested every static key from `/usr/etc/sec.key` and every per-device derived key from `secmulti` (`key10`, `key11`, etc.) against the live `mtd4` ciphertext of `<FtpPassword>`:
```text
MATCH ckn='key3'!! key_name=key11 iter=10 pt_len=9
Inner ckn='key3' (encrypted with key11) decryption on live_mtd4: ok=159, fail=0
ckn fields comparison (live decrypted vs webui): 223/223 identical, 0 differ
```
**159 out of 159** encrypted fields decrypted cleanly with **`key11`** (per-device key derived identically to `key10`, just with salt `"key11"`), and all 223 `ckn` fields (159 populated + 64 empty) matched the Web-UI export byte for byte!

---

## 4. Root Causes & Generalizable Lessons

1. **Always verify which A/B firmware bank is live before reversing:**
   Dual-bank embedded devices frequently hold two *different* major generations across `bank A` and `bank B`. Always match the binary's build timestamp / OpenSSL version against the live boot log before spending hours disassembling an inactive bank.
2. **Schema labels outlive implementations:**
   In long-lived TR-069/XML codebases, vendors frequently upgrade the underlying cryptographic key (`key3` → per-device `key11`) in C while keeping the old XML attribute string (`ckn="key3"`) untouched to avoid breaking XML parsers and migration scripts. Always verify labels against code or a known-plaintext test.
3. **Never skip the "what does `export` do differently from `flash`?" check:**
   Comparing the two decoded XML trees immediately explained why `config_encryption.cfg` was ~4 KB larger than `config.cfg`: `cfgmgr` stores inner fields encrypted on flash (`key11`), then decrypts them into plaintext before wrapping the portable Web-UI export in AES-256-GCM.

---

## 5. Try It Yourself

Practice building and verifying this exact two-format (CBC + inner `key11` flash DB vs. AES-256-GCM export) pipeline — including a bit-flip tamper test and legacy label check — in **[Lab 04 — Layered Config Vault & AEAD Migration](../labs/lab-04-layered-config-vault-and-aead-migration/README.md)**.

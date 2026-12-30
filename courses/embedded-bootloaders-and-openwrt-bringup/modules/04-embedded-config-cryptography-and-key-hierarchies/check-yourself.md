# Check Yourself — Module 04: Embedded Configuration Cryptography & Key Hierarchies

Try to answer each question in your own words before opening the answer.

---

### Question 1
Why do routers compress a configuration XML file with `zlib` **before** encrypting it, rather than encrypting first and compressing second?

<details>
<summary>Show answer</summary>

Good encryption makes output bytes look uniformly random (`~8.0` bits of entropy per byte), removing all repeating patterns. Compression algorithms like `zlib` (DEFLATE) work by finding repeated patterns — so running `zlib` on ciphertext saves zero bytes (and actually makes the file slightly larger due to framing headers). Compressing the XML first shrinks ~950 KB to ~136 KB, and encrypting the compressed stream protects it afterward.

</details>

---

### Question 2
In the live flash config container (`magic = 0x00124124`), the 20-byte header includes a 32-bit `CRC32` over the AES-256-CBC payload. Does that `CRC32` protect the file against an attacker who deliberately modifies bytes in the file? Why or why not?

<details>
<summary>Show answer</summary>

**No.** `CRC32` uses no secret key — anyone can flip bytes in the ciphertext and compute a brand-new, matching `CRC32` for the header. `CRC32` only detects accidental corruption (like a bad flash read). To detect deliberate tampering, you need a keyed Message Authentication Code (HMAC) or an **AEAD** cipher like **AES-256-GCM**, whose 16-byte authentication tag cannot be forged without the secret key.

</details>

---

### Question 3
Why does the firmware derive `key10` (for the outer flash blob) and `key11` (for inner XML secret fields) using two different salt strings (`"key10"` and `"key11"`) from the same hardware identity inputs?

<details>
<summary>Show answer</summary>

This is **domain separation**. Using distinct salt strings ensures `key10` and `key11` are cryptographically independent keys, even though they share the same device root inputs (`src0 || src1 || src4`). If one purpose or encoding context is ever exposed or migrated, it does not directly reveal the key for the other purpose.

</details>

---

### Question 4
You decrypt the outer layer of a router's flash config and see `<Password v="..." ckn="key3"/>`. You try decrypting `v` with the static `key3` from the firmware's key file and every single field fails PKCS#7 padding. What are the two most likely engineering explanations, and how would you verify which one is true?

<details>
<summary>Show answer</summary>

1. **Legacy attribute-name drift:** The XML schema still says `ckn="key3"` for backward compatibility, while the newer firmware's `cfgmgr` binary actually passes a different key (such as per-device `key11`) to the decryption routine.
2. **Wrong KDF parameters or wrong firmware bank:** You may be testing the wrong PBKDF2 iteration count (`iter=10` vs. `iter=100`), or inspecting the inactive A/B firmware bank's key table.

**How to verify:** Check the active firmware bank's `cfgmgr` calls to `SE_getKeyByName` / `SE_encStr2StrEx`, or test candidate keys against a known plaintext field (such as a default factory username/password or a plaintext field from a Web-UI export).

</details>

---

### Question 5 *(Grad / Honors)*
In the Web-UI AES-256-GCM format, `salt4` is only 4 bytes (32 bits) long and is fed into PBKDF2 to derive both the 32-byte AES key and the 12-byte GCM nonce. What cryptographic risk occurs if `salt4` ever repeats for two different exports on the same device?

<details>
<summary>Show answer</summary>

If `salt4` repeats under the same device `kmat`, PBKDF2 derives the **exact same `(key, nonce)` pair** for two different plaintexts. In AES-GCM, `(key, nonce)` reuse is catastrophic:
1. XORing the two ciphertexts cancels the keystream and yields `P1 XOR P2`, leaking plaintext structure.
2. It allows an attacker to solve for the GHASH authentication key `H` (Joux's *forbidden attack*) and forge valid GCM tags for arbitrary tampered ciphertexts.

By the birthday bound, a 32-bit random salt has a 50% collision risk after `~2^16 = 65,536` backups. Using a 96-bit (12-byte) random nonce or a persistent monotonic counter eliminates this risk.

</details>

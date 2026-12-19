# Lab 02: Toll-Fraud Isolation & Local Security Hardening

> **Linked Module:** [Module 03: Embedded Threat Models, Toll Fraud & Local Trust Boundaries](../../modules/03-embedded-security-and-trust-boundaries/lesson.md)
> **Estimated Time:** 60 minutes
> **Tools:** GCC/Clang with AddressSanitizer + UBSan, `make`

## Goal
Implement four defensive C primitives used in real embedded telephony daemons:
1. **`dial_classify(num)`:** Strict allow-list classifier blocking international toll fraud (`00...`, `+...`) while permitting local 10-digit numbers (`0[1-9]XXXXXXXX`) and emergency numbers (`112`, `119`).
2. **`ct_memeq(a, b, n)`:** Constant-time byte comparison immune to timing side channels.
3. **`safe_flag_exists(path)`:** Symlink-safe and UID-verified flag check (`lstat()` + `S_ISREG` + `st_uid == geteuid()`).
4. **`mask_digits(in, out, cap)`:** Privacy-by-construction log masker that masks any run of 7+ digits down to its last 3 digits.

---

## Step-by-Step Instructions

1. Run the starter test target first to see the initial failures:
   ```bash
   make -C starter test
   ```
2. Open `starter/security.c` and complete the four `TODO` functions.
3. Re-run `make -C starter test` until all assertions pass cleanly under `-Wall -Wextra -Werror -fsanitize=address,undefined`.

### Observable Checkpoint
```text
Lab 02 passed: dial_classify, ct_memeq, safe_flag_exists, mask_digits OK
```

### Common Failure Messages
- `safe_flag_exists rejected regular file` or `accepted symlink`: Make sure you use `lstat()` (NOT `stat()`, which follows symlinks!) and check `S_ISREG(st.st_mode) && st.st_uid == geteuid()`.
- `mask_digits buffer overflow`: Always respect `cap` and null-terminate `out` cleanly; ASan will catch any 1-byte write past `cap`.

---

## Tinker & Explore
1. Create a symlink in `/tmp` pointing to `/etc/hostname` and verify `safe_flag_exists()` returns `0` (refused).
2. Try passing `"0771234567;ATD0044"` into `dial_classify()` — confirm any non-digit character is unconditionally refused (`DIAL_REFUSED`), blocking AT command injection!
3. Extend `mask_digits()` to also mask 16-digit credit card numbers formatted with hyphens.

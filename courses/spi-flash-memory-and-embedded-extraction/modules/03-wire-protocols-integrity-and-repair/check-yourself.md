# Module 03: Check Yourself

Answer each question before expanding the answer.

---

### Question 1
In the `I` / `P` / `A` / `G` command session, what happens if a client sends `'P'` with a valid profile blob, forgets to send `'A'`, and immediately sends `'G'`?

<details>
<summary>Show Answer</summary>

The protocol is **fail-closed**. The pushed profile is only *staged* (not live), so the firmware **refuses `'G'`** rather than silently dumping with the old profile or an unverified staged profile. The host must verify the echoed fields and send `'A'` with the matching CRC32 first.
</details>

---

### Question 2
Why should a test suite pin an **exact 32-byte golden hex vector** for `NANDMP` instead of only testing `parse_header(pack_header(x)) == x`?

<details>
<summary>Show Answer</summary>

A round-trip test (`parse(pack(x)) == x`) only proves that a single side is self-consistent. Both C and Python could silently diverge (for example, using a wrong CRC32 polynomial like `0xEDB88420`, or swapping endianness) while still passing their own round-trip tests. A pinned golden byte vector forces both languages to match bit-for-bit.
</details>

---

### Question 3
When a proto v2 page arrives over TCP and fails its CRC32 check, why does `dump.py` **still write the page bytes** to the `.bin` file?

<details>
<summary>Show Answer</summary>

Two reasons:
1. It keeps every subsequent page at its true byte offset in the file.
2. Those bytes can still help in a byte-wise majority vote if every dump happened to suffer a transmission glitch on that same page.  
The page index is recorded in `<dump>.badpages.json` so `verify_dump.py` knows not to trust it over a CRC-good copy.
</details>

---

### Question 4
If you have 3 dumps (`a.bin`, `b.bin`, `c.bin`) and page `42` failed its CRC in `a.bin` and `b.bin` but passed in `c.bin`, what does `verify_dump.py` do?

<details>
<summary>Show Answer</summary>

It takes page `42` **verbatim from `c.bin`** — it does **not** majority-vote! A majority vote could pick garbage if `a` and `b` happened to share the same glitch (e.g., zeros), whereas a CRC-passing copy is known-good for the ESP→PC transfer. Majority voting is only used when *every* dump flagged the page bad.
</details>

# Check Yourself — Module 03

Answer each question in your own words before opening the answer.

---

### Question 1
Why doesn't ISP Carrier-Grade NAT (CGNAT) make it safe to leave services open on a router's WAN interface?

<details>
<summary>Show answer</summary>

CGNAT only hides the router from the public internet, not from other subscribers sharing the same carrier network. Compromised devices on the same ISP regularly scan CGNAT neighbors (our reference router logged ~45,000 rejected WAN packets in 12 hours).

</details>

---

### Question 2
Why should *both* `trunkd` (PBX side) and `mobiled` (modem side) independently run a dial allow-list classifier instead of checking numbers in just one place?

<details>
<summary>Show answer</summary>

Defense-in-depth: if a bug or local loopback connection bypasses `trunkd` and sends a raw `DIAL` command to `mobiled`, `mobiled`'s independent allow-list still blocks international or premium-rate toll fraud before any AT command reaches the SIM card.

</details>

---

### Question 3
Why is checking only `access("/tmp/mobiletrunk-dryrun", F_OK)` dangerous for a root daemon?

<details>
<summary>Show answer</summary>

Because `/tmp` is world-writable, any unprivileged local user could create `/tmp/mobiletrunk-dryrun` (or a symlink) and silently force the daemon into dry-run mode, causing a Denial of Service on real calls. Using `lstat()` and verifying `S_ISREG(st.st_mode)` and `st.st_uid == geteuid()` blocks untrusted users.

</details>

---

### Question 4
Why is `ct_memeq()` preferred over `strcmp()` when checking an API bearer token?

<details>
<summary>Show answer</summary>

`strcmp()` returns immediately on the first mismatched byte, leaking timing information that can allow an attacker to guess the token byte-by-byte. `ct_memeq()` always XORs and accumulates every byte in constant time before returning.

</details>

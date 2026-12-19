# Module 03: Embedded Threat Models, Toll Fraud & Local Trust Boundaries

> **Goal:** Learn how to think like a security engineer on a dual-SoC cellular router—protecting against carrier-network neighbors, vendor modem backdoors, phone toll fraud, `/tmp` symlink attacks, and timing leaks.

---

## 1. The CGNAT Myth & Defense-in-Depth

Many people believe that if their ISP puts them behind **CGNAT** (*Carrier-Grade NAT*, `100.64.0.0/10` — meaning they don't have a public IPv4 address), nobody can scan or attack their router.

**That is a myth.** CGNAT only hides you from the public internet—not from thousands of infected customer routers sharing the same carrier network. In live measurements on our reference router, the WAN firewall rejected **~45,000 unsolicited packets in 12 hours** (~1 packet per second) coming from carrier-side peers!

**Defense-in-Depth Rule:** Never rely on a single firewall rule. Bind admin services strictly to the interfaces that need them:
- SSH (`dropbear`): LAN interface only, **public-key auth only** (passwords disabled).
- Asterisk ARI / HTTP: `127.0.0.1` (loopback only).
- Web UI reverse proxy: LAN only.

---

## 2. Real-World Surprise: Vendor `userdebug` Modem Backdoors

When we audited the internal UNISOC LTE modem SoC, we found it shipped from the factory with a developer **`userdebug`** firmware image:
1. A `root` account with an **empty password** on a read-only filesystem.
2. `sshd` listening on all interfaces (`0.0.0.0:22` and `:::22`) with `PermitEmptyPasswords yes`.
3. `adbd` listening on TCP `0.0.0.0:5555` (an unauthenticated root shell).
4. `engpc` (a vendor engineering daemon) listening on open TCP ports `10056`/`10057`.
5. **Zero firewall rules** (`iptables` / `ip6tables` default `ACCEPT`).

Because the modem's root filesystem is read-only UBIFS, you cannot permanently delete those binaries without reflashing. Instead, the router uses a **USB hotplug script** (`/etc/hotplug.d/usb/40-modem-harden`) that runs automatically every time the modem powers on: over USB ADB, it installs `iptables`/`ip6tables` rules dropping all new external TCP connections and stops `sshd` and `engpc` in RAM.

---

## 3. Toll-Fraud Isolation (Protecting Your Phone Bill)

Connecting a phone server (PBX) to a real SIM card creates a **direct financial risk**: if an attacker compromises a softphone password, a web endpoint, or a voice menu, they can dial expensive international premium-rate numbers and drain your account in minutes.

```mermaid
flowchart LR
    CALLER["Caller (SIP Phone / Incoming Mobile)"] --> TRUNKD["Layer 1: trunkd<br/>dial_classify()"]
    TRUNKD -->|"Allow-list ONLY<br/>(Local / Emergency)"| MOBILED["Layer 2: mobiled<br/>Independent dial_classify()"]
    TRUNKD -.->|"International / Unknown"| REF1["REFUSED rule"]
    MOBILED -.->|"Bypass Attempt"| REF2["REFUSED rule"]
    MOBILED -->|"ATD<number>;"| MODEM["Cellular Modem"]
```

### Three Rules of Toll-Fraud Defense
1. **Dual-Side Allow-List Classification:** Both `trunkd` (router PBX side) and `mobiled` (modem side) independently check every dialed number against a strict **allow-list** (local number format + configured emergency numbers). International prefixes (`00...`, foreign `+CC`) are unconditionally refused even if one daemon is bypassed.
2. **No Hairpinning from Incoming Calls:** When an allow-listed family mobile calls the house SIM and enters a 3-digit extension via keypad (DTMF), `trunkd` only routes to strictly validated internal targets (`100` house handset, `2XX` local softphones, `8XX` local services). It can **never** dial back out to the cellular trunk.
3. **Privacy-by-Construction Logging:** Every log line passes through a digit masker (`mask_digits()`) that hides runs of 7+ digits (keeping only the last 3), so real phone numbers never end up in persistent logs.

---

## 4. Subtle Local Security Pitfalls in Linux C Daemons

Even inside one Linux box, processes run as different users (`root`, `asterisk`, `rpcd`, web workers). Four classic local bugs show up again and again:

### 4.1 Loopback TCP (`127.0.0.1`) vs. UNIX Domain Sockets (`AF_UNIX`)
- **Loopback TCP** (`127.0.0.1:4581`) is convenient (and required by `adb forward` and Asterisk ARI), but it has **no file permissions**—any local process on the router can connect to it.
- **UNIX Domain Sockets** (`/run/daemon/ctrl.sock` inside a `0750` directory) let the Linux kernel enforce exact UID/GID permissions and verify the peer's process identity via `SO_PEERCRED`. Use `AF_UNIX` whenever both peers live on the same machine.

### 4.2 `/tmp` Symlink & TOCTOU Races (`O_NOFOLLOW`)
`/tmp` is world-writable (`1777`). If a `root` daemon opens a fixed path like `/tmp/mobile-call` with `fopen("/tmp/mobile-call", "w")`, a local unprivileged user can pre-create a symbolic link `/tmp/mobile-call -> /etc/shadow`, tricking `root` into wiping the password file!

**Safe Fix:**
1. Open files in shared directories with `O_NOFOLLOW | O_CLOEXEC` (so the kernel refuses to follow symlinks).
2. When reading a control flag like `/tmp/mobiletrunk-dryrun`, use `lstat()` and verify it is a regular file (`S_ISREG`) **owned by the daemon's own UID** (`st_uid == geteuid()`). Without that UID check, any local user could create `/tmp/mobiletrunk-dryrun` and silently disable real phone calls (a Denial of Service)!

### 4.3 The `umask 077` Silent Outage
When a web UI (`LuCI` / `rpcd`) runs a backend script to regenerate `/etc/asterisk/pjsip_accounts.conf`, `rpcd` executes with `umask 077`, creating the file with mode `0600 root:root`. Because Asterisk runs as user `asterisk`, it cannot read the file—and Asterisk's `#tryinclude` **silently skips** unreadable files, wiping out every phone extension!
**Fix:** Explicitly set `chgrp asterisk` and `chmod 0640` *before* writing secrets and atomically renaming the file into place.

### 4.4 Timing Side Channels (`strcmp` vs. Constant-Time Compare)
Standard `strcmp()` stops on the very first mismatched byte. An attacker measuring tiny response-time differences can guess an API token one byte at a time. Always compare secrets in **constant time**—examining every byte before returning:
```c
int ct_memeq(const uint8_t *a, const uint8_t *b, size_t n) {
    volatile uint8_t diff = 0;
    for (size_t i = 0; i < n; i++) {
        diff |= (uint8_t)(a[i] ^ b[i]);
    }
    return diff == 0;
}
```

> **[Hardware / Hobbyist Track]**
> On your own Linux machine, check `umask` in your shell and inspect `/tmp` permissions with `ls -ld /tmp` (notice the trailing `t` in `drwxrwxrwt` — the sticky bit). You can also test `open(..., O_NOFOLLOW)` against a symlink right in your home directory to watch the kernel return `ELOOP`.

> **[Grad / Honors Extension]**
> Notice that `ct_memeq()` compares fixed-length buffers. If you compare variable-length strings with different lengths, returning early on `len_a != len_b` leaks the secret's length (usually acceptable for fixed-size 32-byte random tokens, but dangerous for user passwords). In addition, compilers can optimize away non-`volatile` loops or branch on the result; production crypto libraries use `CRYPTO_memcmp` or explicit memory barriers (`__asm__ __volatile__("" ::: "memory")`) to guarantee constant-time machine code.

---

## Next Step

1. Answer [check-yourself.md](./check-yourself.md) in your own words.
2. Complete [Lab 02: Toll-Fraud Isolation & Local Security Hardening](../../labs/lab-02-toll-fraud-and-local-security/README.md) to build and verify a dial classifier, constant-time comparator, and `O_NOFOLLOW` file guard.

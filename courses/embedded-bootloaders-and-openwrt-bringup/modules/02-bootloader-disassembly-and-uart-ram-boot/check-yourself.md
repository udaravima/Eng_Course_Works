# Check Yourself — Module 02: Mixed-ISA Bootloader Disassembly, Gated UART Protocols & Safe RAM-Boot

Answer each question in your own words before clicking to reveal the explanation.

---

### Question 1: Secure Boot Scope vs. Factory Recovery Paths
During static analysis of `mtd0` Block B, you find strings like `"HMAC check failed"` and `"descrypt rsa key fail"` alongside eFUSE register reads. Why would stopping there and declaring *"custom RAM-boot is impossible"* be a mistake?

<details>
<summary><strong>Reveal Answer</strong></summary>

Finding cryptographic routines inside a binary only tells you crypto *exists* — not *which execution paths call it*. Tracing the actual call graph from the 1-second `'x'` handler (`0x80000360`) shows it calls `receive_image(0x80080000, 0)` (XMODEM-CRC/1K), checks **only `bgtz $s0`** (`len > 0`), disables interrupts/timers, and executes `jalr 0x80080000` with zero calls into the eFUSE/RSA/AES/HMAC region (`0x800093b0`–`0x800095c4`), which only guards flash-loaded images.
</details>

---

### Question 2: How `serial_tstc()` + `serial_getc()` Create Both a Gate and a Deadlock
Block B's `serial_tstc()` (`0x80001e30`) reads `UART_RBR` (`0xbfbf0000`) *without* checking `UART_LSR.DR` and returns `1` iff `(RBR & 0xff) == 0x5a`; when it returns `1`, `uart_getc_timeout()` immediately calls `serial_getc()` (`0x80001c44`), which loops `while ((LSR & 1) == 0)` with no timeout.
1. Why must every logical byte `b` be sent as `(0x5a, b)`?
2. What happens if an **orphan `0x5a`** arrives with no byte after it — or if a literal **`0x5a`** data byte is the last byte read before the RX FIFO goes empty?

<details>
<summary><strong>Reveal Answer</strong></summary>

1. Without a leading `0x5a`, `serial_tstc()` never returns `1`, so `uart_getc_timeout()` ignores every byte until its timer expires.
2. - **Orphan `0x5a`:** `serial_tstc()` pops `0x5a`, returns `1`, and calls `serial_getc()`, which **spins forever** (`LSR & 1 == 0`) with zero timeout — the router goes completely silent (not even `'C'` or `NAK`).
   - **Literal `0x5a` data byte:** `serial_getc()` pops `0x5a` as data; when the FIFO empties (`LSR.DR == 0`), `RBR` still latches `0x5a`. On the very next `uart_getc_timeout()` call nanoseconds later, `serial_tstc()` reads the latched `0x5a` from `RBR`, returns `1` prematurely, and `serial_getc()` eats the *next* byte's `0x5a` prefix as data — shifting the entire packet by 1 byte!
</details>

---

### Question 3: Pre-Prompt `Zx` Flooding & Missing Header Rejection
Why did sending `Zx` continuously in a `while` loop from power-on cause the router to print `'C'` **once** and then fail every XMODEM packet afterward?

<details>
<summary><strong>Reveal Answer</strong></summary>

Spamming `Zx` before the prompt queues multiple `5a 78` pairs into the 16-byte hardware RX FIFO (`FCR = 0x0f`). The `'x'` prompt consumes **one** `5a 78` pair and enters `xmodemReceive()` (`0x80005d44`), printing `'C'`. Because `xmodemReceive()` at `0x80005d8e` has **no `default:` rejection** for unknown header bytes, it immediately consumes the *next* buffered `5a 78` pair as `xbuff[0] = 'x'` and enters a **132-byte packet-body loop** — misaligning every real XMODEM byte that follows (or hanging forever if `FCR = 0x0f` split a `5a 78` pair).
</details>

---

### Question 4: Hardware Timer & Timeout Arithmetic
Hardware `TIMER1` ticks down at `hbus_MHz / 2` ticks per microsecond, and `uart_getc_timeout(a0)` waits `(hbus_MHz / 2) × a0 × 10,000` ticks (`a0 = 0x64` inside XMODEM). Why did `--probe-eot` (`5a 04`) emit `ACK` at **`+1.01 s`** while a 1-byte `SOH` probe (`5a 01`) emitted `NAK` at **`+2.00 s`**?

<details>
<summary><strong>Reveal Answer</strong></summary>

1. Dividing `(hbus_MHz / 2) × a0 × 10,000` ticks by `(hbus_MHz / 2)` ticks/µs gives `10,000 µs × a0 = 10 ms × a0`. For `a0 = 0x64 = 100`, one timeout is `100 × 10 ms` = **`1.00 s`**.
2. On **`EOT` (`5a 04`)**, `xmodemReceive()` recognizes `0x04` immediately (`0 s`) and calls `flushinput()`, which waits for **one** full `1.00 s` silent timeout before emitting `ACK` (`~1.01 s`).
3. On **1-byte `SOH` (`5a 01`)**, `xmodemReceive()` waits **`1.00 s`** for packet byte #2 to time out, *then* calls `flushinput()` for **another `1.00 s`** of silence before emitting `NAK` (`1.00 s + 1.00 s = 2.00 s`).
</details>

---

### Question 5: Two-Stage Bootstrapping Architecture
At `20 ms` pacing per wire byte/pair, uploading a 6 MiB OpenWrt kernel directly through Block B's `0x5a` XMODEM would take over **66 hours** (`6,291,456 × 2 × 0.020 s`)! How do we reduce that to **a few seconds** without modifying `mtd0`?

<details>
<summary><strong>Reveal Answer</strong></summary>

Use **two-stage bootstrapping**:
1. **Stage 1 (~3–4 seconds):** Upload only **one 128-byte XMODEM packet** (`133` logical bytes) containing a tiny, `0x5a`-free MIPS32 **raw-UART loader** to `0x80080000`. That 128-byte loader takes control of `0xbfbf0000` using standard `LSR & 1` polling (no `0x5a` prefix, no `20 ms` pacing, full `115200`–`921600` baud) to pull a RAM U-Boot or Linux `initramfs` in seconds.
2. **Stage 2 (Remote SSH + `kexec`):** Once proven in RAM, place a compact OpenWrt recovery `initramfs` (`dropbear` SSH + `kexec-tools`) into **one** of the two A/B OS banks so future test kernels transfer over Gigabit Ethernet (`scp`) in `< 1 second` and boot directly from RAM (`kexec -l` / `kexec -e`) while `mtd0` and the backup OS bank remain untouched.
</details>

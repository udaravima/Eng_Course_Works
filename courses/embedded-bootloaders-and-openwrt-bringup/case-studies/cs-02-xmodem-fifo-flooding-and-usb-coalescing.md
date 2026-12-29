# CS-02: Why Every Packet Hung in Silence — Pre-Prompt FIFO Flooding, Missing Header Rejection & `20 ms` Pair Pacing

## 1. Context & Setup

Once `b"Zx"` unlocked the bootloader's XMODEM-CRC `'C'` prompt (`mtd0` Block B @ `0x80005d44`), we wrote an uploader to send a 121-byte unsigned MIPS32 "Hello" stub (`1` XMODEM packet = `133` logical bytes = `266` `0x5a`-prefixed wire bytes) into RAM at `0x80080000`.

## 2. The Symptom

The bootloader printed `'C'` — and then went **100% silent**. Sending Packet 1 produced no `ACK` (`0x06`), no `NAK` (`0x15`), no `CAN` (`0x18`), and not even a second `'C'` across 3 retries (`75 seconds` total):

```text
Press 'x' or 'b' key in 1 secs to enter or skip bootloader upgrade.
C
[+] Bootloader entered XMODEM-CRC receive mode ('C' received)!
[*] Sending 121 bytes in 1 packet(s) (128B, prefix=0x5a, byte_delay=0.00ms)...
[!] Failed to ACK packet 1/1
```

Even a tiny 2-byte `EOT` probe (`5a 04`) hung in total silence for 15 seconds!

## 3. The Misleading Clue

At first, it looked like **our XMODEM CRC-16 polynomial was wrong** or **Block B did not actually use `0x5a` prefixes inside XMODEM**.
- **Why that guess collapsed:** Even if the CRC or packet body were garbage, standard XMODEM times out and replies **`NAK` (`0x15`)** or repeats **`'C'`**. Complete silence for 75 seconds meant the CPU was trapped inside a blocking loop with **no timeout**!

## 4. Telemetry & Ground Truth (Disassembly + 4-Step Bisection)

Auditing the MIPS16e disassembly of `xmodemReceive()` (`0x80005d44`) and running four tiny single-variable probes exposed **two separate root causes**:

### Discovery 1: Spamming `Zx` Before the Prompt Poisoned the 16-Byte RX FIFO
- Our first `wait_for_xmodem_c()` loop wrote `b"Zx"` every `15 ms` starting from power-on — queueing up `8` pairs of `5a 78` in the `16`-byte hardware UART FIFO (`FCR = 0x0f` @ `0x80001c76`).
- The `'x'` prompt popped **1** pair (`5a 78`) and entered `xmodemReceive()`.
- Disassembly of `0x80005d78`–`0x80005d8e` revealed **no `default:` rejection** for unknown start bytes! The leftover `'x'` (`0x78`) bytes in the FIFO fell straight through `0x80005d8e` into `0x80005de0` as **packet byte 0 of a 128-byte packet**, trapping the bootloader in a 132-byte body read (or splitting a `5a 78` pair across `FCR = 0x0f` and hanging `serial_getc()` @ `0x80001c44` forever on an orphan `0x5a`).
- **Proof after switching to passive prompt wait + 1 clean `Zx`:**
  - `--probe-idle` (0 bytes sent after `'C'`): printed `'C'` every **`0.99 s`** like clockwork!
  - `--probe-eot` (`5a 04` after `'C'`): printed `\x06\r\nreceived len=0x00000000\r\n\r\nReceived error.\r\n` at **`+1.01 s`**!

### Discovery 2: Bisecting `1 Byte` vs. `2 Bytes` (`0 ms` vs. `20 ms`)
Even with the clean trigger, the full 133-byte packet at `0 ms` delay still went silent! Instead of guessing across 266 bytes, we bisected inside one boot (`--probe-step`):
- **1 logical byte (`5a 01`, `SOH` only):** Returned **`0x15` (`NAK`) at `+2.00 s`** (`1.00 s` body timeout + `1.00 s` `flushinput()`).
- **2 logical bytes (`5a 01 5a 01` at `0 ms` gap):** **Total silence!**
- **2 logical bytes (`5a 01`, sleep `20 ms`, `5a 01`):** Returned **`0x15` (`NAK`) at `+1.98 s` (2/2 boots)**, while `5 ms` hung (2/2 boots)!

## 5. Root Cause & Fix

1. **Fix 1 (Passive Trigger):** Never transmit before `"bootloader upgrade"` arrives, then send **one** `2`-byte `Zx` trigger so the 16-byte RX FIFO is empty when `'C'` prints.
2. **Update (See [CS-04](./cs-04-fifo-wrap-false-rc-hypothesis-and-l1-cache-incoherency.md)):** Later single-byte testing proved that `20 ms` vs. `5 ms` was actually a **stateful confounder** — `test1` (`Zx` + 2 logical bytes = 6 wire bytes) always stayed below the **8-byte circular RX FIFO wrap**, whereas `test2` immediately hit wire byte 8 (wrapping onto stale `0x5a` in slot 0)! Once we tracked the 8-byte FIFO in `FifoShadowEncoder` ([Module 03](../modules/03-computer-architecture-fifos-caches-and-exceptions/lesson.md)), **no pacing delay was needed at all** — `64/64` XMODEM-1K packets (`65,536 B`) transferred at `0.00 ms` delay (full `115200` baud) with zero retries!

## 6. Try It Yourself

In [Lab 02](../labs/lab-02-gated-xmodem-and-bootloader-sim/README.md), trigger both failure modes on purpose against `bootloader_sim.py` (spamming `Zx` pre-prompt and sending at `0 ms` burst delay), observe the exact internal FIFO/state telemetry, and verify your fix!

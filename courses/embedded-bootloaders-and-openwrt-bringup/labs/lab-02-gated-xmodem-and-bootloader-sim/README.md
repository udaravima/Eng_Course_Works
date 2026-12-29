# Lab 02: Gated UART + XMODEM-CRC Bootloader Simulator & RAM Uploader

> **Goal:** Unlock a behavioral `EN7528` Block B bootloader simulator (`0x5a` `RBR` gate, 16-byte RX FIFO, `1.00 s` down-counter timeout, `flushinput()`, and USB burst coalescing), bisect its silent deadlocks, and upload + execute an unsigned MIPS32 machine-code stub at `0x80080000`.
> **Paired Lesson:** [Module 02: Mixed-ISA Bootloader Disassembly, Gated UART Protocols & Safe RAM-Boot](../../modules/02-bootloader-disassembly-and-uart-ram-boot/lesson.md)
> **Estimated Time:** 75–90 minutes

---

## 1. Before You Begin

- Complete [Module 02](../../modules/02-bootloader-disassembly-and-uart-ram-boot/lesson.md) and [Lab 01](../lab-01-partition-carver-and-cal-auditor/README.md).
- Work inside `./starter/`. Everything uses virtual simulated time (`sim.advance(dt)`), so even `25-second` timeout experiments run in **under `50 milliseconds`** on your laptop!

---

## 2. Lab Architecture

| File | Role | Edit? |
| :--- | :--- | :---: |
| `bootloader_sim.py` | Behavioral simulator of `mtd0` Block B (`serial_init` `FCR=0x0f` 16-byte FIFO, `serial_tstc` `0x5a` `RBR` check without `LSR.DR`, infinite-spin `serial_getc`, `xmodemReceive` without unknown-header rejection, `1.00 s` `flushinput()`, `<15 ms` USB burst drop model, and a delay-slot-accurate **MIPS32 LE CPU interpreter** at `0x80080000`!). | No |
| `xmodem_uploader.py` | **Your workspace.** Implement XMODEM CRC-16 (`0x1021`), `(0x5a, b)` wire encoding, passive prompt trigger, and `20 ms`-paced `0x5a`-free RAM upload. | **Yes** |
| `test_lab.py` | Automated 7-checkpoint test suite covering golden CRCs, 4-step bisection probes, negative fault drills, and live MIPS32 RAM execution. | No |

---

## 3. Step-by-Step Tasks

### Step 1: Run the Starter Baseline
```bash
cd starter
python3 test_lab.py
```
**Checkpoint 1:** `test_lab.py` starts and stops at `TODO 1` (`NotImplementedError: TODO 1: Implement crc16_xmodem`).

---

### Step 2: Implement XMODEM CRC-16 & `0x5a` Wire Framing (`TODO 1` & `TODO 2`)

Open `starter/xmodem_uploader.py`:
1. **`crc16_xmodem(data: bytes) -> int` (`TODO 1`):**
   - Standard CRC-16/XMODEM (initial value `0x0000`, polynomial `0x1021`, big-endian bit-by-bit shift, no reflection).
   - Golden check: `crc16_xmodem(b"123456789") == 0x31C3`.
2. **`encode_wire_pair(byte_val: int) -> bytes` (`TODO 2`):**
   - Return the 2-byte sequence `bytes([0x5A, byte_val & 0xFF])` required by Block B's `serial_tstc()` (`0x80001e30`).

---

### Step 3: Implement Passive Prompt Wait + Single `Zx` Trigger (`TODO 3`)

Implement **`trigger_xmodem_cleanly(sim: BootloaderSim) -> bool`**:
- Advance the simulator in small steps (`sim.advance(0.05)`) and inspect `sim.read_tx()` **passively** (sending **zero** bytes!) until `b"bootloader upgrade"` has appeared in the accumulated boot output.
- Once `"bootloader upgrade"` is seen, send **exactly one** `2`-byte trigger (`encode_wire_pair(ord("x"))`) via `sim.send_rx(...)`, advance `0.05 s`, and verify `'C'` (`0x43`) appears in `sim.read_tx()`.

---

### Step 4: Implement `0x5a`-Free Packet Validation & `20 ms`-Paced Upload (`TODO 4`)

Implement **`upload_single_packet_ram(sim: BootloaderSim, payload: bytes, pair_delay_s: float = 0.020) -> bytes`**:
1. Pad `payload` with `b"\x00"` to `128` bytes (`len(payload) <= 128`).
2. Build the `133`-byte XMODEM-CRC packet:
   `pkt = bytes([SOH, 0x01, 0xFE]) + chunk + struct.pack(">H", crc16_xmodem(chunk))`.
3. **Trap-3 Guard:** Raise `ValueError` if `0x5A in pkt` (remember: a literal `0x5a` data/CRC byte stays latched in `UART_RBR` when the FIFO empties and desynchronizes the next `serial_tstc()`!).
4. Transmit each logical byte `b` in `pkt` as `encode_wire_pair(b)`, advancing virtual time by `pair_delay_s` (`sim.advance(pair_delay_s)`) after **every** pair so pairs never coalesce below `15 ms`.
5. Confirm `ACK` (`0x06`) arrives, wait `pair_delay_s`, send `encode_wire_pair(EOT)` (`0x04`), advance **`1.10 s`** (remember `flushinput()` takes `1.00 s`!), and return all remaining UART output (including the executed MIPS32 banner!).

Run:
```bash
python3 test_lab.py
```
**Checkpoint 2 (Full Pass):**
```text
[PASS] 1/7 XMODEM CRC-16 matches 0x31c3 golden vector & hello stub is 0x5a-free
[PASS] 2/7 Bare 'x' without 0x5a is ignored and boots flash OS
[PASS] 3/7 Passive prompt trigger + idle probe measures 1.00s 'C' heartbeat
[PASS] 4/7 EOT probe returns ACK + 'received len=0x00000000' after 1.00s flushinput()
[PASS] 5/7 Pre-prompt 'Zx' spam reproduces 132-byte FIFO trap / serial_getc deadlock
[PASS] 6/7 0ms burst hangs at byte #2 while 20ms pacing returns clean NAK at +2.00s
[PASS] 7/7 Unsigned MIPS32 stub uploaded & executed @ 0x80080000!
ALL LAB 02 CHECKPOINTS PASSED!
```

---

### Step 5: Break It on Purpose (Reproducing the Real Hardware Incidents)

Inspect checkpoints 5 and 6 in `test_lab.py`, or run tiny experiments in Python:
1. Change `pair_delay_s` from `0.020` to `0.005` (`5 ms`) and inspect `sim.state` — watch it transition to `"DEADLOCK_SERIAL_GETC"` on byte #2, matching the real bench trace from [CS-02](../../case-studies/cs-02-xmodem-fifo-flooding-and-usb-coalescing.md)!
2. Put an uppercase `'Z'` (`0x5a`) inside the banner message of `build_hello_stub()` and disable your `if 0x5A in pkt:` guard — watch `sim.rbr_latch` stay at `0x5a` when the FIFO empties and corrupt the packet CRC!

---

## 4. Common Errors & How to Diagnose Them

| Error / Symptom | Likely Cause | First Diagnostic Check |
| :--- | :--- | :--- |
| `EOT` never returns `ACK` | Only advanced virtual time by `0.05 s` after `EOT` instead of `>= 1.05 s` for `flushinput()` | Check `sim.state` right after sending `EOT` |
| `sim.state == "DEADLOCK_SERIAL_GETC"` | Sent all `266` wire bytes in one `sim.send_rx(...)` call with `0 s` spacing | Send one 2-byte pair per `sim.send_rx(pair)` followed by `sim.advance(pair_delay_s)` |
| `CRC` rejected (`NAK` `0x15` instead of `ACK` `0x06`) | Packed CRC little-endian (`"<H"`) instead of big-endian (`">H"`) | Verify `pkt[-2:] == struct.pack(">H", crc)` |

---

## 5. Tinker & Explore (On Your Own Machine or Hardware)

> **[Hardware / Hobbyist Track]**
> 1. **Modify the MIPS32 Machine Code:** Change the ASCII string or add a second print loop inside `build_hello_stub()` in `xmodem_uploader.py` (keeping all `133` packet bytes free of `0x5a`!) and watch the MIPS32 CPU interpreter in `bootloader_sim.py` execute your custom instructions at `0x80080000`!
> 2. **USB-UART Loopback Coalescing Test (if you own a \$4 CP2102/FT232 adapter):** Bridge `TX` to `RX` on your adapter (unplugged from any router!), send two 2-byte writes spaced by `1 ms`, `5 ms`, and `20 ms`, and timestamp their arrival with `time.perf_counter()` to observe OS/USB frame scheduling firsthand.

---

> **[Grad / Honors Extension] Multi-Packet Stage-1 + `0x5a` Auto-Scrubber**
>
> Arbitrary binary files larger than 128 bytes will inevitably contain literal `0x5a` bytes. Prove why you cannot simply upload an arbitrary multi-kilobyte binary directly through Block B's `0x80001e30` `RBR`-latching XMODEM, and implement a **2-stage solution**:
> 1. Write a small MIPS32 **Stage-1 decoder stub** (`<= 128 B`, zero `0x5a` bytes) that reads an arbitrary byte stream from `0xbfbf0000` checking `(LSR & 1)` *properly* (no `0x5a` gate!) into `0x80100000` and jumps to `0x80100000`.
> 2. Extend `bootloader_sim.py`'s MIPS32 interpreter with `sb` (`0x28`) and `jalr` (`0x00 / funct 0x09`) so Stage 1 loads and executes a Stage-2 payload that *does* contain `'Z'` (`0x5a`) characters!

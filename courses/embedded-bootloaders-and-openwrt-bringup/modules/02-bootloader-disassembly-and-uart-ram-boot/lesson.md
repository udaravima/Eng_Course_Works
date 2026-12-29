# Module 02: Mixed-ISA Bootloader Disassembly, Gated UART Protocols & Safe RAM-Boot

> **Prerequisites:** [Module 01](../01-flash-partitions-and-identity-preservation/lesson.md)
> **Estimated Reading Time:** 55–60 minutes
> **Paired Lab:** [Lab 02: Gated UART + XMODEM-CRC Bootloader Simulator & RAM Uploader](../../labs/lab-02-gated-xmodem-and-bootloader-sim/README.md)
> **Reference Blueprint:** [Hardware & Register Blueprint](../../reference/hardware-blueprint.md)

---

## 1. The Problem & Stakes (Why This Exists)

You have safely backed up every flash partition from Module 01. Now you want to test an open-source kernel **in RAM** so you never risk bricking the flash chip. You connect a 3.3 V USB-to-UART adapter (`GND`, `TX`, `RX`) to the board's 3-pin serial header (`115200 8N1`), power on the router, and see a super promising message:

```text
7528DRAMC V1.8 (0)
Press 'x' or 'b' key in 1 secs to enter or skip bootloader upgrade.
```

You hold down `x` on your keyboard while rebooting. **Nothing happens.** The router ignores you and boots straight into the locked vendor OS, printing `disable serial by default`.

Look at all the wrong guesses an engineer might make right here without reading the hardware and bootloader binary:
- *"The bootloader checks cryptographic signatures on everything, so custom code is impossible."* (**False!**)
- *"The vendor completely disabled UART receive in the bootloader."* (**Half-false — it is gated, not disabled!**)
- *"My USB-UART adapter needs 5 V instead of 3.3 V so the signal is stronger."* (**Dangerous! 5 V can permanently fry 3.3 V SoC pins!**)

When we actually inspect the PCB under a microscope **and** disassemble `mtd0` Block B (`0x80000000`), we uncover a chain of **four concrete mechanisms** — and once we respect all four, the stock bootloader happily accepts our unsigned code into RAM at `0x80080000` and jumps straight to it!

---

## 2. Core Mental Model & Causal Chain

### Layer 1: Mixed-ISA Disassembly (`MIPS32` + `MIPS16e`)

When you open `mtd0_bootloader.bin` Block B (file offset `0x10000`, loaded at virtual address `0x80000000`) in a standard 32-bit MIPS disassembler, half the functions decode cleanly — and the other half look like gibberish!

Why? Because to squeeze DDR setup, flash drivers, XMODEM, and RSA/AES crypto into a tiny **256 KiB** `mtd0` partition, the compiler built most helper functions in **MIPS16e** — a compressed **16-bit** instruction encoding where common instructions take **2 bytes** instead of 4 bytes:

- **MIPS32 mode (bit 0 of PC = `0`):** Every instruction is 4 bytes wide (full 32-bit registers `$zero`..`$ra`).
- **MIPS16e mode (bit 0 of target address = `1`):** Instructions are 2 bytes wide (or 4 bytes when preceded by a `0xf000..0xf7ff` `EXTEND` prefix), using 8 compact register slots (`s0, s1, v0, v1, a0, a1, a2, a3`).
- **`jalx target` (Jump and Link Exchange):** Switches the processor seamlessly between `MIPS32` and `MIPS16e` on a function call, and `jr $ra` switches back when returning!
- **PC-relative literal pools (`lw rx, imm(pc)`):** Because a 16-bit instruction cannot hold a 32-bit MMIO address like `0xbfbf0014`, MIPS16e places 32-bit constants right after the `jr ra` at the end of each small function and loads them relative to `PC & ~3`.

### Layer 2: Separating Flash Secure Boot from Unsigned UART RAM-Boot

Tracing the call graph inside Block B (`0x80000360`) answers the biggest question of the entire port — *"Does the `'x'` prompt enforce cryptographic signatures?"*:

```mermaid
flowchart TD
    Boot["Block B Main\n(0x800004b8)"] --> Prompt["'x' / 'b' Handler\n(MIPS32 @ 0x80000360)"]
    Prompt -->|"No 'x' in 1 sec"| FlashBoot["Load Flash bootram.img\n(0x800077da)"]
    FlashBoot --> Crypto["eFUSE + RSA + AES + HMAC\n(0x800093b0 - 0x800095c4)"]
    Crypto -->|"Valid signature"| NextStage["Run Signed Vendor Bootloader"]

    Prompt -->|"'x' received!"| Xmodem["receive_image(0x80080000, 0)\n(MIPS16e XMODEM-CRC @ 0x80005f10)"]
    Xmodem --> LenCheck{"bgtz s0\n(len > 0?)"}
    LenCheck -->|"len <= 0"| Err["Print 'Received error.'\nFall back to FlashBoot"]
    LenCheck -->|"len > 0 (ZERO crypto!)"| Jump["Mask IRQs & Timers\njalr 0x80080000!"]
```

Look at the actual MIPS32 instructions at `0x800003f0`–`0x80000470`:
1. `receive_image(0x80080000, 0)` (`jalx 0x80005f10`) downloads bytes over XMODEM-CRC/1K straight into RAM at `0x80080000` and returns the byte count in `$v0` (copied to `$s0`).
2. It prints `\nreceived len=0x<8-hex-digits>\n\n`.
3. At `0x80000424`, the **only** check before execution is `bgtz $s0, 0x8000043c` (`if len > 0`)!
4. At `0x8000043c`–`0x80000470`, it disables CPU interrupts (`CP0 Status`), masks interrupt/timer registers (`0xbf8c0300`, `0xbfbf0100`), loads `$v0 = 0x80080000`, and executes **`jalr $v0`**!
5. None of the eFUSE/RSA/AES/HMAC functions (`0x800093b0`–`0x800095c4`) are ever called on this path — they protect *flash-stored* images, leaving factory UART RAM-boot completely unsigned!

### Layer 3: Why Pressing `'x'` Did Nothing — The Hidden `0x5a` (`'Z'`) RX Gate

If `'x'` is active, why did sending `b"x"` over a working 3.3 V UART wire do nothing? Look at the two tiny MIPS16e UART receive functions in Block B:

| Function | Standard UART Driver Behavior | What Block B Actually Executes (`[VERIFIED]`) |
| :--- | :--- | :--- |
| **`serial_tstc()`** (`0x80001e30`)<br>*"Is a byte waiting?"* | Read `UART_LSR` (`0xbfbf0014`); return `(LSR & 0x01) != 0` (`Data Ready`). | Reads `*(0xbfbf0014)` (**throws the value away!**), reads `*(0xbfbf0000)` (`UART_RBR` **without checking `Data Ready`!**), and returns **`1` ONLY if `(RBR & 0xff) == 0x5a` (`'Z'`)**! |
| **`serial_getc()`** (`0x80001c44`)<br>*"Read the byte"* | Spin while `(LSR & 0x01) == 0`, then return `RBR & 0xff`. | Spins **forever with zero timeout** (`beqz v0, 0x80001c44`) until `(LSR & 0x01) != 0`, then pops and returns `RBR`! |

Follow the cause-and-effect chain of those ten instructions:
1. Both the 1-second `'x'` prompt loop and **every single byte read inside XMODEM** call `uart_getc_timeout(ticks)` (`0x80005cbc`).
2. `uart_getc_timeout()` polls `serial_tstc()` (`0x80001e30`) in a tight timer loop:
   - If you send `'x'` (`0x78`), `RBR` holds `0x78 != 0x5a`. `serial_tstc()` returns `0` until the 1-second timer expires!
   - If you send **`"Zx"` (`0x5a, 0x78`)**, `serial_tstc()` pops `0x5a` from `RBR`, sees `0x5a == 0x5a`, returns `1`, and `uart_getc_timeout()` immediately calls `serial_getc()`, which waits `86.8 µs` (one byte time at `115200` baud) and pops `'x'` (`0x78`)!
3. **Crucial consequence:** Because XMODEM itself calls `uart_getc_timeout(0x64)` for *every* header byte, sequence byte, payload byte, CRC byte, and `EOT`, **every logical byte `b` on the wire must be encoded as the 2-byte pair `(0x5a, b)`**!

### Layer 4: Hardware Timer Math & Three XMODEM State-Machine Traps

Even after encoding every byte as `(0x5a, b)`, a naive uploader still hangs in total silence unless you account for **exact timer math** and **three bare-metal traps** in `xmodemReceive()` (`0x80005d44`):

#### Exact Down-Counter Timer Math (`0x80005cbc` & `0x800071b4`)
- Block B reads the system bus speed `hbus_MHz` from `0xbfb00284`. Hardware `TIMER1` (`0xbfbf010c` reload `LDV`, `0xbfbf0110` current value `CVR`) ticks down at **`hbus_MHz / 2` ticks per microsecond** (`500 × hbus_MHz` ticks per millisecond).
- `uart_getc_timeout(a0)` computes `target_ticks = (hbus_MHz / 2) × a0 × 10,000 = (500 × hbus_MHz) × (10 × a0)` → **exactly `10 ms × a0`**.
- Therefore:
  - At the `'x'` prompt (`11` loops of `a0 = 1`? Or `~110 ms` active poll window right after the prompt prints!): you must respond promptly as soon as the prompt appears!
  - Inside XMODEM (`a0 = 0x64 = 100`): `100 × 10 ms` = **exactly `1.00 second`** per byte timeout (that is why idle `'C'` repeats every `0.99–1.00 s`!).
  - On `EOT` (`0x04`) and on packet errors/timeouts, XMODEM first calls `flushinput()` (`0x80005d34`), which runs `uart_getc_timeout(0x64)` **until a full `1.00 s` of silence passes** before sending `ACK` (`+1.00 s`) or `NAK` (`+2.00 s` total after a truncated packet!).

#### The Three XMODEM Traps
1. **Trap 1 — Pre-Prompt `Zx` Spam Floods the 16-Byte FIFO:**
   - Block B enables the 16-byte hardware RX FIFO (`FCR = 0x0f` at `0x80001c76`). If your script spams `Zx` *before* `"bootloader upgrade"` prints, up to 8 pairs of `5a 78` queue up in the FIFO.
   - The `'x'` prompt pops **one** `5a 78` pair and enters `xmodemReceive()`.
   - Inside `xmodemReceive()` (`0x80005d8e`), there is **no `default:` rejection** for unrecognized start bytes! Any byte that isn't `STX (0x02)`, `EOT (0x04)`, or `CAN (0x18)` falls straight through to `0x80005de0` as a **128-byte packet header**, trapping the bootloader in a 132-byte body read (`xbuff[0] = 'x'`)!
   - Worse: if `FCR = 0x0f` resets the FIFO right between `0x5a` and `0x78`, leaving an **orphan `0x5a`** at the end, `serial_tstc()` returns `1` and `serial_getc()` **spins forever with zero timeout**!
   - **Rule:** Listen **100% passively** until `"bootloader upgrade"` arrives, then send **one** `2`-byte `Zx` trigger.
2. **Trap 2 — Back-to-Back Burst Coalescing (`20 ms` Pacing):**
   - Because `serial_tstc()` hammers `UART_RBR` (`0xbfbf0000`) every ~50 nanoseconds without checking `LSR.DR`, back-to-back multi-pair bursts (`0 ms` or coalesced `5 ms` USB frames from a `CP2102` bridge) drop/desync on the second pair and deadlock `serial_getc()`.
   - Spacing wire pairs/bytes by **`15–20 ms`** forces clean discrete frames and succeeds `100%` reliably — uploading a 1-packet (`133` logical bytes) Stage-1 bootstrap stub in **~2.7–4.0 seconds**.
3. **Trap 3 — Literal `0x5a` Payload Latching:**
   - When the RX FIFO becomes empty (`LSR.DR == 0`), `UART_RBR` still holds the *last* byte popped. If a data byte or CRC byte inside your Stage-1 packet happens to equal **`0x5a`**, `serial_getc()` pops `0x5a`, and 100 nanoseconds later the *next* `serial_tstc()` reads `RBR`, sees the latched `0x5a` while the FIFO is empty, returns `1` early, and causes `serial_getc()` to eat the *next* byte's `0x5a` prefix as data!
   - **Rule:** Keep your tiny 128-byte Stage-1 bootstrap stub **100% free of `0x5a` bytes** (including its 2-byte CRC-16!).

### Layer 5: Two-Stage Safe Remote RAM-Boot (`Stage-1 Stub` → `SSH + kexec`)

Why not put an SSH server inside `mtd0`? Because `mtd0` is only **256 KiB** (shared with DDR3 training), while an Ethernet DMA driver + switch DSA driver + TCP/IP stack + cryptographic SSH daemon (`Dropbear`) takes several megabytes! Instead, use a clean two-stage architecture:

1. **Stage 1 (Zero Flash Writes — 3-Second UART Bootstrap):** Use `'x'` (`0x5a`-prefixed, `20 ms`-paced) to upload just **1 XMODEM packet (128 bytes)** containing a `0x5a`-free MIPS32 **raw-UART loader** at `0x80080000`. That 128-byte stub polls `LSR & 1` *properly* (no `0x5a` gate, no `20 ms` delay, full `115200`+ baud) to pull a RAM **U-Boot** (for fast Ethernet TFTP) or an OpenWrt `initramfs` kernel into RAM in seconds.
2. **Stage 2 (Remote SSH + `kexec` From One OS Bank):** Once OpenWrt `initramfs` (`dropbear` + `kexec-tools` + `mtd-utils`) is proven in RAM, flash it into **one** of the two 41.5 MiB OS banks (keeping `mtd0` and the other OS bank untouched). From then on, test every new kernel remotely over Ethernet in RAM:
   ```bash
   scp openwrt-en7528-initramfs-kernel.bin root@192.0.2.1:/tmp/test.bin
   ssh root@192.0.2.1 'kexec -l /tmp/test.bin && kexec -e'
   ```

---

## 3. Worked Example: Bisecting a Silent Bootloader in Four Probes

Suppose an XMODEM upload fails silently (`Failed to ACK packet 1/1` with zero bytes returned). Instead of guessing blindly, watch how a **4-step bisection ladder** isolates every single variable in under a minute:

| Probe | Wire Bytes Sent After `'C'` | What the Bootloader Does Internally | Exact Observed Output & Timestamp | What It Proves |
| :--- | :--- | :--- | :--- | :--- |
| **1. `--probe-idle`** | *(0 bytes — complete silence)* | `uart_getc_timeout(0x64)` expires every `1.00 s` and re-sends `'C'` (`0x43`) up to 32 times. | `[+0.99s] 'C'`, `[+1.98s] 'C'`, `[+2.97s] 'C'` | Trigger was clean (no leftover `Zx` in FIFO!), and `0x64` timeout = **`1.00 s`**. |
| **2. `--probe-eot`** | `5a 04` (`1` logical byte: `EOT`) | Pops `5a` (`tstc=1`), pops `04` (`getc=EOT`), runs `flushinput()` (`1.00 s`), sends `ACK` (`0x06`), returns `len=0`. | `[+1.01s] \x06\r\nreceived len=0x00000000\r\n\r\nReceived error.\r\n` | `0x5a` prefix works inside XMODEM, and `flushinput()` adds **`+1.00 s`** before `ACK`. |
| **3. `1B SOH`** | `5a 01` (`1` logical byte: `SOH`) | Enters 132-byte body loop (`0x80005e0e`), times out at `+1.00 s`, runs `flushinput()` (`+1.00 s`), sends `NAK` (`0x15`). | `[+2.00s] \x15` (`NAK`) | `SOH` framing works; incomplete packet returns `NAK` at **`+2.00 s`**. |
| **4. `2B` (`0 ms` vs `20 ms`)** | `5a 01 5a 01` (`0 ms` gap) vs.<br>`5a 01` → sleep `20 ms` → `5a 01` | `0 ms` drops/coalesces byte 4 and hangs `serial_getc()` forever; `20 ms` reads both bytes cleanly and times out on byte 3. | `0 ms`: *(total silence > 4 s)*<br>`20 ms`: `[+1.98s] \x15` (`NAK`) | Proves **`20 ms` inter-pair pacing** eliminates the `serial_getc()` deadlock! |

### Assembling a `0x5a`-Free 121-Byte MIPS32 Little-Endian Hello Stub

Once 1-packet XMODEM works, what does our first unsigned RAM payload at `0x80080000` look like? Just 16 MIPS32 instructions (`64` bytes of code + `57` bytes of ASCII string = `121` bytes, padded with `0x00` to `128` bytes):

```text
VA          Little-Endian  MIPS32 Instruction         Purpose
0x80080000: bf 00 08 3c    lui   $t0, 0xbfbf          ; $t0 = TC3162 UART MMIO base (0xbfbf0000)
0x80080004: 08 80 09 3c    lui   $t1, 0x8008
0x80080008: 40 00 29 25    addiu $t1, $t1, 0x40       ; $t1 = banner string @ 0x80080040
0x8008000c: 00 00 2a 91    lbu   $t2, 0($t1)          ; loop: load next ASCII byte
0x80080010: 08 00 40 11    beq   $t2, $zero, +8       ; if '\0', jump to halt @ 0x80080034
0x80080014: 00 00 00 00    nop                        ; MIPS branch delay slot
0x80080018: 14 00 0b 8d    lw    $t3, 0x14($t0)       ; wait_tx: read UART_LSR (0xbfbf0014)
0x8008001c: 20 00 6b 31    andi  $t3, $t3, 0x20       ; check bit 5 (THRE = TX Holding Reg Empty)
0x80080020: fd ff 60 11    beq   $t3, $zero, -3       ; spin until THRE != 0
0x80080024: 00 00 00 00    nop
0x80080028: 00 00 0a ad    sw    $t2, 0x00($t0)       ; write byte to UART_THR (0xbfbf0000)
0x8008002c: 03 00 02 08    j     0x8008000c           ; repeat loop
0x80080030: 01 00 29 25    addiu $t1, $t1, 1          ; delay slot: advance pointer!
0x80080034: 0d 00 02 08    j     0x80080034           ; halt cleanly
```

Check the whole 133-byte XMODEM packet (`01 01 fe` + `128 B` + big-endian CRC-16 `0x1af5`): **zero bytes equal `0x5a`** (`'Z'`, even in the uppercase banner string — we avoid the letter `'Z'`)!

---

## 4. Common Traps & Counterintuitive Behavior

| Trap | What It Looks Like | What Actually Happens | How to Avoid It |
| :--- | :--- | :--- | :--- |
| **Assuming "TX prints text" means "RX wire is connected"** | Boot log prints crisply at `115200 8N1`, yet keypresses never register. | `TX` and `RX` are independent traces; an open `1 kΩ` series resistor or cracked jumper on `RX` leaves `TX` 100% normal. | Power off and test multimeter continuity (`Ω`) from your USB-UART `TX` pin all the way across the board's `RX` series resistor. |
| **Spamming interrupt keys before the prompt** | Script sends `Zx` in a tight `while` loop from `t = 0`, receives `'C'`, and then every packet fails to ACK. | Extra `Zx` bytes sit in the 16-byte RX FIFO; `xmodemReceive()` lacks a `default:` header reject and treats `'x'` as packet byte 0 (or deadlocks `serial_getc()` on a split `0x5a`). | Wait **passively** for the prompt substring (`"bootloader upgrade"`), then send **one** `Zx` trigger. |
| **Retrying XMODEM faster than `2 × timeout`** | Sender retries every `1.0 s` and never sees `NAK`. | `xmodemReceive()` waits `1.00 s` for packet timeout **plus** `1.00 s` inside `flushinput()` (`2.00 s` total) before emitting `NAK`; retrying at `1.0 s` keeps resetting `flushinput()` forever! | Measure the silicon's exact `'C'` interval first (`--probe-idle`) and set host ACK/NAK wait ≥ `3–5 × T_timeout`. |
| **Putting `'Z'` (`0x5a`) inside a Stage-1 stub** | Packet hangs midway through upload even with `20 ms` pacing! | Literal `0x5a` stays latched in `UART_RBR` when the FIFO empties, tricking `serial_tstc()` (`0x80001e30`) into triggering `serial_getc()` without a new `0x5a` prefix. | Audit all 133 bytes of your Stage-1 XMODEM packet (`0x5a not in pkt`); tweak NOPs/padding if CRC-16 happens to contain `0x5a`. |

---

> **[Hardware / Hobbyist Track] Bench Checklist for Unlocking a Gated Bootloader**
>
> When testing a real `EN7528` / `TC3162` board on your bench (see [reference/reproduction-cookbook.md](../../reference/reproduction-cookbook.md) for full scripts):
> 1. **Verify 3.3 V & Series Resistors First:** With power **off**, confirm `GND` continuity and measure the series resistors adjacent to the 3-pin UART header (`typically 1 kΩ` on `TX` and `RX`). With power **on**, verify idle `TX` sits near `3.3 V` — never connect `VCC`.
> 2. **Run the 4-Step Probe Ladder Before Any Big Upload:**
>    - `--probe-idle` → confirm `'C'` repeats every `~0.99 s`.
>    - `--probe-eot` → confirm `0x06` (`ACK`) + `received len=0x00000000` at `+1.01 s`.
>    - `--probe-step` → confirm `20 ms` pair pacing returns `0x15` (`NAK`) on a 2-byte partial packet.
>    - `--test-hello` → confirm unsigned MIPS32 execution at `0x80080000`!

---

> **[Grad / Honors Extension] MIPS 1004Kc Split I/D Cache Coherency on `jalr 0x80080000`**
>
> Look closely at Block B's jump sequence (`0x8000043c`–`0x80000474`) and MIPS virtual address segments:
> - On 32-bit MIPS, physical RAM `0x00080000` appears simultaneously in **two** kernel virtual segments:
>   - **`KSEG0` (`0x80000000`–`0x9fffffff`):** Unmapped, **cached** (controlled by `CP0 Config` bits `2:0`, field `K0`).
>   - **`KSEG1` (`0xa0000000`–`0xbfffffff`):** Unmapped, **uncached** (`MMIO` like `0xbfbf0000` lives here so every `lw`/`sw` hits the hardware bus directly).
> - The `MIPS 1004Kc` core has a **split Harvard L1 cache**: a `32 KiB` 4-way set-associative **Data Cache (D-cache)** and a separate `32 KiB` 4-way **Instruction Cache (I-cache)** (`32`-byte lines), backed by a unified `256 KiB` L2 cache.
> - Inside `receive_image()`, the copy callback (`0x80005bd0`) writes your uploaded code to **`0x80080000` (`KSEG0`)** using `sb` (store byte), and `0x80000470` jumps straight to `0x80080000` (`jalr $v0`) **without executing `CACHE` writeback or `SYNCI` instructions**!
> - **When does it work immediately vs. need eviction?**
>   - In single-core early boot (`Block A @ 0xbfc00270`), if `CP0 Config.K0 == 2` (*uncached*), `sb` writes straight to DRAM and `jalr` fetches straight from DRAM — zero hazard!
>   - If `CP0 Config.K0 == 3` or `5` (*write-back cached*), those 128 bytes sit dirty inside 4 lines of the **D-cache**, while the **I-cache** misses to L2/DRAM and fetches stale zeros (`0x00000000` = `nop` sled, or old data)!
>   - **Two principled fixes:** (1) Pad a single-stage payload to `≥ 64 KiB` (`2 × 32 KiB` D-cache size) with trailing zeros so sequential `sb` stores naturally evict the dirty lines at `0x80080000` out of the 4-way D-cache into unified L2/DRAM before `jalr`; **or** (2) inside your Stage-1 loader, execute proper `MIPS32r2` `synci 0($a0)` / `cache` loops across Stage 2's load range `[0x80100000 .. 0x80100000 + len)` before jumping to Stage 2!

---

## Next Steps

1. Check your understanding of mixed-ISA disassembly, `0x5a` `RBR` gating, timer math, and XMODEM traps in [check-yourself.md](./check-yourself.md).
2. Debug and run a full simulated `0x5a`-gated bootloader RAM upload in [Lab 02](../../labs/lab-02-gated-xmodem-and-bootloader-sim/README.md).

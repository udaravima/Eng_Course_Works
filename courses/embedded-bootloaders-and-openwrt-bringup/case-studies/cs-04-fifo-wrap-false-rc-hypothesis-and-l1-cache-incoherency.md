# CS-04: The False RC-Filter Hypothesis, the 8-Byte FIFO Wrap, and the Write-Back L1 Cache Exception

## 1. Context & Setup

After solving pre-prompt FIFO flooding in [CS-02](./cs-02-xmodem-fifo-flooding-and-usb-coalescing.md), our `0x5a`-prefixed uploader still failed whenever it tried to send a full 133-byte XMODEM packet to the `EN7528` (`MIPS 1004Kc`) bootloader (`mtd0` Block B). Even pacing every single wire byte by `20–25 ms` still wedged the router on Packet 1!

This case study documents **two consecutive real-world breakthroughs** from the same bench session:
1. How a single 5-second **order-swap A/B control test** falsified a convincing electrical hypothesis and exposed an **8-byte circular UART RX FIFO wrap**.
2. How an already-working XMODEM transfer (`received len=0x00000080`) silently jumped back to Stage-1 because of **MIPS Harvard L1 write-back cache incoherency** and the `0x80000180` exception vector.

---

## 2. Part 1 — The False Electrical Hypothesis vs. The 8-Byte Circular FIFO Wrap

### The Symptom
Pacing single bytes by `25 ms`, we sent a 2-part pulse probe after `'C'`:
- **Test 1:** `5a 01`, `5a fe` (`0xfe` has a `17.4 µs` 2-bit low pulse at `115200` baud) → **PASSED** (`NAK` at `+1.98 s`).
- **Test 2:** `5a 01`, `5a ff` (`0xff` has only an `8.68 µs` 1-bit START pulse) → **HUNG in silence**, then immediately unstuck when we sent one bare `0x00` (`78 µs` low pulse)!

### The Misleading Clue
It looked like a textbook **hardware signal-integrity bug**: the `1 kΩ` series resistor on the router's `RX` pin plus stray PCB capacitance formed an RC low-pass filter that rounded off `0xff`'s narrow `8.68 µs` pulse!
- **Hardware check:** We physically replaced the `1 kΩ` SMD series resistor on `RX` with `300 Ω` (cutting the RC time constant by `3.3×`) and re-ran the exact same probe. **Result: identical failure on Test 2!**

### The Ground-Truth Experiment (Order-Swap Control)
We changed **nothing** except swapping the order of Test 1 and Test 2 (`0xff` first, `0xfe` second):
```text
[*] pulse-test 1 (FIRST): sending SOH + 0xff (ONLY 8.68us 1-bit start pulse)...
    [0xff +1.98s] hex=15 text=b'\x15'
[*] pulse-test 2 (SECOND): sending SOH + 0xfe (17.4us 2-bit low pulse)...
    [0xfe] (silence for 3.5s)
    [unstick-00 +2.00s] hex=15 text=b'\x15'
```
`0xff` **passed cleanly** as Test 1, and `0xfe` **failed** as Test 2! The electrical theory died in 5 seconds.

### Root Cause #1: Circular 8-Byte RX FIFO Stale-`0x5a` Aliasing
Counting total wire bytes sent since boot (including the 2-byte `Zx` trigger) across **all five** prior bench runs revealed a crystal-clear pattern:

| Run | Wire Bytes Sent Since Boot (`Zx` + payload) | Outcome |
| :--- | :---: | :--- |
| `--probe-eot` (`Zx` + `5a 04`) | `4` | **PASS** |
| `--probe-step` v1 `step1` (`Zx` + `5a 01`) | `4` | **PASS** |
| `--probe-pulse` Test 1 (`Zx` + `5a 01 5a XX`) | `6` | **PASS** |
| `--probe-step` v1 `step2` (`+ 5a 01 5a 01`) | **`8`** | **HANG** |
| `--probe-pulse` Test 2 / `--probe-step` v3 `step1` | **`10`** | **HANG** (unstuck by 1 bare `0x00`) |

The `TC3162` UART RX FIFO is an **8-byte circular buffer** (`fifo[0..7]`) that is **not** reset between `Zx` and `'C'`. On wire byte `8`, `tail` wrapped back to **slot `0`**, which still held the stale **`0x5a`** from `Zx`! Because `serial_tstc()` (`0x80001e30`) reads `RBR` without checking `LSR.DR`, it immediately read stale `fifo[0] == 0x5a`, returned `1`, and entered blocking `serial_getc()`. Sending another `0x5a` threw the entire byte stream off by 1 byte!

### Fix #1 (`FifoShadowEncoder`)
We added a 10-line 8-byte shadow tracker (`FifoShadowEncoder(depth=8)`, seeded with `Zx` in slots `0..1`, `tail = 2`). Whenever `fifo[tail] == 0x5a`, the uploader **omits** the `0x5a` prefix and sends only the raw data byte `b`.

**Immediate result (very first run, twice in a row):**
```text
[pkt1] 133 logical B -> 240 wire B (skipped 26 stale-0x5a prefixes)
[rx @+0.00s] 0x06 ('.')
[eot rx @+0.99s] 0x06 ('.')
received len=0x00000080
```
Even better: with `FifoShadowEncoder`, **no `20 ms` pacing was needed at all** — `64/64` XMODEM-1K (`STX`, `1024 B`) packets later transferred at **`0.00 ms` delay (full `115200` baud) with zero NAKs and zero retries!**

---

## 3. Part 2 — The Ghost Stage-1 Restart (Write-Back L1 Cache Incoherency)

### The Symptom
Right after `received len=0x00000080`, instead of printing our stub's `"HELLO FROM UNSIGNED RAM"` banner, the router immediately printed:
```text
received len=0x00000080

Press 'x' or 'b' key in 1 secs to enter or skip bootloader upgrade.
```
Notice what was **missing**: it did **not** print `QFP IC / DDR3 init`! The chip had **not** rebooted — it had jumped back to the start of Block B!

### Telemetry & Disassembly Ground Truth
Checking Block A (`0xbfc009b4–0xbfc009c8`) and Block B (`0x80000000–0x80000474`) exposed the exact 4-step architectural chain:
1. Block A sets **`CP0.Config.K0 = 3/5` (cacheable write-back)** before entering Block B.
2. XMODEM copied our `128`-byte stub into cached `KSEG0` (`0x80080000`), leaving all 4 cache lines **dirty in the `32 KiB` L1 Data Cache**.
3. Block B executed `jalr 0x80080000` (`0x80000470`) with **zero `CACHE`/`SYNCI` instructions**, so the **L1 Instruction Cache** fetched uninitialized DRAM garbage at `0x00080000`.
4. Executing garbage threw a synchronous MIPS exception (`BEV = 0` → **`0x80000180`**). Because Block B's `0x80000000..0x8000027c` is all `0x00000000` (`nop`), the CPU slid down 64 `nop`s directly into Block B's `_start` (`0x80000280`) and re-printed `"Press 'x' or 'b' key..."`!

### Fix #2 (Capacity Eviction into Unified L2)
Because the `MIPS 1004Kc` has a `32 KiB` (4-way) L1 D-Cache backed by a **unified `256 KiB` L2 Cache**, padding the upload to **`64 KiB` (`--pad 65536 --1k --byte-delay 0`)** evicted all 4 ways of the L1 D-Cache into unified L2 in ~10 seconds:
```text
[*] Sending 65536 bytes in 64 packet(s) (1024B, prefix=0x5a, fifo_shadow=8, byte_delay=0.00ms)...
    sent 64/64 packets
[+] EOT ACKed! Transfer complete.
received len=0x00010000

*** HELLO FROM UNSIGNED RAM @0x80080000 (EN7528) ***
```
**Unsigned bare-metal MIPS32 execution in RAM — with zero flash writes!**

---

## 4. Try It Yourself

In [Lab 03](../labs/lab-03-fifo-shadow-and-cache-coherency/README.md), reproduce **both** failures locally in Python: watch a naive uploader wedge on wire byte 8 of an 8-byte circular FIFO, run the order-swap control test, watch a `128 B` stub trigger the `0x80000180` exception sled on a simulated 4-way write-back L1 cache, and fix it via both `64 KiB` capacity eviction and explicit `Hit_Writeback_D` / `Hit_Invalidate_I` cache maintenance!

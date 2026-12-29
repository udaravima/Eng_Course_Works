# Module 03: Computer Architecture in Action — Hardware FIFOs, Harvard Split Caches & Exception Vectors

> **Estimated Time:** 60–75 minutes
> **Prerequisites:** [Module 02](../02-bootloader-disassembly-and-uart-ram-boot/lesson.md) (UART MMIO registers, XMODEM-CRC framing, and RAM-boot basics)
> **Paired Lab:** [Lab 03: Circular RX FIFO Shadow & Harvard L1/L2 Cache Coherency Simulator](../../labs/lab-03-fifo-shadow-and-cache-coherency/README.md)

---

## 1. Why Should You Care? (Two Mysteries That Only Computer Architecture Solves)

Imagine you just solved the hidden `0x5a` (`'Z'`) serial gate from Module 02. Your bootloader enters XMODEM receive mode and prints `'C'`. Now two bizarre things happen on real hardware:

1. **Mystery 1 — The 8-Byte Wall:** Sending 2 logical bytes (`5a 01 5a fe` after `Zx`) works every single time. Sending 4 logical bytes — or sending a second test right after `NAK` — freezes the CPU forever in total silence. Swapping resistors on the circuit board changes **nothing**. Why does the exact same serial port work for 6 bytes and lock up on byte 8?
2. **Mystery 2 — The Ghost Reboot:** Once you solve Mystery 1, all `128` bytes of your tiny program transfer with `ACK` (`0x06`) and zero errors. The bootloader prints `received len=0x00000080` and jumps straight to your code at `0x80080000`. Instead of running your program, the router **silently restarts Stage-1** (`Press 'x' or 'b' key...`) — without resetting RAM or running DDR initialization!

Neither bug is in your Python script, and neither bug is a bad wire. Both come straight from **how real CPUs and hardware peripherals are built inside silicon**:
- **Hardware circular FIFOs** and what happens when software reads an empty receive register.
- **Harvard split L1 caches** (separate Instruction Cache and Data Cache) running in **write-back** mode.
- **CPU exception vectors** (`0x80000180`) when a processor tries to execute garbage bytes as machine code.

---

## 2. Hardware Circular FIFOs & Stale-Slot Aliasing

### What is a Hardware FIFO?
A **FIFO** (*First-In, First-Out* queue) inside a UART chip is a tiny hardware ring buffer — just a fixed array of `D` byte slots (for example, `D = 8` bytes) with two small counters:
- **`head` (write pointer):** Where the UART hardware stores the next arriving byte from the wire.
- **`tail` (read pointer):** Which slot the CPU reads when it loads `RBR` (Receive Buffer Register, `0xbfbf0000`).

When `head == tail`, the FIFO is **empty** (`LSR.DR == 0`). When a new byte arrives from the serial wire, hardware writes it into `fifo[head]`, increments `head = (head + 1) % D`, and sets `LSR.DR = 1`. When the CPU reads `RBR` while `LSR.DR == 1`, hardware returns `fifo[tail]` and increments `tail = (tail + 1) % D`.

### What Breaks When Software Skips Checking `LSR.DR`?
In a well-written driver, the CPU checks `LSR & 0x01` (`DR` = Data Ready) **before** reading `RBR`.
But in our `EN7528` Block B bootloader (`serial_tstc()` at `0x80001e30`), the firmware reads `RBR` **even when the FIFO is empty** (`LSR.DR == 0`), and checks whether `(RBR & 0xff) == 0x5a`!

Here is the hardware trap: **hardware does not erase old bytes in the ring buffer after they are read.** Reading `RBR` when the FIFO is empty simply returns whatever **stale byte** is still sitting in `fifo[tail]` from `D = 8` wire bytes earlier!

```text
FIFO after power-on (all zeros, D = 8):
Slot:   [0]   [1]   [2]   [3]   [4]   [5]   [6]   [7]
Data:   0x00  0x00  0x00  0x00  0x00  0x00  0x00  0x00
         ^ head = tail = 0

After sending 'Zx' (5a 78), SOH (5a 01), seq (5a 01), ~seq (5a fe) = 8 wire bytes:
Slot:   [0]   [1]   [2]   [3]   [4]   [5]   [6]   [7]
Data:  [0x5a] 0x78  0x5a  0x01  0x5a  0x01  0x5a  0xfe
         ^ head = tail = 0   <-- WRAPPED BACK TO SLOT 0!
```

### Trace the Causal Chain Step by Step
1. On wire bytes `0..7`, `tail` moves through slots `0 → 1 → 2 → 3 → 4 → 5 → 6 → 7 → 0`.
2. Right after byte `7` (`0xfe`) is read, the FIFO is **empty** (`head == tail == 0`).
3. `xmodemReceive()` asks for the next byte by calling `serial_tstc()`.
4. `serial_tstc()` blindly reads `RBR` without checking `LSR.DR`. Hardware returns **`fifo[0] == 0x5a`** — the **stale `'Z'`** from `Zx` 8 bytes ago!
5. `serial_tstc()` sees `0x5a` and immediately returns `1`, **falsely believing the host already sent a fresh `0x5a` prefix**.
6. `uart_getc_timeout()` jumps straight into `serial_getc()` (which *does* wait on `LSR.DR == 1`, with **no timeout**).
7. Meanwhile, a naive uploader has no idea this happened, so it sends `(0x5a, data_byte)`:
   - `serial_getc()` eats the `0x5a` as the **data byte**!
   - Then `data_byte` arrives and gets dropped by `serial_tstc()` (unless it equals `0x5a`), which advances `tail` onto **slot 2** — another stale `0x5a`!
   - `serial_tstc()` false-triggers **again**, enters `serial_getc()`, and **hangs forever** waiting for one more byte!

### The Deterministic Fix: Shadow-Tracking the Hardware FIFO
Because the hardware ring buffer is completely deterministic (`D = 8`, starts all `0x00`, and is not reset between `Zx` and `'C'`), the host uploader can maintain an exact 8-byte shadow copy `fifo[0..7]` and pointer `tail`:

- **Before sending logical byte `b`:**
  - **If `fifo[tail] == 0x5a`:** The CPU has *already* seen the stale `0x5a` and is waiting in `serial_getc()`. Send **only `b`** (1 wire byte — omit the `0x5a` prefix!), update `fifo[tail] = b`, and advance `tail = (tail + 1) % 8`.
  - **Otherwise (`fifo[tail] != 0x5a`):** Send `0x5a` (update `fifo[tail] = 0x5a`, advance `tail`), then send `b` (update `fifo[tail] = b`, advance `tail`).

With this 10-line shadow model, we no longer need any artificial `20 ms` delay at all — **64 full 1 KB XMODEM packets (`65,536 B`) transfer at full `115200` baud (`0.00 ms` delay) with zero NAKs and zero retries!**

> **[Hardware / Hobbyist Track]**
> Why did our earlier probe *look* like `20 ms` vs. `5 ms` pacing mattered? Because `test1` (`Zx` + `5a 01 5a 01`) was only **6 wire bytes total** (`tail = 6`, where `fifo[6] == 0x00`), so `test1` always passed; `test2` immediately hit wire byte **8** (`tail = 0`, where `fifo[0] == 0x5a`), so `test2` always wedged — regardless of delay or resistor value! Flipping the test order (`0xff` first, `0xfe` second) immediately proved the failure was **position-dependent (stateful)**, not pulse-width-dependent (electrical).

---

## 3. CPU Memory Hierarchy & Harvard Split L1 Caches

Now suppose all 128 bytes of your MIPS32 program arrive at `0x80080000` with `ACK`, and the bootloader executes `jalr 0x80080000`. Why didn't your program run?

### Why CPUs Have Split L1 Caches (Harvard Architecture)
Main RAM (`DDR3`) is huge (`512 MB`), but slow (~50–80 nanoseconds per access). A `900 MHz` CPU executes an instruction every `1.1` nanoseconds — waiting on DDR3 for every instruction and every data load would stall the processor 98% of the time.

To run at full speed, modern processors place tiny, ultra-fast SRAM **caches** between the CPU core and main RAM. Inside the `EN7528` (`MIPS 1004Kc`), the memory hierarchy looks like this:

```text
                       +-----------------------+
                       |   MIPS 1004Kc Core    |
                       |       (900 MHz)       |
                       +-----+-----------+-----+
             Instruction     |           |    Data Loads &
             Fetches (PC)    |           |    Stores (sw/sb)
                             v           v
              +------------------+   +------------------+
              |   L1 I-Cache     |   |   L1 D-Cache     |
              |  32 KiB, 4-way   |   |  32 KiB, 4-way   |
              |  32 B line size  |   |  32 B line size  |
              |   (Read-Only)    |   |  (Write-Back!)   |
              +--------+---------+   +---------+--------+
                       |                       |
                       +-----------+-----------+
                                   |
                                   v
                       +-----------------------+
                       |   Unified L2 Cache    |
                       |  256 KiB, 8-way, 32B  |
                       +-----------+-----------+
                                   |
                                   v
                       +-----------------------+
                       |   Main RAM (DDR3)     |
                       |       512 MiB         |
                       +-----------------------+
```

Look closely at the **split** at Level 1:
- **L1 I-Cache (Instruction Cache):** Feeds instructions to the CPU's fetch unit. It is read-only — it **never** snoops normal data writes (`sb`/`sw`) sitting inside L1 D-Cache on classic MIPS cores!
- **L1 D-Cache (Data Cache):** Handles `lw`/`sw`/`sb` data reads and writes.
- **Unified L2 Cache:** Shared by *both* L1 I-Cache and L1 D-Cache. Anything written back out of L1 D-Cache into L2 becomes immediately visible to L1 I-Cache!

### Write-Through vs. Write-Back Caching
When the CPU stores a byte to cached memory (`KSEG0`, addresses `0x80000000–0x9fffffff`):
- **Write-Through:** Every store goes to L1 D-Cache *and* immediately to L2/DRAM. Slower, but L2/DRAM always has the latest bytes.
- **Write-Back (`CP0 Config.K0 = 3` or `5`):** Every store updates **only L1 D-Cache** and marks that 32-byte cache line **dirty**. The data is **not** written to L2 or DRAM until either:
  1. Software runs an explicit cache-maintenance instruction (`CACHE Hit_Writeback_D` / `SYNCI`), **or**
  2. That cache line is **evicted** (pushed out) because newer data fills all 4 ways of the same cache set.

### Concrete Address Math for the `EN7528` (`32 KiB`, 4-way, `32 B` Line)
Let's slice a 32-bit physical address into its three cache fields:
- **Line size** = `32 bytes` = $2^5$ → **Offset = `5` bits** (bits `[4:0]`).
- **Number of lines** = `32,768 / 32` = `1,024` lines.
- **Associativity** = `4` ways → **Number of sets** = `1,024 / 4` = `256` sets = $2^8$ → **Set Index = `8` bits** (bits `[12:5]`).
- **Tag** = remaining `32 - 8 - 5` = **`19` bits** (bits `[31:13]`).
- **Way size (stride between addresses mapping to the exact same set)** = `256 sets × 32 B` = **`8,192 bytes` (`8 KiB`, `0x2000`)**!

```text
31                        13 12         5 4        0
+---------------------------+------------+----------+
|         Tag (19b)         | Index (8b) | Off (5b) |
+---------------------------+------------+----------+
                                 |
                    256 sets x 4 ways x 32 B = 32 KiB
                    Same set repeats every 0x2000 (8 KiB)
```

### What Happened to Our 128-Byte Stub at `0x80080000`?
1. Block A enabled write-back caching (`mtc0` setting `CP0.Config.K0 = 3/5` at `0xbfc009c8`).
2. XMODEM copied our `128`-byte program into cached `0x80080000..0x8008007f` (sets `0, 1, 2, 3` of L1 D-Cache, **1 way out of 4**). All 4 lines stayed **dirty inside L1 D-Cache**.
3. Block B jumped directly via `jalr 0x80080000` (`0x80000470`) with **zero `CACHE` or `SYNCI` instructions**!
4. The **L1 I-Cache** missed on `0x80080000`, asked **L2 / DDR3** for `0x00080000`, and received **uninitialized DRAM garbage** — completely blind to the 128 bytes sitting dirty in L1 D-Cache!

### How Padding to `64 KiB` (`--pad 65536`) Solved It Without Changing the Bootloader
Look at the cache stride we just calculated (`8 KiB` per way):
- Writing `0x80080000..0x8008ffff` (`65,536` bytes = **`8` full `8 KiB` strides** = **`2 ×` total L1 D-Cache size**) writes **8 distinct tags** into every single set (`0..255`).
- Because each set only has **4 ways**, the original dirty lines at `0x80080000..0x8008007f` are guaranteed to be **evicted (written back) from L1 D-Cache into unified L2**!
- Now when Block B executes `jalr 0x80080000`, the L1 I-Cache fetches from unified L2, receives our real MIPS32 instructions, and prints:
  ```text
  *** HELLO FROM UNSIGNED RAM @0x80080000 (EN7528) ***
  ```

---

## 4. CPU Exception Vectors & Why the Failed Jump "Restarted Stage-1"

One puzzle remains: when the unpadded `128`-byte stub fetched garbage from DRAM, why did the router print **`Press 'x' or 'b' key in 1 secs...`** again — **without** printing `QFP IC / DDR3 init`?

When a MIPS processor tries to execute an illegal instruction (or hits an invalid address), hardware does **not** reset the chip. Instead, it triggers a **synchronous CPU exception**:
1. Hardware saves the failing `PC` into `CP0.EPC` and records the error code in `CP0.Cause`.
2. Hardware checks the **`BEV` (*Bootstrap Exception Vector*)** bit (bit 22 of `CP0.Status`):
   - `BEV = 1` (early power-on, before RAM works): jumps to ROM at `0xbfc00380`.
   - `BEV = 0` (normal RAM operation): jumps to **`0x80000180`** (general exception vector in RAM).
3. Now look at what lives at `0x80000000..0x8000027c` inside Block B:
   - Every single 32-bit word from `0x80000000` through `0x8000027c` is **`0x00000000`**!
   - In MIPS32 machine code, `0x00000000` is **`sll $zero, $zero, 0` — the `nop` (*No Operation*) instruction!**
4. At `0x80000280` sits Block B's `_start` entry point!

```text
jalr 0x80080000  -->  L1 I-Cache fetches stale DRAM garbage
                              |
                     Reserved Instruction Exception (BEV = 0)
                              v
                    PC = 0x80000180  (0x00000000 = nop)
                    PC = 0x80000184  (0x00000000 = nop)
                           ...       (64 nops!)
                    PC = 0x80000280  (_start of Block B!)
                              |
                              v
         Prints "Press 'x' or 'b' key..." again (no DDR reset!)
```

That single observation — seeing Block B's banner repeat *without* Block A's `QFP IC / DDR3 init` — was a smoking-gun architectural clue that `jalr 0x80080000` **had** executed and bounced straight through the `0x80000180` exception vector!

---

## 5. Traps, Invariants & Scientific Hardware Debugging

### The Order-Swap Control Principle
In hardware debugging, **stateful bugs love to disguise themselves as electrical bugs**:
- When we sent `5a 01 5a fe` (`17.4 µs` pulse) **first** and `5a 01 5a ff` (`8.68 µs` pulse) **second**, `0xfe` passed and `0xff` hung. It looked *exactly* like an RC low-pass filter on the `1 kΩ` series resistor attenuating the narrower `8.68 µs` pulse!
- Replacing the physical `1 kΩ` resistor with `300 Ω` changed **nothing**.
- Running **one single order-swap control test** — sending `0xff` **first** and `0xfe` **second** — instantly proved `0xff` passed cleanly and `0xfe` hung! That single 5-second A/B reversal falsified the electrical hypothesis and pointed directly to the **8-byte FIFO state wrap**.

**Rule to remember:** Whenever test `A` passes and test `B` fails inside the same session, **swap the order (`B` then `A`)** before blaming hardware physics!

> **[Grad / Honors Extension]**
>
> ### 1. Why `1 × L1 Size` (`32 KiB`) Is Not Enough Under Tree-PLRU
> Real 4-way set-associative caches rarely implement exact LRU (tracking all $4! = 24$ permutations per set costs too many bits). Instead, cores like MIPS `1004Kc` use **3-bit Tree Pseudo-LRU (PLRU)** or random replacement:
> - Under exact LRU, writing 4 distinct cache lines (`32 KiB`) to a set guarantees eviction of the oldest line.
> - Under **random** or **dirty-state-perturbed PLRU** (when XMODEM stack/code accesses interleave with buffer writes), writing `4` lines per set still leaves a non-zero probability that one of the original lines survives in L1 D-Cache.
> - Writing **`64 KiB` (`8` lines per set = `2 ×` L1 D-Cache)** and keeping code execution separate from `0x80080000..0x8008ffff` makes eviction deterministic for PLRU and reduces random-replacement survival probability per line to $(3/4)^8 \approx 10\%$ → wait: with **sequential** write-allocate into an empty/PLRU 4-way set, 4 sequential fills evict all 4 ways under tree-PLRU in 4 fills if undisturbed, and 8 fills (`64 KiB`) gives a full `2×` safety margin even when intermediate stack frames touch a subset of sets.
>
> ### 2. Proper Architectural Cache Coherency in Stage-1 Loaders (MIPS32r2)
> Padding to `64 KiB` is a clean workaround for an immutable ROM/Block B loader, **not** how your own Stage-1 loader should flush caches! Inside your own bare-metal MIPS32r2 code, always synchronize instruction and data streams explicitly before jumping to newly loaded code:
> ```asm
> # For each 32-byte cache line addr in [start, end):
> cache  0x19, 0(addr)   # Hit_Writeback_D  (push dirty L1 D-line to L2/RAM)
> sync                   # Order memory writes globally
> cache  0x10, 0(addr)   # Hit_Invalidate_I (drop any stale L1 I-line)
> # Or on MIPS32r2, replace the pair with: synci 0(addr)
> # After loop completes:
> sync
> jr.hb  $t9             # Jump Register with Hazard Barrier (flushes pipeline!)
> nop
> ```
> Notice **`jr.hb`** (or `ehb` before `jr`): even after L1 I-Cache is invalidated, instructions already fetched into the CPU's instruction fetch pipeline before the `cache` loop must be flushed by an execution hazard barrier!
>
> ### 3. VIPT Cache Aliasing Check on MIPS `1004Kc`
> Notice the boot log reports:
> - **L1 I-Cache:** `32 KiB, VIPT, 4-way` → way size = `32 KiB / 4 = 8 KiB` (`13` bits: `offset 5 + index 8`).
> - **Page size:** `4 KiB` (`12` bits).
> Because `way_size (8 KiB) > page_size (4 KiB)`, bit `12` of the virtual address is part of the L1 I-Cache set index *and* part of the Virtual Page Number (VPN) — a classic **1-bit virtual synonym (cache alias)**! In Linux (`arch/mips/mm/c-r4k.c`), the kernel must enforce page-coloring or alias flushing whenever two virtual addresses with different bit `12` map to the same physical page. By contrast, the L1 D-Cache is **PIPT** (*Physically Indexed, Physically Tagged*), so the kernel pays **zero** data-cache aliasing penalty!

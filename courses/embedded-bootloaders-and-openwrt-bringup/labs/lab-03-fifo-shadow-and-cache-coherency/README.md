# Lab 03: Circular RX FIFO Shadow Tracker & Harvard L1/L2 Cache Coherency Simulator

> **Paired Lesson:** [Module 03: Computer Architecture in Action — Hardware FIFOs, Harvard Split Caches & Exception Vectors](../../modules/03-computer-architecture-fifos-caches-and-exceptions/lesson.md)
> **Estimated Time:** 60–75 minutes
> **Requirements:** Python 3.10+ standard library only (100% laptop-runnable, zero external packages)

---

## Goal

In this lab you will reproduce and fix **both** real computer-architecture bugs that blocked unsigned RAM execution on an `EN7528` (`MIPS 1004Kc`) board — using a faithful Python hardware simulator:

1. **Part A — 8-Byte Circular UART RX FIFO:** Watch a naive `0x5a`-prefixed uploader wedge on **wire byte 8** when `tail` wraps to stale `0x5a` in slot `0`, run the order-swap A/B control test, and build `FifoShadowEncoder` to transfer `65,536 B` (`64` XMODEM-1K packets) with zero retries.
2. **Part B — Harvard Split L1 I/D + Unified L2 Cache & Exception Sled:** Watch a `128 B` RAM-loaded stub sit dirty in the `32 KiB` 4-way write-back L1 D-Cache while L1 I-Cache fetches stale DRAM garbage, triggers a `ReservedInstruction` exception to `0x80000180`, slides down 64 `nop`s, and restarts Stage-1 at `0x80000280`. Then fix it **both** ways:
   - **Workaround (for immutable ROM/bootloaders):** Capacity eviction by padding to `64 KiB` (`65,536 B`).
   - **Proper Architectural Fix (for your own Stage-1 loader):** Explicit `dcache_writeback_line()` + `icache_invalidate_line()` across every 32-byte cache line of the loaded code.

---

## Directory Layout

```text
lab-03-fifo-shadow-and-cache-coherency/
├── README.md
├── starter/
│   ├── arch_sim.py       # Provided: 8B UART FIFO + 32KiB/4-way L1 + 256KiB L2 + MIPS exception sim
│   ├── student_fix.py    # EDIT THIS FILE (3 focused TODOs)
│   └── test_lab.py       # Automated 5-checkpoint verifier
└── solution/
    ├── arch_sim.py
    ├── student_fix.py    # Verified reference solution
    └── test_lab.py
```

---

## Step-by-Step Instructions

### Step 1 — Break It on Purpose (Observe Both Hardware Bugs First)

From `starter/`, run the simulator's built-in failure demonstration:

```bash
cd starter
python3 arch_sim.py --demo-bugs
```

**Checkpoint 1 (Expected Output):**
- **FIFO bug:** Naive `2×` prefix encoding passes for `2` logical bytes (`6` wire bytes total including `Zx`) and **wedges** inside `serial_getc()` on wire byte `8` (`tail` wraps to slot `0`, reading stale `0x5a`).
- **Order-swap A/B control:** Sending `0xff` first passes; sending `0xfe` second hangs — proving the bug is **stateful**, not electrical.
- **Cache coherency bug:** Loading `128 B` into `0x80080000` with write-back L1 D-Cache and jumping via `jalr 0x80080000` causes L1 I-Cache to fetch stale DRAM (`0xdeadbeef`), raise `ReservedInstruction`, jump to `0x80000180` (`BEV=0`), slide down 64 `nop`s, and print `Press 'x' or 'b' key...` again!

### Step 2 — Implement `FifoShadowEncoder.encode_logical()` (TODO 1)

Open `starter/student_fix.py` and complete `TODO 1`:
- Maintain `self.fifo` (length `self.depth`, default `8`) and `self.tail` (starting at `0`, updated by `record_wire(b"\x5a\x78")` after the `Zx` trigger).
- For each logical byte `b`:
  - If `self.fifo[self.tail] == 0x5A`, `serial_tstc()` will **already** false-trigger on that stale `0x5a`. Increment `self.skipped`, emit **only `b`**, store `self.fifo[self.tail] = b`, and advance `self.tail = (self.tail + 1) % self.depth`.
  - Otherwise emit `0x5A` (record into `self.fifo[self.tail]`, advance `self.tail`), then emit `b` (record into `self.fifo[self.tail]`, advance `self.tail`).

### Step 3 — Implement `decode_cache_address()` (TODO 2)

Complete `TODO 2` in `starter/student_fix.py`:
- Given a 32-bit address `addr`, `line_size` (default `32`), and `num_sets` (default `256`), return `(tag, set_index, offset)` using pure bit arithmetic (`offset_bits = line_size.bit_length() - 1`, `index_bits = num_sets.bit_length() - 1`).

### Step 4 — Implement `sync_icache_dcache()` (TODO 3)

Complete `TODO 3` in `starter/student_fix.py`:
- Given `mem_sys`, `start_addr`, and `length`, align `start_addr` down to the start of its 32-byte cache line (`line_size = mem_sys.l1d.line_size`), and for every 32-byte line overlapping `[start_addr, start_addr + length)`:
  1. Call `mem_sys.dcache_writeback_line(line_addr)` (models MIPS `CACHE Hit_Writeback_D`).
  2. Call `mem_sys.icache_invalidate_line(line_addr)` (models MIPS `CACHE Hit_Invalidate_I`).

### Step 5 — Verify All 5 Checkpoints

```bash
python3 test_lab.py
```

**Checkpoint 2 (Expected Output):**
```text
[PASS] 1. Break-it-first: naive 0x5a uploader wedges at wire byte 8 & order-swap disproves electrical theory
[PASS] 2. FifoShadowEncoder transfers 65,536 B (64 XMODEM-1K packets) with zero desyncs
[PASS] 3. decode_cache_address slices 32 KiB 4-way 32B-line addresses accurately
[PASS] 4. Unflushed 128 B stub hits 0x80000180 exception sled; 64 KiB padding evicts L1 D-Cache -> HELLO!
[PASS] 5. sync_icache_dcache() makes even an unpadded 128 B stub execute cleanly -> HELLO!

ALL 5 CHECKPOINTS PASSED!
```

---

## Tinker & Explore

1. **Test `32 KiB` vs. `64 KiB` padding:** In `arch_sim.py`, try padding the stub to `16 KiB` (`16384`), `32 KiB` (`32768`), and `64 KiB` (`65536`). At what exact byte size do all 4 lines (`0x80080000..0x8008007f`) get evicted from a 4-way LRU L1 D-Cache? What changes if you switch the simulator's eviction policy from LRU to random replacement?
2. **Change the FIFO depth:** Instantiate `CircularUartRxFifo(depth=16)` and `FifoShadowEncoder(depth=16)`. On which wire byte does a naive `2×` uploader now wedge?
3. **Simulate a stale I-Cache hit (self-modifying code):** Load Stub A at `0x80080000`, flush and run it (warming L1 I-Cache with Stub A!), then overwrite `0x80080000` with Stub B and call **only** `dcache_writeback_line()` *without* `icache_invalidate_line()`. Observe that L1 I-Cache still executes Stub A even though L2 already holds Stub B!

> **[Grad / Honors Extension]**
> Extend `SetAssociativeCache` in `arch_sim.py` to implement **3-bit Tree Pseudo-LRU (PLRU)** alongside exact LRU and Random replacement, then measure the minimum padding size needed to achieve 100% eviction of `0x80080000..0x8008007f` across 1,000 randomized trials under each replacement policy.

# Check Yourself — Module 03: Computer Architecture (FIFOs, Caches & Exceptions)

Try answering each question from memory before expanding the answer.

---

### Question 1: Why does an 8-byte circular UART FIFO freeze a naive `0x5a`-prefixed uploader on wire byte 8?
<details>
<summary>Show Answer</summary>

When `serial_tstc()` (`0x80001e30`) reads `RBR` without first checking `LSR.DR == 1`, hardware returns the **stale byte** sitting at `fifo[tail]` from `8` wire bytes earlier. After `Zx` (`slots 0..1`) and three XMODEM pairs (`slots 2..7`), `tail` wraps to `0`, where the old `0x5a` from `Zx` is still stored. `serial_tstc()` immediately false-triggers on that stale `0x5a` and calls the blocking `serial_getc()`. When the uploader naively sends another `0x5a`, `serial_getc()` eats `0x5a` as data and the stream desynchronizes by 1 byte until `serial_getc()` hangs waiting for a byte that never arrives.

</details>

---

### Question 2: How does an order-swap A/B control test distinguish an electrical bug from a stateful FIFO bug?
<details>
<summary>Show Answer</summary>

An electrical bug (such as RC low-pass filtering of a short `8.68 µs` low pulse on `0xff`) depends only on the **byte's waveform**, not on whether it was sent first or second. When you flip the order — sending `0xff` first and `0xfe` (`17.4 µs`) second — if `0xff` suddenly **passes** and `0xfe` **fails**, you have disproved the electrical waveform theory in one test and proved the fault depends on **how many bytes came before it** (stateful FIFO wrap).

</details>

---

### Question 3: Given a `32 KiB`, 4-way set-associative cache with `32`-byte lines and 32-bit addresses, calculate the Offset bits, Set Index bits, Tag bits, and Way Size (stride).
<details>
<summary>Show Answer</summary>

- **Offset bits:** $\log_2(32) = 5$ bits (bits `[4:0]`)
- **Total lines:** $32{,}768 / 32 = 1{,}024$ lines
- **Number of sets:** $1{,}024 / 4 = 256$ sets → **Set Index bits:** $\log_2(256) = 8$ bits (bits `[12:5]`)
- **Tag bits:** $32 - 8 - 5 = 19$ bits (bits `[31:13]`)
- **Way size (stride to hit the same set again):** $256 \text{ sets} \times 32 \text{ B} = 8{,}192\text{ B}$ (`8 KiB`, `0x2000`).

</details>

---

### Question 4: Why did padding our `128`-byte stub to `65,536` bytes (`64 KiB`) fix execution on a MIPS `1004Kc` without changing the bootloader?
<details>
<summary>Show Answer</summary>

Block A sets `CP0.Config.K0` to **write-back**, so the `128`-byte stub written by XMODEM stayed dirty inside the `32 KiB` L1 **Data** Cache. Because Block B never flushed caches before `jalr 0x80080000`, the L1 **Instruction** Cache fetched stale garbage from L2/DDR3. Writing `64 KiB` (`8` strides of `8 KiB` = `2×` total L1 D-Cache size) fills every set across all 4 ways, evicting the dirty stub lines out of L1 D-Cache into the **unified `256 KiB` L2 Cache**, where L1 I-Cache immediately sees them.

</details>

---

### Question 5: When the unpadded `128`-byte stub failed, why did the router print `Press 'x' or 'b' key...` again instead of rebooting from `QFP IC / DDR3 init`?
<details>
<summary>Show Answer</summary>

Executing uninitialized DRAM garbage raised a synchronous MIPS exception (`Reserved Instruction` or `Address Error`). With `CP0.Status.BEV = 0`, the CPU jumped to the RAM exception vector `0x80000180` (not the hardware reset vector `0xbfc00000`). Because Block B's memory from `0x80000000` to `0x8000027c` contains all `0x00000000` (`nop`), the CPU slid down 64 `nop`s straight into Block B's `_start` at `0x80000280`, re-running Stage-1 without resetting DDR!

</details>

---

### Question 6 `[Grad / Honors]`: Why does a bare-metal MIPS32r2 loader need `jr.hb` (or `ehb`) *in addition* to `Hit_Writeback_D` and `Hit_Invalidate_I`?
<details>
<summary>Show Answer</summary>

`Hit_Writeback_D` + `sync` pushes dirty code from L1 D-Cache to L2/DRAM, and `Hit_Invalidate_I` drops stale lines from L1 I-Cache. However, instructions that were *already speculatively fetched* into the CPU's instruction pipeline before the `cache` loop finished are still in flight. An execution hazard barrier (`ehb` or `jr.hb`) flushes the fetch pipeline so the target code is guaranteed to be fetched fresh through the newly invalidated I-Cache.

</details>

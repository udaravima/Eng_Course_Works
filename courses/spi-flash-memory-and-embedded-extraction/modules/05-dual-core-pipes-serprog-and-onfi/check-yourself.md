# Module 05: Check Yourself

Answer each question before expanding the answer.

---

### Question 1
Why must a dual-core ping-pong sender task signal `sem_done` **before** the producer core calls `free()` on the two slot buffers?

<details>
<summary>Show Answer</summary>

If the producer frees `slots[0]` or `slots[1]` while the consumer task on the other core is still inside `link->write()`, the consumer suffers a **use-after-free** crash or transmits corrupted heap memory. Waiting on `sem_done` guarantees the consumer has finished all reads and exited cleanly.
</details>

---

### Question 2
In a read-only `serprog` bridge, what should happen if `flashrom` sends `O_SPIOP (0x13)` containing opcode `0x60` (Chip Erase) or `0x06` (Write Enable)?

<details>
<summary>Show Answer</summary>

The firewall must reject the command immediately with **`S_NAK (0x15)`** *without* calling the SPI driver or toggling `CS#`. That guarantees original chip data cannot be modified even if a host tool issues a mutating command.
</details>

---

### Question 3
Why does the ONFI 1.0 parameter page store **3 copies** of the same 256-byte structure, and what CRC parameters validate each copy?

<details>
<summary>Show Answer</summary>

Multiple copies allow recovery if a single copy has a bit flip or manufacturing defect. Each 256-byte copy is checked for `"ONFI"` magic (bytes `0..3`) and **non-reflected CRC-16** (`init = 0x4F4E`, `poly = 0x8005`) over bytes `0..253`, matching the little-endian `u16` at bytes `254..255`.
</details>

---

### Question 4
Why is a directional dual-supply translator (`SN74AXC4T774`) preferred over an auto-direction shifter (`TXB0108`) for SPI flash extraction?

<details>
<summary>Show Answer</summary>

Auto-direction shifters use weak edge-accelerator one-shots that can **oscillate** with pull-up resistors, clip capacitance, or fast SPI clock edges. Directional translators have explicit `DIR` pins and strong push-pull outputs, giving clean square waves at 1.8 V and 3.3 V.
</details>

---

### Question 5
On a board with a selectable `1.8 V / 3.3 V` target rail (`V_TGT`), why is pulling a 3.3 V `RO/RW` switch line down to `GND` safer than pulling it up to `V_TGT`?

<details>
<summary>Show Answer</summary>

Pulling `RW_SENSE` down to `GND` guarantees two things:
1. If the switch is open or unpopulated, `RW_SENSE` safely defaults **LOW (Read-Only)**.
2. When the switch is flipped to `3V3` (`RW`), no resistor connects `3V3` to the `1.8 V` `V_TGT` rail, preventing backfeeding.
</details>

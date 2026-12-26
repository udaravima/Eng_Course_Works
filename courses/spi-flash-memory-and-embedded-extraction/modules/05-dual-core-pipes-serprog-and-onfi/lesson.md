# Module 05: Dual-Core Pipes, Read-Only Firewalls, ONFI & Carrier Hardware

> **Prerequisites:** [Module 04 — Host-Testable Embedded Architecture](../04-host-testable-embedded-architecture/lesson.md)  
> **Companion Lab:** [Lab 04 — Read-Only `serprog` Firewall, ONFI Parser & Ping-Pong Ring](../../labs/lab-04-serprog-firewall-and-onfi-parser/README.md)

---

## 1. Why This Matters (Concrete Stakes)

Once your flash dumper reads bytes reliably, four real-world bottlenecks show up immediately:
1. **Half the chip's speed sits idle:** Alternating *read SPI → wait → send WiFi/USB → wait* wastes ~50% of your wall-clock time on one core while the second core sleeps.
2. **Ecosystem tools want raw opcodes:** Tools like `flashrom` speak `serprog` and can send *any* SPI byte — including `0x60` (Chip Erase!) if you don't put a read-only guard in front of the bus.
3. **Unknown SPI NAND chips still exist:** SPI NOR has SFDP (`5Ah`); SPI NAND has **ONFI 1.0 parameter pages** — a 256-byte self-description repeated 3 times with a CRC-16 seal.
4. **Breadboard wires fight you:** Long jumpers ring at high clocks, auto-direction level shifters oscillate on fast SPI edges, and plugging 3.3 V into a 1.8 V chip destroys it instantly.

This module teaches the software and hardware patterns that turn a basic reader into a fast, safe bench tool.

---

## 2. How It Works (Mental Model & Causal Chain)

### A. Dual-Core Ping-Pong Buffers (`dump_pipe_esp`)

Instead of reading and sending sequentially on one core, split the work across **two slots (`Slot 0`, `Slot 1`)** and **two cores**:

```text
Core 1 (Producer: SPI Read + CRC32)      Core 0 (Consumer: USB / TCP Write)
  │                                        │
  ├── Fill Slot 0 ──► [sem_full[0]] ──────►├── Send Slot 0 over USB/WiFi
  ├── Fill Slot 1 (overlapped!)            │   (while Core 1 reads next batch!)
  │◄────────────────── [sem_empty[0]] ◄────┤
  └── Send len=0 EOF sentinel ────────────►└── Exit & signal [sem_done]
```

**Deterministic Teardown Rule:** Never call `free(slots[0])` until the consumer task explicitly signals `sem_done`. If the sender fails mid-stream, it sets `failed = true`, releases `sem_empty`, signals `sem_done`, and exits — so the producer never hangs and never frees memory out from under the sender!

---

### B. Read-Only Protocol Firewalls (`serprog`)

`flashrom`'s `serprog` protocol uses one generic command (`O_SPIOP`, `0x13`) to send arbitrary bytes over SPI. That is super powerful — and dangerous if a user accidentally runs an erase or write command on a chip holding original firmware.

A **read-only firewall** inspects `tx[0]` *before* touching the SPI bus:
- **Safe read opcodes** (`9Fh` Read ID, `03h`/`0Bh`/`6Bh` Read, `5Ah` SFDP, `05h` Read Status) → forwarded to SPI, returns `S_ACK (0x06)` + bytes.
- **Dangerous opcodes** (`01h` WRSR, `02h` Page Program, `06h` WREN, `1Fh` Set Feature, `20h` 4K Erase, `60h`/`C7h` Chip Erase, `D8h` Block Erase) → **blocked immediately** with `S_NAK (0x15)` without toggling `CS#`!

---

### C. ONFI 1.0 Parameter Page Auto-Discovery

Many SPI NAND parts expose a **256-byte ONFI 1.0 parameter page** (repeated **3 times** back-to-back at row `0x01` when configuration register `B0h` bit `6` (`0x40`) is temporarily set):
- Bytes `0..3`: ASCII `"ONFI"`
- Bytes `44..63`: 20-byte ASCII model name (space-padded)
- Bytes `80..83`: `main_size` (`u32 LE`), bytes `84..85`: `spare_size` (`u16 LE`)
- Bytes `92..95`: `pages_per_block` (`u32 LE`), bytes `96..99`: `blocks_per_lun` (`u32 LE`)
- Byte `100`: `luns`, byte `110`: interleaved address bits (`0` → 1 plane, `1` → 2 planes, `2` → 4 planes), byte `112`: `ecc_bits`
- Bytes `254..255`: **ONFI CRC-16** (`u16 LE`, non-reflected, `init = 0x4F4E`, `poly = 0x8005` over bytes `0..253`)

**Why 3 copies?** If a single bit flips in copy 0 (bytes `0..255`), the CRC-16 catches it and the parser seamlessly falls through to copy 1 (`256..511`) or copy 2 (`512..767`). And firmware **unconditionally restores `B0h`** afterward so reading stays non-destructive!

---

### D. Hardware Carrier Design (Why Not Auto-Direction Shifters?)

When building a PCB carrier hat for **1.8 V and 3.3 V** chips:
- **Use directional dual-supply translators** (like **`SN74AXC4T774`**) instead of auto-direction parts (like `TXB0108`). Auto-direction chips rely on weak one-shot drivers that **oscillate** on long clip leads, pull-up resistors, and fast SPI edges.
- **High-side P-FET power switch (`AO3401A`) + PTC fuse:** Lets firmware hard power-cycle a hung chip cleanly and limits fault current if a clip is put on backwards.
- **Physical `RO / RW` slide switch with pull-down to `GND`:** Never tie a 3.3 V switch pull-up resistor directly to a selectable 1.8 V target rail (`V_TGT`) — that backfeeds 1.8 V! Pull `RW_SENSE` down to `GND` so an open/unconnected switch safely defaults to **Read-Only**.

---

## 3. Worked Example (ONFI Interleaved Bits & CRC-16)

For a Micron `MT29F2G01ABAGD`:
- `main_size = 2048`, `spare_size = 128` → `page_size = 2176 B`.
- `pages_per_block = 64`, `blocks_per_lun = 2048`, `luns = 1`.
- Byte `110` (`interleaved_addr_bits`) = `1` → `planes = 1 << 1 = 2`!
- ONFI CRC-16 starts at `0x4F4E` (literally ASCII `"ON"`!) and processes 254 bytes using `crc = (crc << 1) ^ 0x8005` whenever bit 15 is `1`.

---

## 4. Common Traps

- **Trap 1: Mixing ASCII debug prints onto a binary USB-CDC link.** When switching `Serial` to binary `NBIN` or `SERP` mode, silence every `Serial.printf` log or it will corrupt framed headers and CRC32 checks.
- **Trap 2: Checking only copy 0 of the ONFI parameter page.** Always loop across all 3 copies (`0`, `256`, `512`).
- **Trap 3: Backfeeding a 1.8 V rail through a 3.3 V switch resistor.** Always check where every pull-up connects when a board has two voltage domains!

> **[Hardware / Hobbyist Track]**  
> You can inspect the complete ERC-clean KiCad 10 schematic of the **ESP32-S3 Chip Hat** in `hardware/esp32-chip-hat/` (dual `SN74AXC4T774`, `AP2112K-1.8TRG1`, `AO3401A`, 250 mA PTC, and `RO/RW` switch).

> **[Grad / Honors Extension]**  
> **Microwire `93Cxx` Contrast:** Unlike SPI flash (active-LOW `CS#`, 8-bit opcodes), Microwire EEPROMs use **active-HIGH `CS`**, a 1-bit start pulse (`1`), a **2-bit opcode** (`10` = READ), and drive a **dummy `0` bit** right before `D(msb)`. Sampling that dummy bit lets a reader detect a disconnected socket or wrong `ORG` pin immediately!

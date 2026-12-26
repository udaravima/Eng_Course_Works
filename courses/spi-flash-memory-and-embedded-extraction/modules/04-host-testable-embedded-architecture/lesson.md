# Module 04: Host-Testable Embedded Architecture

> **Prerequisites:** [Module 03 — Wire Protocols, Integrity & Dump Repair](../03-wire-protocols-integrity-and-repair/lesson.md)  
> **Companion Lab:** [Lab 01 — NAND Addressing & Multi-Plane Simulator](../../labs/lab-01-nand-addressing-and-multiplane-sim/README.md)

---

## 1. Why This Matters (Concrete Stakes)

Traditional embedded firmware is painful to test: you write C code tangled up with `SPI.transfer()` and `WiFiClient`, flash an ESP32, clip onto a real chip, wait 5 minutes for a dump, and guess what went wrong when bytes look weird.

Worse: **real hardware only shows the bugs you happen to trigger today.** It is very hard to test a flaky `D2` quad wire, a 4-plane chip you don't own, or a dropped TCP header on a real bench every time you edit a line of code.

By separating **pure logic** from **hardware drivers**, you can test 90% of a flash dumper in **under 1 second** on your laptop — with a simulator that injects noise, wrong planes, and bad CRCs on demand.

---

## 2. How It Works (Mental Model & Causal Chain)

### A. Pure Logic vs. Hardware-Coupled Code

Split every embedded codebase along a clean seam:

```text
┌─────────────────────────────────────────────────────────────────┐
│                    PURE LOGIC (Host-Testable)                   │
│  nand_addr.h    nand_seq.cpp     nor_seq.cpp     sfdp.cpp       │
│  nand_profile   chip_detect      nand_session    dump_header    │
│  config_store   sys_info                                        │
└───────────────────────────────┬─────────────────────────────────┘
                                │  function-pointer callback
                                │  (nand_bus_t / nand_link_t)
┌───────────────────────────────┴─────────────────────────────────┐
│             ADAPTERS (Swapped at Compile / Test Time)           │
├──────────────────────────────┬──────────────────────────────────┤
│  REAL ESP32 FIRMWARE         │  LAPTOP UNIT TESTS (native)      │
│  nand_driver.cpp (SPI)       │  sim_nand.h (2-plane NAND sim)   │
│  nor_driver.cpp  (SPI)       │  sim_nor.h  (read-only NOR sim)  │
│  wifi_transport.cpp (TCP)    │  byte-buffer link callback       │
└──────────────────────────────┴──────────────────────────────────┘
```

Look at the **`nand_bus_t` callback struct** in `src/nand_seq.h`:
```c
typedef struct {
  void (*xfer)(void *ctx, uint8_t cmd, uint32_t addr, uint8_t addr_bits,
               uint8_t *rx, int rx_len, bool quad);
  void *ctx;
  void (*wait_ready)(void *ctx);
} nand_bus_t;
```
The sequencer (`nand_seq.cpp`) decides **what** goes on the wire (opcode, row address, plane-select column, verify loop, quad→single fallback). It never knows whether `xfer` talks to real silicon over SPI2/SPI3 or to an in-memory array inside `sim_nand.h`!

---

### B. Fault-Injecting Verification & Quad → Single Fallback

Quad (`x4`) reads are ~4× faster, but jumper wires on `SIO2`/`SIO3` pick up noise easily. How do we get quad speed when wiring is clean *without* corrupting dumps when a wire is noisy?

The sequencer runs a **verified read with automatic fallback** (`nand_seq_read_verified`):

```mermaid
flowchart TD
    A["PAGE READ (13h) into plane cache"] --> B["Read cache twice in current mode (x4 or x1)"]
    B --> C{"Two consecutive reads match?<br/>(retry up to max_retries)"}
    C -->|"Yes"| D["Return NAND_PAGE_OK"]
    C -->|"No, and in x1 mode"| E["Return NAND_PAGE_UNSTABLE"]
    C -->|"No, and in x4 mode"| F["Re-read SAME cache in x1 mode"]
    F --> G{"Two consecutive x1 reads match?"}
    G -->|"No"| E
    G -->|"Yes"| H["Increment quad_fallbacks"]
    H --> I{"quad_fallbacks >= 3?"}
    I -->|"Yes"| J["Disable quad for rest of session (s->quad = false)"]
    I -->|"No"| K["Return NAND_PAGE_OK_SINGLE"]
    J --> K
```

Notice the clever detail: when quad fails, we **do NOT re-issue `PAGE READ (13h)`**. The page is already sitting safely in the chip's internal cache register! We simply re-read that cache over the calmer single-line `SIO1` wire.

And after **`NAND_QUAD_FALLBACK_LIMIT = 3`** pages require fallback in one session, we stop wasting time retrying quad and finish the dump reliably in single mode. The **header `flags` bit 1** records whether quad was actually used.

---

### C. Dual-Target Pins & Safe Heap-Aware Batching

One source tree builds for both **ESP32-classic** and **ESP32-S3** by isolating pin definitions in `board_pins.h`:
- **Never touch internal flash/PSRAM buses (`SPI0`/`SPI1`).** Always use a general-purpose GPSPI host (`SPI2_HOST` / `SPI3_HOST`).
- **ESP32-classic (`VSPI` / `SPI3_HOST`):** `CLK=18`, `D0=23`, `D1=19`, `D2=22`, `D3=21`, `CS=5`. (Avoid `GPIO6–11` and PSRAM pins `16/17`.)
- **ESP32-S3 (`FSPI` / `SPI2_HOST`):** `CLK=12`, `D0=11`, `D1=13`, `D2=14`, `D3=9`, `CS=10`. (Avoid `GPIO26–37` flash/PSRAM, strapping `0/3/45/46`, USB `19/20`, UART0 `43/44`.)

Sending one page per TCP `write()` wastes time on packet headers and syscall overhead. Instead, `sys_recommend_batch_pages()` calculates how many framed pages fit inside available DMA-capable heap **minus a fixed headroom reserve**:

```c
usable = (free_dma_bytes > SYS_DMA_HEADROOM) ? free_dma_bytes - SYS_DMA_HEADROOM : frame_size;
pages  = clamp(usable / frame_size, 1, max_cap);
```

This keeps the same binary running cleanly on small-RAM ESP32 boards *and* large-PSRAM ESP32-S3 boards without hardcoding buffer sizes.

---

## 3. Worked Example (Batch Buffer Sizing & Fallback Counter)

1. **Batch sizing:** Suppose `free_dma_bytes = 120,000 B`, `SYS_DMA_HEADROOM = 65,536 B` (64 KiB reserved for WiFi/stack), `frame_size = 2176 + 4 = 2180 B` (page + CRC32), and `max_cap = 32`:
   - `usable = 120,000 - 65,536 = 54,464 B`.
   - `pages = floor(54,464 / 2180) = 24 pages` per TCP write (~52 KiB burst).
2. **Quad fallback trace:** A chip has a loose `D3` jumper wire.
   - Page 0 (quad): Read 1 ≠ Read 2 (noise moves every read) → retries exhausted → re-read cache in x1 → Read A == Read B → `NAND_PAGE_OK_SINGLE`, `quad_fallbacks = 1`.
   - Page 1 (quad): fails x4, recovers x1 → `quad_fallbacks = 2`.
   - Page 2 (quad): fails x4, recovers x1 → `quad_fallbacks = 3 == LIMIT` → `s->quad = false`!
   - Pages 3..end: skip quad entirely and stream fast, clean x1 reads.

---

## 4. Common Traps & Deep Dives

- **Trap 1: Checking `max_retries == 0` too early.** In `settle()`, we read the buffer once and then loop `for (attempt = 0; attempt <= max_retries; attempt++)`. That ensures `max_retries == 0` still performs **two reads** and compares them once — never skipping verification accidentally!
- **Trap 2: Letting a toolchain macro collide with your struct field.** On ESP32 toolchains, lowercase words like `quad` can occasionally collide with system macros — always compile-test *both* native and target builds in CI.
- **Trap 3: Hardcoding board specs (`#ifdef` everywhere) instead of querying live heap.** Always measure `free_dma_bytes` at boot before allocating send buffers.

> **[Hardware / Hobbyist Track]**  
> In PlatformIO (`platformio.ini`), the `native` environment compiles only pure C/C++ files using `build_src_filter = -<*> +<nand_profile.cpp> +<dump_header.cpp> ...` and omits `framework = arduino`. Run `pio test -e native` after any change to test real C code against `sim_nand.h`, `sim_nor.h`, and golden profile blobs in under a second!

> **[Grad / Honors Extension]**  
> **Non-Destructive Simulation Oracles & CI Drift Guards:**  
> In `sim_nor.h`, any accidental write/program/erase opcode (`02h`, `06h`, `20h`, `01h`) **immediately fails the unit test**, turning the simulator into a formal safety oracle that enforces the dumper's read-only guarantee. Combined with a CI check that regenerates `nand_profiles_generated.h` from `db/` and fails on any diff, the codebase prevents *both* hardware-safety regressions and source-to-header drift before code ever touches silicon.

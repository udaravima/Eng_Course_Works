# Lab 05 — CSI Bus Framer & Virtual SLIC Bring-Up Simulator

> **Companion Module:** [Module 05 — Multiplexed Serial Buses (TDM/CSI) & Embedded Linux Driver Architecture](../../modules/05-multiplexed-serial-buses-and-driver-architecture/lesson.md)
> **Estimated Time:** 45–60 minutes · **Dependencies:** Python 3.10+ standard library only (zero `pip` installs)

---

## Goal

Write a clean host driver (`csi_driver.py`) that brings up a realistic **virtual DXS101-class FXS SLIC** (`virtual_slic.py`) over a simulated **EN7528 CSI 4-wire bus**:
1. Enforce the hardware power-on invariant (**enable `8 kHz FSC` + `2.048 MHz PCLK` BEFORE pulsing `RESETQ`**, then wait `>= 2.0 ms` for PLL lock).
2. Implement the **CSI wire framing protocol**:
   - Write (`0x7e`): chunk into `<= 4` payload bytes per burst, big-endian 16-bit halfwords, **and** apply the CSI single-word duplication quirk for non-FIFO registers (`reg != 0x14`) when payload length is 2 bytes.
   - Read (`0xbe`): send `[0xbe, reg]`, clock in big-endian 16-bit words, and convert back to host integers.
3. Implement the **DXS101 boot sequence** (`IRQ_MASK0/1` init → `BOOT_CFG = 0x0003` → `SYS_CTRL = 0x0084` CSI-retaining soft reset → poll `BOOT_STAT (0x24)` until `(val & 0xff) >= 0x10` → clear `BOOT_CFG = 0x0000`).
4. Implement **Mailbox FIFO flow control** (`MBX_STAT 0x18` free-space check, halfword-swapped 32-bit word transmission to `MBX_FIFO 0x14`, and outbox response readback) to query the SLIC firmware version and enable PCM audio.

---

## Files

- `starter/virtual_slic.py` — Provided behavioral simulator of EN7528 PCM1/CSI + DXS101 SLIC (do not edit).
- `starter/csi_driver.py` — Your workspace with 5 focused `TODO` methods.
- `starter/test_lab.py` — Automated checkpoint & fault-injection test suite.
- `solution/` — Complete verified reference implementation.

---

## Step-by-Step Instructions & Checkpoints

### Checkpoint 1 — Run Starter Tests (5 min)
```bash
python3 starter/test_lab.py
```
Confirm Python 3 runs cleanly and shows `NotImplementedError` on `TODO 1`.

### Checkpoint 2 — CSI Register Write & Read Framing (`TODO 1` & `TODO 2`) (15 min)
In `starter/csi_driver.py`, implement:
- `csi_write_words(reg, words)`:
  - Convert each 16-bit integer in `words` to big-endian bytes (`>H`).
  - **Quirk:** if `reg != REG_MBX_FIFO` (`0x14`) and `len(payload) == 2`, duplicate the 2 bytes to make 4 bytes (`payload = payload + payload`).
  - Split into chunks of at most **4 bytes** and call `self.bus.csi_transfer_write(bytes([0x7E, reg]) + chunk)` for each chunk.
- `csi_read_words(reg, num_words)`:
  - Read in chunks of at most **2 words** (`4 bytes`) via `self.bus.csi_transfer_read(bytes([0xBE, reg]), chunk_words * 2)` and unpack big-endian `>H` integers.

### Checkpoint 3 — Clock-First Hardware Bring-Up (`TODO 3`) (10 min)
Implement `bring_up_hardware()`:
1. Start PCM1 clocks (`8000` Hz `FSC`, `2048000` Hz `PCLK`).
2. Assert `RESETQ` low (`0`) for `>= 20 µs` (e.g., `10_000 µs`), release high (`1`), and wait `>= 2000 µs` for PLL lock.
3. Write `IRQ_MASK0 (0x08) = 0x0801` and `IRQ_MASK1 (0x0A) = 0x0300`.
4. Set `BOOT_CFG (0x20) = 0x0003`, issue CSI-retaining soft reset `SYS_CTRL (0x06) = 0x0084`, poll `BOOT_STAT (0x24)` until `(val & 0xFF) >= 0x10`, then clear `BOOT_CFG (0x20) = 0x0000`.

### Checkpoint 4 — Mailbox Command & Response (`TODO 4` & `TODO 5`) (15 min)
Implement:
- `mailbox_write_cmd(cmd_words32)`:
  - Check `MBX_STAT (0x18)`: `free_bytes = (stat & 0xFF) << 1`. Verify `free_bytes >= len(cmd_words32) * 4`.
  - For each 32-bit word `w`, **swap its 16-bit halfwords** (`lo16 = w & 0xFFFF`, `hi16 = (w >> 16) & 0xFFFF` → send `[lo16, hi16]`) to `REG_MBX_FIFO (0x14)`.
- `mailbox_read_response()`:
  - Read `MBX_STAT (0x18)`: `outbox_words = (stat >> 8) & 0xFF`.
  - Read `outbox_words` 16-bit words from `REG_MBX_FIFO (0x14)` and reassemble 32-bit words by unswapping each `(lo16, hi16)` pair (`(hi16 << 16) | lo16`).

Run the full test suite:
```bash
python3 starter/test_lab.py
```

**Expected output:** All 6 checkpoints pass (`ALL CHECKPOINTS PASSED!`), including the simulated ESD and soft-reset fault drills!

---

## Break It on Purpose

Inspect `test_break_it_drills` in `test_lab.py` (or try modifying your driver temporarily):
1. **Release `RESETQ` before starting `FSC`/`PCLK`:** Observe `VirtualSLIC` trip `esd_tripped = True` and refuse every subsequent CSI transfer.
2. **Write `0x0080` instead of `0x0084` to `SYS_CTRL` (`0x06`):** Observe the virtual SLIC switch out of CSI mode (`csi_mode = False`) and drop your link!
3. **Omit the single-word duplication quirk on `reg = 0x08`:** Observe the CSI bus raise `ProtocolError` because non-FIFO writes require a 4-byte burst.

---

> **[Hardware / Hobbyist Track — Tinker & Explore]**
> - Check `drivers/en7528-voice/dxs101.c` in a real EN7528 OpenWrt tree: compare your Python `csi_write_words`, `bring_up_hardware`, and `mailbox_write_cmd` directly against the C kernel driver functions `dxs101_reg_write`, `dxs101_hw_init`, and `dxs101_mbx_write`. Every register address (`0x06`, `0x08`, `0x0a`, `0x14`, `0x18`, `0x20`, `0x24`) and bitmask (`0x0084`, `0x0801`, `0x0300`, `0x0003`, `>= 0x10`) is identical!

---

> **[Grad / Honors Extension]**
> Extend `VirtualSLIC` and `CSIDriver` with a **20 ms polling loop** that reads `IRQ_STAT (0x10)`, acknowledges bits via `IRQ_ACK (0x12)`, detects simulated off-hook / DTMF-digit events injected by a test harness, and transitions the line state (`STANDBY → ACTIVE → RINGING`) via mailbox commands while measuring worst-case event detection latency.

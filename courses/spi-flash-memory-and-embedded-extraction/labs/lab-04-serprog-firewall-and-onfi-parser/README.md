# Lab 04: Read-Only `serprog` Firewall, ONFI Parser & Ping-Pong Ring

> **Companion Module:** [Module 05 — Dual-Core Pipes, Read-Only Firewalls, ONFI & Carrier Hardware](../../modules/05-dual-core-pipes-serprog-and-onfi/lesson.md)  
> **Requirements:** Python 3.10+ standard library only (zero external packages)  
> **Time:** ~30–40 minutes

---

## Goal

Implement three core systems primitives used in the v4.1/v5 ESP32 flash tool:
1. `onfi_crc16()` & `parse_onfi_copies()` — validate and parse a 3-copy ONFI 1.0 parameter page, recovering cleanly when copy 0 is corrupted.
2. `SerprogFirewall` — handle `NOP`, `SYNCNOP`, and `O_SPIOP` while **blocking** mutating opcodes (`WRSR`, `PP`, `WREN`, `SET FEATURE`, `ERASE`) with `S_NAK (0x15)`.
3. `PingPongRing` — implement a 2-slot producer–consumer ring enforcing FIFO ordering, backpressure when full, and clean close rejection.

---

## Steps & Checkpoints

1. Enter `starter/` and confirm the baseline fails cleanly with `NotImplementedError`:
   ```bash
   cd starter
   python3 test_lab.py
   ```
2. Complete each `TODO` in `starter/power_lab.py`:
   - `onfi_crc16(buf)` — init `0x4F4E`, poly `0x8005`, non-reflected 16-bit CRC.
   - `parse_onfi_copies(buf)` — scan 256-byte chunks, check `"ONFI"` magic + CRC-16, extract `model`, `main_size`, `spare_size`, `pages_per_block`, `blocks_per_lun`, `planes`, and `ecc_bits`.
   - `SerprogFirewall.handle_spiop(tx, rx_len)` — reject any `tx[0]` in `WRITE_OPCODES` with `(False, S_NAK, b"")` *without* invoking `self.spi_cb`.
   - `PingPongRing` — implement `try_push(data)`, `try_pop()`, and `close()`.
3. Run `python3 test_lab.py` — **Checkpoint:** all 6 tests pass (`OK`).

---

## Break It on Purpose Drill

1. Remove `0x60` (Chip Erase) from `WRITE_OPCODES` and watch `test_serprog_blocks_all_write_opcodes` fail immediately!
2. Change `onfi_crc16`'s initial value from `0x4F4E` to `0xFFFF` and watch all ONFI tests fail cleanly.

> **[Hardware / Hobbyist Track]**  
> In the real ESP32 firmware, the exact same modules live in `src/onfi.cpp`, `src/serprog.cpp`, and `src/dump_pipe.cpp` (tested natively via `pio test -e native`).

# Environment Setup & Verification

Every core lab in this course runs **on any laptop** using **only Python 3.10+ standard library modules** (`struct`, `zlib`, `json`, `collections`, `tempfile`, `unittest`). You do **not** need an ESP32 board, flash chip, soldering iron, or external `pip` package to finish the undergraduate core.

---

## 1. Core Laptop Setup (Required)

### Dependencies
- **Python 3.10 or newer** (standard library only — zero extra packages)
- **Git** (optional, for cloning and submitting work)

### One-Line Verification
```bash
python3 -c "import struct, zlib, json, collections, sys; assert sys.version_info >= (3, 10), sys.version; print('OK:', sys.version.split()[0])"
```

Expected output:
```text
OK: 3.12.x
```
*(Any version `3.10` or higher is fine.)*

---

## 2. Optional C / Firmware Toolchain (Hobbyist & Graduate Tracks)

If you want to compile the pure C modules or build real ESP32 firmware:

| Tool | Recommended Version | Purpose |
| :--- | :--- | :--- |
| `gcc` or `clang` | GCC 11+ / Clang 14+ | Compiling pure host-side C tests (`nand_addr.h`, `dump_header.cpp`) |
| **PlatformIO Core (`pio`)** | 6.1+ | Building `esp32dev`, `esp32-s3-devkitc-1`, and `native` Unity tests |
| `pyyaml` & `pytest` | PyYAML 6+, pytest 7+ | Running chip database validation (`tools/chipdb.py`) and host test suite |

Quick check (optional):
```bash
python3 -m pip --version && gcc --version | head -n 1 && pio --version
```

---

## 3. Real Hardware Options & Safety Guardrails

> **[Hardware / Hobbyist Track]**  
> You can practice safely on real chips for under \$20–\$30 USD. Always double-check **voltage** before applying power!

### Suggested Practice Parts
| Role | Example Hardware | Typical Cost | Notes |
| :--- | :--- | :--- | :--- |
| Microcontroller host | ESP32 DevKit (`esp32dev`, WROOM-32E) or ESP32-S3 DevKitC-1 | \$5–\$10 | 3.3 V GPIO logic only |
| Practice SPI NOR chip | Winbond `W25Q32` / `W25Q64` / `W25Q128` (3.3 V SOIC-8) | \$1–\$3 | Easiest first chip; supports SFDP auto-detect |
| Practice I2C EEPROM | `AT24C256` (3.3 V SOIC-8) | \$1 | Reads in the same SOIC-8 clip via I2C pin-lending |
| Practice SPI NAND chip | Dosilicon `DS35Q1GA` (1 Gbit, 3.3 V) or Micron `MT29F2G01ABAGD` (2 Gbit, 3.3 V) | \$2–\$6 | Verify suffix! **3.3 V** vs **1.8 V** variants look nearly identical |
| Chip clip / adapter | SOIC-8 test clip or WSON-8 socket breakout + short jumper wires (< 10 cm) | \$3–\$10 | Long jumpers cause signal ringing and bit flips |
| Decoupling capacitor | 100 nF ceramic capacitor across `VCC` and `GND` | < \$0.10 | Suppresses power noise during fast reads |
| Voltage translator (if 1.8 V) | Bidirectional 1.8 V ↔ 3.3 V level shifter (e.g., TXS0108E / TXB0104) | \$2–\$5 | **Mandatory** for 1.8 V chips like `MT29F2G01ABBGD` |

### Safety Guardrails (Read Before Wiring!)

1. **NEVER connect 3.3 V directly to a 1.8 V flash chip.**  
   Check the exact part suffix in the datasheet before powering up. For example, on the Micron 2 Gbit family:
   - `MT29F2G01ABAGD` = **3.3 V** (safe to wire directly to ESP32 3.3 V GPIO)
   - `MT29F2G01ABBGD` = **1.8 V** (will be **permanently damaged** without a 1.8 V regulator and level shifter!)
2. **Protect against accidental writes and erases.**  
   - Keep `CS#` pulled high (`10 kΩ` to `VCC`) while the ESP32 resets or floats its pins.
   - When using single-SPI (x1) mode on a chip with a write-protect pin, tie `WP#` appropriately (for NOR/EEPROM write protection) or review the chip's Block Lock (`A0h`) behavior.
   - Never run erase or program commands on a target chip whose firmware you need to preserve — this course's reference dumper is strictly **read-only**.
3. **Never wire an external chip to the ESP32's internal flash/PSRAM pins.**  
   - On ESP32-classic, avoid `GPIO6–11` (internal flash) and `GPIO16–17` on PSRAM modules.
   - On ESP32-S3, avoid `GPIO26–37` (internal flash/PSRAM), strapping pins (`0`, `3`, `45`, `46`), USB (`19`, `20`), and UART0 (`43`, `44`).
   - Use the verified IOMUX pin mappings in [reference/hardware-blueprint.md](../reference/hardware-blueprint.md).
4. **In-circuit vs. desoldered reading.**  
   If clipping onto a chip soldered to a powered-off board, the host SoC may back-power through `VCC` and contend on the SPI bus. Never power the board's main supply while probing with an external dumper.

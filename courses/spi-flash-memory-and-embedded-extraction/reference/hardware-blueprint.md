# Hardware & Protocol Blueprint

Dense engineering reference preserving exact pinouts, voltage guardrails, opcodes, register bitfields, struct offsets, and wire protocol frames for the ESP32 SPI NAND / SPI NOR / Serial EEPROM dumper architecture.

---

## 1. Dual-Board Pinouts (`src/board_pins.h`)

| Flash Pin | Function | ESP32-classic (`VSPI` / `SPI3_HOST`) | ESP32-S3 (`FSPI` / `SPI2_HOST`) |
| :--- | :--- | :--- | :--- |
| `CLK` | SPI Clock | `GPIO 18` | `GPIO 12` |
| `DI` / `SIO0` | `MOSI` / IO0 | `GPIO 23` | `GPIO 11` |
| `DO` / `SIO1` | `MISO` / IO1 | `GPIO 19` | `GPIO 13` |
| `WP#` / `SIO2` | IO2 (quad only) | `GPIO 22` | `GPIO 14` |
| `HOLD#` / `SIO3` | IO3 (quad only) | `GPIO 21` | `GPIO 9` |
| `CS#` | Chip Select | `GPIO 5` | `GPIO 10` |
| `VCC` | Supply (3.3 V or via level shifter) | `3V3` | `3V3` |
| `GND` | Ground | `GND` | `GND` |

### Forbidden GPIOs (Never Use!)
- **ESP32-classic:** `GPIO 6–11` (internal flash `SPI0`/`SPI1`), `GPIO 16–17` on PSRAM modules.
- **ESP32-S3:** `GPIO 26–37` (internal flash/PSRAM), strapping (`0`, `3`, `45`, `46`), USB (`19`, `20`), UART0 (`43`, `44`).

### I2C Serial EEPROM Pin-Lending (24xx in the Same SOIC-8 Clip)
- `SDA` shares **`MOSI` (`SIO0`)**
- `SCL` shares **`CLK`**
- `WP` is weakly held **HIGH** (read-only safety)

### Electrical Safety Notes
- **3.3 V vs 1.8 V:** `MT29F2G01ABAGD` is **3.3 V** (direct ESP32 GPIO OK); `MT29F2G01ABBGD` is **1.8 V** (requires 1.8 V supply + bidirectional level shifter!).
- **Decoupling & Wiring:** Keep jumpers short (< 10 cm) and place a **100 nF ceramic capacitor** directly across `VCC`/`GND`.
- **Write Protection:** Pull `CS#` high (`10 kΩ` to `VCC`) so resets never clock spurious commands.

---

## 2. Reference SPI NAND Chips (`db/chips/` & `db/profiles/`)

| Parameter | Micron `MT29F2G01ABAGD` | Dosilicon `DS35Q1GA` |
| :--- | :--- | :--- |
| JEDEC ID (`9Fh` + dummy) | `0x2C 0x24` | `0xE5 0x71` |
| Capacity | 2 Gbit (256 MiB usable) | 1 Gbit (128 MiB usable) |
| Voltage (`vcc_mv`) | `3300 mV` | `3300 mV` |
| Page size (main + spare) | `2176 B` (`2048 + 128`) | `2112 B` (`2048 + 64`) |
| Pages per block | `64` (`page_addr_bits = 6`) | `64` (`page_addr_bits = 6`) |
| Total blocks | `2048` | `1024` |
| Planes | **`2`** (block bit `RA6` selects plane; col bit `12` = `0x1000`) | `1` |
| ECC engine / strength | 8-bit / 512 B (`micron3`: `SR[6:4]`, mask `0x07`) | 4-bit / 512 B (`generic2`: `SR[5:4]`, mask `0x03`) |
| QE bit (`B0h`) | **None** (`qe.has: false`) | **`0x01`** (`B0h` bit 0) |
| BBM (`offset`, `length`, `good`, `pages`) | `0`, `1`, `0xFF`, `[first]` | `0`, `2`, `0xFF`, `[first]` |
| OOB free regions | `[[2, 62]]` | `[[2, 6], [16, 8], [32, 8], [48, 8]]` |
| OOB ECC regions | `[[64, 64]]` | `[[8, 8], [24, 8], [40, 8], [56, 8]]` |

### Key SPI NAND Opcodes
| Command | Opcode | Notes |
| :--- | :--- | :--- |
| `RESET` | `FFh` | Reset chip to idle |
| `PAGE READ` | `13h` | Load array row (24-bit row address) into plane cache |
| `READ FROM CACHE` (x1) | `0Bh` | 16-bit col (incl. plane bit) + 8-bit dummy |
| `READ FROM CACHE` (x4) | `6Bh` | 1-1-4 quad data phase, 16-bit col + 8-bit dummy |
| `GET FEATURE` / `SET FEATURE` | `0Fh` / `1Fh` | No `WRITE ENABLE` required |
| `READ ID` | `9Fh` | + 1 dummy byte (`00h`) for SPI NAND; plain for SPI NOR |

### Feature Registers (Micron MT29F2G01 Semantics)
| Addr | Name | Key Bits |
| :--- | :--- | :--- |
| `A0h` | Block Lock | `BP0–3`, `TB` (protects PROGRAM/ERASE only — reads always allowed) |
| `B0h` | Configuration | **`ECC_EN` (bit 4)**, `CFG0–2`, `LOT_EN`. No QE bit on Micron. (Dosilicon uses `B0h` bit `0` for `QE`.) |
| `C0h` | Status | `OIP`, `WEL`, `E_Fail`, `P_Fail`, **`ECCS0–2` (bits 4–6 on Micron; bits 4–5 on Dosilicon)** |

---

## 3. Flat 128-Byte Profile Struct (`active_profile_t`, Schema v2)

All fields are **naturally aligned** (little-endian), verified with `static_assert` in `src/nand_profile.h`:

| Byte Offset | Size | Field(s) | Notes |
| :--- | :--- | :--- | :--- |
| `0` | `24` | `name[24]` | NUL-terminated, `strlen <= 23` |
| `24` | `4` | `id_mfr, id_dev, id_dev2, id_flags` | `id_flags & 0x01` = `dev2` valid |
| `28` | `16` | `page_size, spare_size, pages_per_block, total_blocks` (`u32` each) | For NOR/EEPROM: `spare_size = 0` |
| `44` | `10` | `op_page_read, op_read_cache, op_read_cache_x4, op_get_feat, op_set_feat, op_status_addr, op_cfg_addr, ecc_en_bit, ecc_shift, ecc_mask` | SPI NAND register/opcode map |
| `54` | `16` | `ecc_map[16]` | Field value → `0=OK, 1=CORRECTED, 2=REFRESH, 3=UNCORRECTABLE` |
| `70` | `7` | `status2_reg, id_method, id_n_bytes, qe_addr, qe_bit, read_mode, planes` | `id_method`: `0=addr, 1=dummy, 2=none (NOR)` |
| `77` | `1` | `family` | `0=SPI NAND, 1=SPI NOR, 2=I2C EEPROM, 3=SPI EEPROM` |
| `78` | `2` | `vcc_mv` (`u16`) | Supply voltage in mV (e.g. `3300`) |
| `80` | `6` | `bbm_off, bbm_len, bbm_good, oob_free_n, oob_ecc_n, bbm_pages` | `bbm_pages`: `0x01=first, 0x02=second, 0x04=last` |
| `86` | `32` | `oob_free[8]` (`u16`), `oob_ecc[8]` (`u16`) | Up to 4 × `(offset, length)` pairs each |
| `118` | `5` | `addr_bytes, addr4_mode, dummy_x1, dummy_x4, qer` | SPI NOR v2 tail (`addr4_mode`: `0=3B, 1=native, 2=B7h, 3=WREN+B7h`) |
| `123` | `2` | `dev_addr_bits, dev_addr_shift` | EEPROM upper address bits |
| `125` | `3` | `_pad1[3]` | Zero padding → total size = **128 bytes** |

---

## 4. Wire Protocol v2 (`NANDMP`) & Command Session v3 (`NRSP`)

### Command Session (`I` / `P` / `A` / `G`)
- `'I'` → 40-byte info payload (session ver `u8`, schema ver `u8`, max page `u32`, NAND ID[3], state `u8` [`0=resident, 1=unknown, 2=ambiguous, 3=pushed, 4=sfdp, 5=picked`], name[24], NOR ID[3], family `u8`, I2C ACK mask `u8`, SPI EEPROM status `u8`).
- `'P'` + 138-byte `PRF` blob → verifies tiers 1–3 + ID/presence, **stages** (not live), replies with 53-byte echo.
- `'A'` + 4-byte LE CRC32 → **arms** staged profile only if CRC matches exact staged blob.
- `'G'` → starts dump stream (refused if a pushed profile is still unarmed).

Response frame for `I`/`P`/`A` and refused `G`:
```text
"NRSP" (4B) | cmd (u8) | status (u8) | len (u16 LE) | payload (len B) | crc32 (u32 LE)
```

### 32-Byte `NANDMP` v2 Dump Header (`struct` format `<6sBBHHHHIBBBBII`)
| Offset | Size | Field | Value / Meaning |
| :--- | :--- | :--- | :--- |
| `0` | `6` | `magic` | ASCII `"NANDMP"` |
| `6` | `1` | `proto_version` | `2` (per-page CRC32 supported) |
| `7` | `1` | `flags` | `0x01=ECC_ON, 0x02=QUAD, 0x04=VERIFY, 0x08=PAGECRC, 0x10=NOR, 0x20=EEPROM, 0x40=I2C` |
| `8` | `2` | `page_size` | Total bytes/frame (main + spare) |
| `10` | `2` | `spare_size` | Spare bytes (`0` for NOR/EEPROM) |
| `12` | `2` | `pages_per_block` | Pages per erase block |
| `14` | `2` | `total_blocks` | Erase block count |
| `16` | `4` | `total_pages` | Total page count |
| `20` | `1` | `mfr_id` | Manufacturer ID (or I2C address if `I2C`) |
| `21` | `1` | `dev_id` | Device ID |
| `22` | `1` | `page_addr_bits` | `log2(pages_per_block)` |
| `23` | `1` | `reserved` | `0` |
| `24` | `4` | `total_bytes` | `total_pages * page_size` |
| `28` | `4` | `crc32` | Reflected IEEE CRC32 (`0xEDB88320`) of bytes `0..27` |

**Per-page frame (proto v2, `flags & 0x08`):** `[page_size data bytes][4-byte LE CRC32 of data]`.

**Micron `MT29F2G01` golden 32-byte vector (`flags = 0`):**
```text
4e414e444d5002008008800040000008000002002c2406000000001103ace564
```

---

## 5. Session v4/v5 Extensions, Serial Knocks & Chip Hat Controls

| Command / Knock | Direction / Payload | Meaning |
| :--- | :--- | :--- |
| `'R'` | `<start u32 LE> <count u32 LE>` | Range dump slice (returns `NANDMP` stream or `E_BAD_RANGE`) |
| `'X'` | `<count u16 LE> <page u32 LE>...` (max 64) | Selective page re-read for surgical `.badpages.json` healing |
| `'C'` | `<clock u32> <flags u8> <retries u8> <batch u8> <rsv u8> <mask u32>` | Query (`mask=0`) or update runtime config |
| `"NBIN"` → `"NOK!"` | USB-CDC / UART knock | Enters silent binary session mode |
| `"SERP"` → `"SOK!"` | USB-CDC / UART knock | Enters read-only `flashrom` `serprog` bridge |

### Optional ESP32-S3 Chip Hat Pins (`hardware/esp32-chip-hat/`)
| Signal | ESP32-S3 GPIO | ESP32-classic GPIO | Function |
| :--- | :--- | :--- | :--- |
| `HAT_PIN_VCC_EN` (`TGT_VCC_EN#`) | `GPIO 15` | `GPIO 25` | Active-LOW P-FET (`AO3401A`) target power switch |
| `HAT_PIN_RW_SENSE` | `GPIO 16` | `GPIO 26` | Physical `RO/RW` slide switch (`LOW`=RO, pulled down to `GND`) |

### ESP32-S3 Super Mini Carrier v2.1 (`hardware/esp32-s3-supermini-carrier/`, `82 × 48 mm`)
All signals sit on the `ESP32-S3 FH4R2` Super Mini's **2×9 castellated edges** (`15.24 mm` row spacing; USB-C bottom, `C3` ceramic antenna top under an `F.Cu` + `B.Cu` `ANTENNA_KEEPOUT` rule area at `x=9.3..21.9, y=0..7.2 mm`).

| Left Edge (`J1L`, 1→9) | Net | Function | Right Edge (`J1R`, 1→9) | Net | Function |
| :--- | :--- | :--- | :--- | :--- | :--- |
| 1 | `5V` | USB VBUS → `D3` (`B5819W`) → `V_SYS` | 1 (`GPIO43`) | `UART_TX` | Target UART TX (`J5.1`, via `R20`/`D6`) |
| 2 | `GND` | Common ground | 2 (`GPIO44`) | `UART_RX` | Target UART RX (`J5.2`, via `R21`/`D6`) |
| 3 | `3V3` | Host logic supply | 3 (`GPIO1`) | `OLED_SDA` | `Wire1` (`I2C1`) OLED SDA (`J4.4`) |
| 4 (`GPIO13`) | `SPI_D1` | `FSPIQ` (MISO / IO1) | 4 (`GPIO2`) | `OLED_SCL` | `Wire1` (`I2C1`) OLED SCL (`J4.3`) |
| 5 (`GPIO12`) | `SPI_CLK` | `FSPICLK` | 5 (`GPIO3`) | `BUZZ_EN` | Piezo buzzer PWM (`Q3` `BSS138` gate) |
| 6 (`GPIO11`) | `SPI_D0` | `FSPID` (MOSI / IO0) | 6 (`GPIO4`) | `VTGT_ADC` | `V_TGT / 2` ADC (`10k/10k` + `100nF`) |
| 7 (`GPIO10`) | `SPI_CS` | `FSPICS0` | 7 (`GPIO5`) | `TGT_VCC_EN` | Active-HIGH power switch (`Q2→Q1`) |
| 8 (`GPIO9`) | `SPI_D3` | `FSPIHD` (IO3) | 8 (`GPIO6`) | `RW_SENSE` | `SW2` interlock (`LOW=RO`, `HIGH=RW`) |
| 9 (`GPIO8`) | `SPI_D2` | IO2 (GPIO matrix) | 9 (`GPIO7`) | `VBAT_ADC` | `VBAT / 2` ADC (`100k/100k` + `100nF`) |

| Auxiliary Header | Pinout | Safety / Compatibility Note |
| :--- | :--- | :--- |
| `J4` (OLED `I2C1`) | `1=GND, 2=3V3, 3=SCL, 4=SDA` | Relies on module `4.7–10 kΩ` pull-ups at `400 kHz`; verify pin order! |
| `J5` (Target UART) | `1=TX, 2=RX, 3=GND` | `3.3 V` logic only (`USBLC6-2SC6` ESD + `1 kΩ`); ROM emits boot logs on `GPIO43` at reset. |
| `J6` (`BAT_LINK`) | `1=B+/VBAT, 2=-/GND` | Placed clear of the USB-C plug lane; jumpers to Super Mini `B+/B-` pads. |
| `J7` (`JST-PH` 2P) | `1=+ (VBAT_CELL), 2=- (GND)` | Verify pack polarity before plugging in; `SW3` disconnects `J7.1` for `0 µA` OFF drain. |

> **Battery dropout note:** `D4` (`B5819W`, `~0.35–0.45 V`) + `U1` (`AP2112K-3.3`) means regulated `3.3 V` target power requires **`VBAT ≳ 3.8 V`** on battery-only operation (`1.8 V` mode holds regulation down to `~2.3 V`). Use USB-C for depleted cells on `3.3 V` targets.
> **SI / IPC routing specs (v2.1 polished):** Explicit `0.45 mm` `F.Cu` `5V` trunk (`0` vias, `≥ 1.185 mm` from `J1R` and `≥ 1.465 mm` from `J1L.2–9`, `90°` `B.Cu` crossings), `3W` (`0.66 mm`) clock spacing on `SPI_CLK`/`TGT_CLK` outside `2.2 mm` pad fanouts, `F.Cu`-preferred SPI bus (`642` segments, `135` vias, `SPI_D0` `B.Cu` cut `16.2 mm`), rated **1–20 MHz** Quad-SPI (`3.3 V` with short clip leads).

# Reference Hardware Blueprint — ARM64 Smartphone SoC (`MSM8917` / Snapdragon 425)

> **Purpose:** Complete, sanitized low-level hardware mapping for our reference ARM64 board (Qualcomm `MSM8917`, 4× Cortex-A53, 1.5 GiB LPDDR3, 16 GB eMMC, dual-PMIC `PM8937` + `SM5703`). Every bus, GPIO pin, 7-bit I2C address, voltage rail, register bitfield, init sequence, and memory range below comes from real bring-up work, with all unique unit identifiers (IMEI, MAC, PINs, serials, personal paths) scrubbed.

---

## 1. SoC Core, Boot & Reserved Memory Blueprint

| Subsystem | Silicon / Specification | Mainline Linux Driver / Interface |
| :--- | :--- | :--- |
| **CPU & Boot** | 4× ARMv8 Cortex-A53 (`aarch64`), `ELF32` `aboot` + `ELF64` TrustZone (`EL3`), empty `hyp` (`EL2`) | `psci` v1.0, `qcom_scm` (`smc arm 64`) |
| **Memory** | 1.5 GiB LPDDR3 (`1443 MiB` usable after carveouts) + `zstd` ZRAM | Standard `arm64` mm + `zram` |
| **Storage** | 14.67 GiB eMMC (`HS400`, `mmcblk0`, 46 GPT partitions after merge) + microSD (`mmcblk1`) | `sdhci-msm` (`&sdhc_1`, `&sdhc_2`) |
| **GPU** | Qualcomm Adreno 308 (`1c00000.gpu`, needs `qcom/a300_pm4.fw` + `a300_pfp.fw`) | `msm` DRM + Mesa Freedreno (`/dev/dri/renderD128`) |
| **Physical Keys & Haptics** | Volume Up (`GPIO 127`), Home (`GPIO 128`), Power & Volume Down (`PM8937 PON`), ERM motor (`sm5703_ldo2` 3.3 V) | `gpio-keys`, `pm8941-pwrkey`, `regulator-haptic` |
| **Hardware RNG** | Qualcomm PRNG | `/dev/hwrng` (`qcom-rng`) |

### Complete Reserved Memory Map (`no-map` / `ramoops` Carveouts)

| Region | Physical Base | Size (Hex) | Size (MiB) | Purpose & Trap Note |
| :--- | :--- | :--- | :--- | :--- |
| `ramoops` (`pstore`) | `0x86000000` | `0x00100000` | `1 MiB` | Persistent warm-reboot crash/console ring (`/sys/fs/pstore/console-ramoops-0`) |
| `mpss_mem` | `0x86800000` | `0x05a00000` | `90 MiB` | Hexagon 4G LTE Modem DSP (inside `128 MiB` PIL pool `0x86800000..0x8e7fffff`) |
| `adsp_mem` | Dynamic in pool | `0x01800000` | `24 MiB` | Hexagon Audio DSP (**Note:** generic `msm8917.dtsi` reserves only `17 MiB` → PIL fails!) |
| `wcnss_mem` | Dynamic in pool | `0x00700000` | `7 MiB` | Pronto v3 Wi-Fi/BT processor |
| `gps_mem` | Dynamic in pool | `0x00200000` | `2 MiB` | GNSS / GPS receiver carveout |
| `mba_mem` | Dynamic in pool | `0x00100000` | `1 MiB` | Modem Boot Authenticator (Pool total = `124 MiB` ≤ `128 MiB`) |
| `venus_mem` | `0x8e800000` | `0x00400000` | `4 MiB` | Video codec processor (placed in separate window `0x8e800000..0x8fffffff` so pool never overflows) |

---

## 2. All 6 I2C Buses & Connected Peripheral Chips

| Linux Bus | Controller Type | Pins (`SDA` / `SCL`) | Connected Chip(s) (7-bit Addr) | Control GPIOs & Power Rails | Mainline / Custom Driver |
| :--- | :--- | :--- | :--- | :--- | :--- |
| `i2c-0` (`i2c-muic`) | Bit-banged `i2c-gpio` | `GPIO 16` / `GPIO 17` | **SM5703 MUIC** (`0x25`) | `IRQ`: `GPIO 28` | Upstream `extcon-sm5502` (`siliconmitus,sm5703-muic`) |
| `i2c-1` (`i2c-sm5703`) | Bit-banged `i2c-gpio` | `GPIO 18` / `GPIO 19` | **SM5703 PMIC / Charger / Torch** (`0x49`) | `nCHG`: `GPIO 129` (active-low charge enable) | `sm5703-regulator` (6 rails + `sm5703_vbus` OTG + `sm5703-charger` + `white:torch`) |
| `i2c-2` (`i2c-fg`) | Bit-banged `i2c-gpio` | `GPIO 6` / `GPIO 7` | **SM5703 Fuel Gauge** (`0x71`) | Battery sense lines | `sm5703_fg` (`sm5703-battery` power supply) |
| `i2c-3` (`i2c-tkey`) | Bit-banged `i2c-gpio` | `GPIO 20` / `GPIO 21` | **ABOV A96T316AU Touchkeys** (`0x20`) | `IRQ`: `GPIO 124` (falling); VDD: `GPIO 95` (`2.8 V`, 150 ms boot delay) | `abov_a96t316` (`KEY_APPSELECT`, `KEY_BACK`) |
| `i2c-4` (`blsp1_i2c3`) | Hardware QUP (`78b7000`) | `GPIO 10` / `GPIO 11` | **Imagis IST3038H Touchscreen** (`0x50`) | `IRQ`: `GPIO 65`; Power: `GPIO 91` | Upstream `imagis` (+ `BIT(27)` burst fix & `i2c_set_clientdata` suspend fix) |
| `i2c-5` (`blsp2_i2c2`) | Hardware QUP (`7af6000`) | `GPIO 22` / `GPIO 23` | **ST LIS2HH12** Accel (`0x1D`) + **Sensortek STK3013** Prox/Light (`0x48`) | Accel `IRQ`: `GPIO 42` (`mount-matrix` `-1,-1,-1`); Prox `IRQ`: `GPIO 43`; Rails: `sm5703_ldo1` (2.8 V) + `pm8937_l17` (2.8 V IR LED) | Upstream `st_accel_i2c` + `stk3310` |

*(Note: Front selfie flash LED **`kinetic,ktd2692`** uses a single-wire pulse protocol on `GPIO 40`, not I2C.)*

---

## 3. Detailed Register Maps & Hardware Protocols

### 3.1 SM5703 Auxiliary PMIC (`0x49`)
- **Device ID (`0x1E`):** Reads `0x01`.
- **Operation Mode State Machine (`SM5703_REG_CNTL` = `0x0C`, bits `[2:0]`):**
  - `0x04` (`CHARGING_OFF`): USB VBUS powers `VSYS`, battery charging paused (with `nCHG` `GPIO 129` HIGH — used for 80% Server Mode battery hold).
  - `0x05` (`CHARGING_ON`): Normal battery charging from USB/wall adapter (can also power rear torch when `VBUSOK` is true).
  - `0x06` (`FLASH_BOOST`, `4.5 V`): Boosts battery to drive rear torch LED when unplugged.
  - `0x07` (`USB_OTG`, `5.0 V` / `0.9 A`): Boosts battery onto USB VBUS to power unpowered OTG peripherals (and can simultaneously power rear torch).
- **Voltage Rail Registers:**
  - `USBLDO1` / `USBLDO2` (fixed `4.8 V`): Enable bits `6` and `7` in `0x0C`.
  - `LDO1` (`0x1A`), `LDO2` (`0x1B`), `LDO3` (`0x1C`): Bit `3` = enable; bits `[2:0]` index `[1.5, 1.8, 2.6, 2.8, 3.0, 3.3, 3.3, 3.3] V`.
  - `BUCK` (`0x1D`): Bit `6` = enable; bits `[4:0]` = `1.0..3.0 V`.
- **Rear Torch Current:** `FLED_CNTL1` / `FLED_CNTL3` → `/sys/class/leds/white:torch` (`0..12` = `20..130 mA`).

### 3.2 SM5703 Battery Fuel Gauge (`0x71`, 16-bit Little-Endian Fixed-Point)
| Register | Name | Encoding Formula |
| :--- | :--- | :--- |
| `0x00` | Device ID | `0x000A` |
| `0x05` | State of Charge (SOC %) | `(raw & 0xFF00) >> 8` |
| `0x06` / `0x07` | OCV / Live Voltage (`mV`) | `(((raw & 0x0700) >> 8) * 1000) + (((raw & 0x00FF) * 1000) / 256)` |
| `0x08` | Signed Current (`mA`) | Bit `15` = sign (`1` = discharging); magnitude = same `3.8` fixed-point formula |
| `0x09` | Signed Temperature (`0.1 °C`) | Bit `15` = sign; integer + fractional byte |

### 3.3 ABOV A96T316AU Capacitive Touchkeys (`0x20`)
- **Wire Quirk:** Must wait `>= 150 ms` after powering `GPIO 95`, and perform **two separate `STOP`-terminated I2C transfers** (`write reg + STOP`, then `read byte + STOP`), never combined SMBus `REPEATED-START`.
- **Firmware Version:** Healthy read returns `0x0B` (`0x00` means MCU still in reset or wrong I2C framing).
- **Button Status Register (`0x07`):**
  - Bits `[1:0]` = Recents key (`KEY_APPSELECT`); Bits `[3:2]` = Back key (`KEY_BACK`).
  - Field values: `0` = no change, `1` = released, `2` = pressed (`pressed = !(val % 2)`).

### 3.4 Imagis IST3038H Touchscreen (`0x50`)
- **Interrupt Status Register:** `0xB00B0104`
- **Touch Coordinate Register:** `0xB00B0108 | BIT(27)` = **`0xB80B0108`** (`protocol_b = true`). Omitting `BIT(27)` leaves coordinates stuck forever while `BTN_TOUCH` still fires!

---

## 4. Display Panel Blueprint (`EA8061S_AMS498QV01` 540×960 Super AMOLED)

- **Bus:** `mdss_dsi0` (`1a94000.dsi`), `2` data lanes (`data-lanes = <0 1>`), `qcom,dsi-phy-regulator-ldo-mode`, `dsi_hs_mode` (no `MIPI_DSI_MODE_LPM`).
- **Power & Reset:** `vdd3` = `GPIO 64` (`3.0 V`, active-high, boot-on); `vddio` = `pm8937_l6` (`1.8 V`); `reset` = `GPIO 60` (active-low: High `20 ms` → Low `20 ms` → High `150 ms`, with `prepare_prev_first = true` for LP11 before reset).
- **Timings:** `540×960 @ 60 Hz`, `24 bpp`; `hfp=126, hpw=1, hbp=43` (`htotal=710`); `vfp=4, vpw=1, vbp=11` (`vtotal=976`); pixel clock = `41,577.6 kHz`; 2-lane DSI bit clock = `498.93 MHz` (vendor target: `500 MHz`).
- **9-Step DCS Initialization Sequence:**
  1. `0xF0, 0x5A, 0x5A` — Unlock Level-1 manufacturer registers ("Test Key Enable")
  2. `0xBA, 0xC4` — Source slew rate
  3. `0xCA, ...` (`33` bytes) — Default 360-nit Gamma 2.2 curve
  4. `0xB2, 0x00, 0x00, 0x00, 0x0A` — AID (AMOLED Impulse Driving) duty cycle (`0x03B3` dimmest 5 nit → `0x000A` brightest 360 nit across 45/62 calibrated steps)
  5. `0xB6, 0xCC, 0x87` — ELVSS negative OLED cathode voltage
  6. `0xF7, 0x03` — Latch Gamma & AID update
  7. `0xB8, 0x19, 0x00` — A-swire setting
  8. `0x11` (`Exit Sleep`) → `msleep(20)` → `0xF0, 0xA5, 0xA5` (Lock Test Key) → `msleep(120)`
  9. `0x29` (`Set Display On`) — **Mandatory!**

---

## 5. Complete Dual-Camera & Autofocus Blueprint (`MIPI-CSI2` + `CCI`)

| Component | CCI I2C Bus & 7-bit Addr | Clocks & GPIOs | Power Rails | MIPI-CSI2 Lanes & Link Freq | Mainline Linux Driver & Format |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **Rear 8 MP Sensor** (`SK Hynix HI-846`, Chip ID `0x0846`) | `cci_i2c0` (`GPIO 29/30`) @ `0x20` | `MCLK0` = `GPIO 26` (`24 MHz`), `RESET0` = `GPIO 36` (active-low; `2 ms` power settle + `5 ms` post-reset!) | `vdda` = `pm8937_l22` (`2.8 V`), `vddd` = `GPIO 92` (`1.2 V`), `vddio` = `GPIO 39` (`1.8 V`) | `CSIPHY0`: `clock-lanes=<7>`, `data-lanes=<0 1 2 3>` (4-lane); `200`/`360 MHz` (`720 Mbps/lane` @ `3264×2448@30fps`) | `hi846.ko` (`SGBRG10_1X10`, `rotation = <270>`) |
| **Rear Autofocus VCM** (`Zinitix ZC535`, ID `0x53 0x03`) | `cci_i2c0` (`GPIO 29/30`) @ `0x0C` (8-bit `0x18`) | I2C controlled (`0x02` power, `0x03/0x04` 10-bit DAC) | `vdd` = `pm8937_l10` (`2.8 V`), `vin` = `GPIO 39` (`1.8 V`) | Linked to `hi846` via `lens-focus = <&rear_cam_vcm>` | `dw9768.ko` (`MEDIA_ENT_F_LENS`, `V4L2_CID_FOCUS_ABSOLUTE` `0..1023`) |
| **Rear Module EEPROM** (`ZC535` eFlash) | `cci_i2c0` (`GPIO 29/30`) @ `0x58` (8-bit `0xB0`) | Max **12-byte** Qualcomm CCI FIFO read (use 8-byte chunks!) | `pm8937_l10` + `GPIO 39` | — | Factory module header & calibration |
| **Front 5 MP Sensor** (`Samsung S5K5E3YX`, Chip ID `0x5E30`) | `cci_i2c1` (`GPIO 31/32`) @ `0x10` | `MCLK1` = `GPIO 27` (`24 MHz`), `RESET1` = `GPIO 38` (active-low) | Shared `pm8937_l22`, `GPIO 92`, `GPIO 39` | `CSIPHY1`: `clock-lanes=<7>`, `data-lanes=<0 1>` (2-lane); `448 MHz` (`179.2 Mpix/s` @ `2576×1932@30fps`) | `s5k5e3yx.ko` (`v4l2-cci`, `SGRBG10_1X10`, `rotation = <270>`) |
| **Flash LEDs** (Rear / Front) | `SM5703` (`0x49`) / `KTD2692` (`GPIO 40`) | Single-wire pulse on `GPIO 40` | Battery / SM5703 boost | — | `/sys/class/leds/white:torch` & `/sys/class/leds/led` |

---

## 6. Annotated Healthy Boot Telemetry (`dmesg` Signatures)

```text
[    0.000000] psci: PSCIv1.0 detected in firmware.
[    0.010527] smp: Brought up 1 node, 4 CPUs
[    0.035920] ramoops: using 0x100000@0x86000000, ecc: 0
[    0.063381] qcom_scm: convention: smc arm 64             # Proves 64-bit TrustZone EL3 handoff!
[    0.197687] spmi_pmic_arb 200f000.spmi: PMIC arbiter v2
[    0.479241] mmc0: new HS400 MMC card at address 0001
[    1.120000] msm_dpu 1a01000.display-controller: bound 1a94000.dsi
[    1.125000] msm_dpu 1a01000.display-controller: bound 1c00000.gpu
[   12.400000] remoteproc0 (adsp): running   -> ALSA card 0 + Headset Jack
[   12.800000] remoteproc1 (wcnss): running  -> wcn36xx wlan0 + btqcomsmd hci0
[   13.200000] remoteproc2 (modem): running  -> MBA booted, MPSS LTE modem up (qrtr://0)
```

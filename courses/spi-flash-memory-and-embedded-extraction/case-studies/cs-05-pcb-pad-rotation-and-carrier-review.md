# Case Study CS-05 — PCB Pad Rotation, USB-C Clearance & Carrier Review

> **Bug Class:** Coordinate-frame assumptions, mechanical interference & fail-open firmware handlers  
> **Companion Module:** [Module 06 — Carrier PCB Design, Power Protection & Signal Integrity](../modules/06-carrier-pcb-power-and-signal-integrity/lesson.md)  
> **Companion Lab:** [Lab 05 — Carrier Power, Telemetry & UART Bridge](../labs/lab-05-carrier-power-telemetry-and-bridge/README.md)

Every bug below surfaced while building and independently reviewing the **ESP32-S3 Super Mini Carrier v2.1** (`82 × 48 mm`, KiCad 10). Each was caught **before** ordering a single PCB.

---

## Incident 1 — KiCad 10 `.kicad_pcb` Absolute Pad Rotation (`actual 0.0150 mm`)

### 1. Symptom
After routing all 44 nets, KiCad DRC reported a single clearance error:
```text
[clearance]: Clearance violation (clearance 0.1500 mm; actual 0.0150 mm)
    @(61.5000 mm, 12.8500 mm): Pad 2 [GND] of C4 on F.Cu
    @(67.0000 mm, 12.0000 mm): Track [VTGT_ADC] on F.Cu, length 9.2500 mm
```

### 2. Misleading Hypothesis
At first glance, the Python router looked buggy: `C4` is a `0805` capacitor rotated `90°`, so its `1.0 × 1.45 mm` pads should be `1.45` wide by `1.0` tall (`y` top edge = `12.85 - 0.50 = 12.35 mm`, leaving `0.24 mm` clear to a `0.22 mm` track at `y = 12.00 mm`).

### 3. Ground-Truth Evidence
Checking the arithmetic against DRC's `0.0150 mm` number exposed the truth to four decimal places:
```text
12.85 (pad center) - 12.11 (track bottom edge) - 0.015 (actual gap) = 0.725 mm = 1.45 / 2
```
The top-side 3D render confirmed it visually: **every** `90°`/`270°` rotated SMD part (`C1`, `C2`, `C3`, `C4`, `C9`, `R1`) had vertical tall-narrow pads sticking out past its own silkscreen bars!

### 4. Root Cause & Fix
Inside a `.kicad_pcb` file, each `(pad ... (at x y [angle]))` stores its **absolute board angle**, not an angle relative to the parent footprint. Our generator script computed `total_rot = (comp.rot + lrot) % 360` for its collision box, but copied the library footprint's raw `(at lx ly)` without writing `total_rot`.

Writing `(at lx ly total_rot)` onto every pad aligned all six rotated SMD parts with their silkscreen and immediately raised `C4`'s clearance from `0.015 mm` to `0.240 mm` (**0 DRC errors**).

---

## Incident 2 — `J4` Rotated `270°` Instead of `90°` (Y-Down Coordinate Trap)

### 1. Symptom
The first v2.1 auto-route run aborted on the very first net:
```text
RuntimeError: Failed to route net VBAT_CELL from J7.1 (22.80,42.50) to SW3.1 (11.50,42.50)
```

### 2. Misleading Hypothesis
`J7` and `SW3` were right next to each other along an open bottom corridor — how could the first net fail?

### 3. Ground-Truth Evidence
KiCad uses **Y-down** screen coordinates, so counter-clockwise rotation flips intuition:
- `rot=270°` mapped `J4`'s pins `(0, +2.54, +5.08, +7.62)` **LEFT** onto `x = 30.0..22.38`, landing `J4.4` directly on top of `J7.1` (`22.8, 42.5`)!
- `rot=90°` mapped `J4`'s pins **RIGHT** onto `x = 30.0..37.62`, leaving generous open space clear of both `J7` and `R17`.

### 4. Principle
Never guess rotation sign in a Y-down CAD frame. Verify exact pad world coordinates `(x, y)` before trusting placement.

---

## Incident 3 — Clean DRC ≠ Clean Mechanics (`J6` USB-C Collision & LiPo Dropout)

### 1. Symptom
ERC passed (`0` errors), DRC passed (`0` errors, `0` warnings), and BOM↔CPL matched `56/56`. Yet an independent review flagged two real-world hardware failures:
1. **`J6` (`BAT_LINK` header)** sat at `(14.5, 35.8)` — **~4.8 mm straight in front of the ESP32-S3 Super Mini's USB-C port**, where any USB-C cable overmold would collide with DuPont wires on a flat build.
2. **1S LiPo `3V3_TGT` dropout:** Passing `VBAT` through Schottky diode `D4` (`B5819W`, `~0.4 V`) + `U1` (`AP2112K-3.3`, `~0.1 V`) requires `VBAT ≥ 3.8 V` — leaving the bottom ~50% of a `1S` LiPo unusable for regulated `3.3 V` targets.

### 2. Root Cause & Fix
- **ERC/DRC only check rules inside copper and silkscreen**, not external cable plugs or analog voltage budgets.
- Moved `J6` out of the USB-C lane to `(26.5, 35.8)` (actually saving 18 trace segments and 3 vias!) and documented the `VBAT ≳ 3.8 V` margin clearly (plus the future ideal-diode upgrade path).

---

## Incident 4 — Fail-Open Power Cycle & Unbounded UART Bridge

### 1. Symptom & Root Cause (Independent Firmware Audit)
Two subtle firmware bugs passed every unit test and build check:
1. **`hat_power_cycle()`** left a faulted/shorted `V_TGT` rail **energized** after a button or `[V]` power-cycle, and `loop()` chirped the happy "OK" chime unconditionally — unlike `hat_init()`, which properly cut power on fault.
2. **`hat_uart_bridge()`** had an unbounded `while (Serial1.available())` pump: a continuous target stream (wrong baud rate or floating RX pin) could starve `Serial.available()` forever, trapping the user inside the bridge with no way to press `Ctrl+]` (`0x1D`). It also left the RGB LED stuck purple and the OLED stuck on `"UART BRIDGE"` after exiting.
3. **`hat_oled.cpp`** ignored `Wire1.endTransmission()` return codes inside `oled_write_page()`, causing `~1.76 s` blocking stalls (`88 × 20 ms` timeouts) if the OLED was unplugged mid-session.

### 2. Fix & Principle
- **Fail closed on safety paths:** Both `hat_init()` and `hat_power_cycle()` now cut `V_TGT`, display `"FAULT - PWR OFF"`, and chirp the fault tone.
- **Bound every I/O pump:** Cap `Serial1` reads to `64` bytes per tick so host escape handling always runs, and restore idle LED/OLED state on exit.
- **Fail fast on optional buses:** Check every `endTransmission()` result and clear `s_present = false` on the first NACK.

---

## Incident 5 — `5V` Hugging `J1L`, `12.5 mm` Clock Crosstalk & `42.2 mm` `B.Cu` Slot

### 1. Symptom & Evidence
KiCad DRC passed with **0 errors**, yet a dedicated signal-integrity measurement script exposed three real layout weaknesses in the first v2.1 auto-route:
- **`5V` trace** ran `0.220 mm` beside all `J1L.2–9` SPI pins and parallel to `SPI_D2` for **`20.2 mm` at `0.210 mm`** (hand-solder bridge risk next to `3.3 V` GPIOs).
- **`TGT_CLK` ↔ `TGT_D1`** ran parallel for **`12.5 mm` at `0.280 mm`** (`~1.3W`, violating the `3W` clock-spacing rule).
- **`SPI_D0`** cut **`42.2 mm`** across the `B.Cu` ground plane, forcing long return-current detours.

### 2. Root Cause & Fix
Auto-routers optimize only for shortest legal path, not crosstalk or ground-plane continuity. Routing an explicit **`0.45 mm` `F.Cu` `5V` trunk** down the open center corridor (`0` vias, `90°` `B.Cu` crossings), enforcing **`3W` (`0.66 mm`)** clock spacing outside `2.2 mm` pad fanouts, preferring `F.Cu` for the SPI bus, and rotating `C10` `180°` with a pre-stitched GND via produced dramatic gains with zero schematic changes:

| Metric | Before | After |
| :--- | :--- | :--- |
| `5V` gap to `J1L.2–9` | `0.220 mm` | **`1.465 – 16.425 mm`** |
| `5V` parallel `< 0.60 mm` w/ SPI | `20.2 mm` | **`0.0 mm`** |
| `TGT_CLK` ↔ `TGT_D1` parallel `< 0.66 mm` | `12.5 mm` | **`0.0 mm`** |
| `SPI_D0` `B.Cu` ground slot | `42.2 mm` | **`16.2 mm`** |
| Total vias (`642` segments) | `138` | **`135`** |

---

## Reproducible Mini-Drill

Run [Lab 05 — Carrier Power, Telemetry & UART Bridge](../labs/lab-05-carrier-power-telemetry-and-bridge/README.md) and intentionally break each guardrail:
1. Remove `max_target_burst` and watch the `10,000`-byte flood starve `Ctrl+]`.
2. Remove `power_on = False` on `FAULT`/`OFF` and watch `test_power_cycle_fails_closed_on_fault` catch it.
3. Ignore `write_fn()` returning `False` and watch `OledDisplay` waste extra I2C transactions.

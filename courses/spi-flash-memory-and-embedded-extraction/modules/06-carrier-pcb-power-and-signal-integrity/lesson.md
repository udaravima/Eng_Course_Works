# Module 06 — Carrier PCB Design, Power Protection & Signal Integrity

> **Level:** Undergraduate Core · **Optional:** Hardware / Hobbyist Track & Grad / Honors Extensions  
> **Prerequisites:** [Module 05](../05-dual-core-pipes-serprog-and-onfi/lesson.md)  
> **Companion Lab:** [Lab 05 — Carrier Power, Telemetry & UART Bridge](../../labs/lab-05-carrier-power-telemetry-and-bridge/README.md)  
> **Companion Case Study:** [CS-05 — PCB Pad Rotation, USB-C Clearance & Carrier Review](../../case-studies/cs-05-pcb-pad-rotation-and-carrier-review.md)

---

## 1. Why a Carrier Board Exists

On a breadboard, jumper wires look harmless. In real flash extraction, three things go wrong fast:

1. **A short circuit drops USB power.** If a SOIC-8 test clip slips and shorts `3.3 V` to `GND`, a naive board powers the target from the microcontroller's own `3.3 V` regulator — resetting the ESP32 mid-dump and dropping the USB connection.
2. **Voltage mismatch kills chips.** Many modern router and embedded flash chips run at **1.8 V**. Driving a `3.3 V` ESP32 SPI pin straight into a `1.8 V` chip pushes current through its protection diodes and can permanently damage it.
3. **Hidden back-powering fakes a reset.** Even if you cut `VCC` to a target chip, a `3.3 V` logic line left driven HIGH can power the chip backwards through its internal ESD diodes, keeping a stuck chip alive across a "power cycle."

A **carrier PCB** (a custom circuit board that the microcontroller plugs into) solves all three problems systematically.

```text
+---------------------------------------------------------------------------------+
|                         ESP32-S3 Super Mini Carrier v2.1                        |
|                                                                                 |
|  USB-C (5V) ---[ D3 B5819W ]--+                                                 |
|                               +--> V_SYS --+--[ U1 AP2112K-3.3 ]--+             |
|  LiPo (J7) --[ SW3 ]--+-[ D4 ]+            +--[ U2 AP2112K-1.8 ]--+-[ SW1 ]     |
|               ON/OFF  |                                               |         |
|                       +-> J6 (B+ -) -> Module Charger                 v         |
|                       +-> 100k/100k -> GPIO7 (VBAT_ADC)          [ Q1 AO3401A ] |
|                                                                  [ F1 250mA ]   |
|  GPIO5 (EN) ---> [ Q2 BSS138 ] ---> Q1 Gate                           |         |
|  (100k pull-down keeps V_TGT OFF during boot!)                        v         |
|                                                                     V_TGT       |
|  SPI CLK/CS  ---> [ U3 SN74LVC2T45 ] --+                              |         |
|  SPI D0..D3  <--> [ U4 TXS0104E    ] --+--[ 33R ]--[ SRV05-4 ]--> [ J2 / J3 ]   |
|                   (OE tied to V_TGT!)    damping    clamped to    Target Chip   |
|                                                     V_TGT/GND                   |
+---------------------------------------------------------------------------------+
```

---

## 2. Isolated Power, Boot Safety & Clean Power Cycles

### Isolated Dual LDOs
An **LDO** (low-dropout regulator) lowers a higher voltage down to a steady target voltage. This carrier uses two separate LDOs fed from `V_SYS` (not from the ESP32's own `3.3 V` pin):
- **`U1` (`AP2112K-3.3`):** Dedicated `3.3 V` supply for `3.3 V` chips.
- **`U2` (`AP2112K-1.8`):** Dedicated `1.8 V` supply for `1.8 V` chips.
- **`SW1` (SPDT slide switch):** Picks which regulator feeds the target power switch. *(Never flip `SW1` while powered — unplug USB and turn `SW3` OFF first.)*
- **`F1` (`250 mA` PTC resettable fuse):** A self-healing fuse that heats up and limits current if the test clip shorts `V_TGT` to `GND`.

### Boot-Safe High-Side Power Switch
During reset or flashing, microcontroller GPIOs float (sit at no defined voltage). If the target power switch turned ON whenever a pin floated, a `1.8 V` chip could get powered before firmware checks it.

We use a two-transistor **high-side switch**:
- **`Q2` (`BSS138` N-channel MOSFET):** Controlled by `GPIO5` (`active-HIGH`). A **`100 kΩ` pull-down resistor (`R3`)** holds `Q2`'s gate LOW during boot, keeping `Q2` OFF.
- **`Q1` (`AO3401A` P-channel MOSFET):** Placed directly on the positive rail (`V_SEL → V_FUSED`). A pull-up resistor holds `Q1`'s gate at `V_SEL` (OFF) until `Q2` pulls it LOW (ON).

**Result:** Target power stays **physically OFF** during reset, flashing, and any firmware crash before `hat_init()` runs.

### Why a Power Cycle Needs `700 ms` (RC Discharge Math)
When `Q1` turns OFF, the decoupling capacitors on the `V_TGT` rail (`10 µF + 100 nF + 100 nF ≈ 10.2 µF`) stay charged until they bleed down through the `V_TGT` ADC divider (`R13 + R14 = 10 kΩ + 10 kΩ = 20 kΩ`).

Calculate the **RC time constant** ($\tau = R \times C$):
$$\tau = 20{,}000\,\Omega \times 10.2 \times 10^{-6}\,\text{F} = 0.204\,\text{s} = 204\,\text{ms}$$

After one time constant (`204 ms`), `37%` of the voltage is still left (`~1.2 V` on a `3.3 V` rail — enough to keep a flash chip from resetting!). After **`700 ms`** (`≈ 3.4 × τ`), the rail falls below `e^{-3.4} ≈ 3.3%` (`~0.11 V`), guaranteeing a crisp cold reset.

---

## 3. Battery OR-ing, Shelf Drain & the Dropout Trap

A portable bench tool runs from **either** USB-C (`5 V`) **or** a single-cell (`1S`) LiPo battery (`3.3–4.2 V`). Two `B5819W` **Schottky diodes** (`D3` on `5 V`, `D4` on `VBAT`) join both supplies onto `V_SYS`:
- Whichever supply has the higher voltage conducts and feeds `V_SYS`.
- The other diode is reverse-biased, so current **cannot flow backwards** into USB or into the battery.

A mechanical slide switch (**`SW3`**) sits right at the battery connector (`J7.1 → SW3.1 → SW3.2 → VBAT`). When `SW3` is OFF, the battery is physically disconnected from the divider (`R18/R19`), the diode (`D4`), and the module charger (`J6`) — giving **0 µA shelf drain**.

### The Real-World Dropout Trap (Do the Math!)
Every diode and regulator steals a little voltage. On a `1S` LiPo:
- `D4` (`B5819W` Schottky) drops **`~0.35–0.45 V`** at `100 mA`.
- `U1` (`AP2112K-3.3`) needs **`~0.05–0.10 V`** of headroom (up to `0.25 V` at heavier load) to keep `3.30 V` steady.

So regulated `3.3 V` target power requires:
$$V_{\text{BAT,min}} \approx 3.30\,\text{V} + 0.40\,\text{V} + 0.10\,\text{V} = 3.80\,\text{V}$$

Below `~3.80 V`, a `1S` LiPo still has over **50% capacity left**, yet `3V3_TGT` begins to sag! Meanwhile, **`1.8 V` mode** only needs `~1.80 + 0.40 + 0.10 = 2.30 V`, so it stays solid across the entire battery discharge curve.

> **[Grad / Honors Extension]**  
> To eliminate the `~0.4 V` Schottky loss in a future board revision, replace `D3`/`D4` with an **ideal-diode OR-ing controller** (for example, `LM66100` or `TPS2116` using low-$R_{DS(on)}$ P-FETs with `< 20 mV` drop) or add a **buck-boost converter** (such as `TPS63020`) ahead of the `3.3 V` target rail.

---

## 4. Bidirectional Level Shifting, Damping & ESD

A flash tool needs two different kinds of signal pins:
- **`CLK` and `CS#` (Always ESP32 → Chip):** Handled by **`U3` (`SN74LVC2T45DCUR`)**, a fast unidirectional dual transceiver powered from `3V3` on side A and `V_TGT` on side B.
- **`D0–D3` (Bidirectional in Quad-SPI & I2C `SDA`):** Handled by **`U4` (`TXS0104EPWR`)**, an auto-bidirectional 4-bit translator.

Crucially, `U4`'s **Output Enable (`OE`)** pin is pulled up to **`V_TGT`** (not `3.3 V`). When `V_TGT` is OFF, `U4` automatically enters **Hi-Z** (high-impedance / disconnected), eliminating back-powering!

To protect the target and clean up long clip leads:
- **`33 Ω` series resistors (`R8–R12`)** near the translator outputs damp voltage overshoot and ringing.
- **Dual `SRV05-4` ESD arrays (`D1`, `D2`)** clamp static shocks strictly between **`GND` and `V_TGT`** — never `3.3 V` onto a `1.8 V` target.

> **[Hardware / Hobbyist Track]**  
> `TXS0104E` has internal `10 kΩ` pull-ups on both sides. In I2C `24xx` EEPROM mode, that pull-up overrides a weak `INPUT_PULLDOWN` on an address pin if left floating — always let the firmware scan the I2C bus rather than assuming address `0x50`. Also keep clip leads short at `> 12–20 MHz` Quad-SPI so the translator's edge accelerators do not re-trigger on reflections.

---

## 5. Peripheral Isolation, Fail-Fast Drivers & Bounded Loops

When adding convenience peripherals to a flash tool, isolate them so a missing or noisy accessory never breaks a dump:

1. **Separate I2C Buses (`Wire` vs. `Wire1`):** The optional `SSD1306` OLED sits on **`Wire1` (`I2C1`, `GPIO1/2`)**, keeping it completely off `Wire` (`I2C0`) where target `24xx` EEPROMs live.
2. **Fail-Fast I2C Handling:** If an OLED is unplugged mid-session and the driver ignores `endTransmission()` errors, every screen refresh hits `88` timeouts (~`1.76 s` freeze!). Returning `bool` from every write and setting `s_present = false` on the first NACK prevents stalls completely.
3. **Piezo Buzzer Discharge Resistor (`R22 = 1 kΩ`):** A passive piezo crystal acts like a tiny capacitor (`~9 nF`). Putting `1 kΩ` in parallel lets stored charge drain quickly when the MOSFET turns OFF, keeping clicks sharp and loud at `4 kHz`.
4. **Bounded UART Bridge Loop:** A console bridge forwards bytes between USB (`Serial`) and target (`Serial1`). If the target floods bytes continuously (wrong baud rate or floating RX pin), an unbounded `while (Serial1.available())` starves the host loop and traps the user — they can never send `Ctrl+]` (`0x1D`) to exit! Capping each tick to `64` bytes guarantees the escape check always runs.
5. **Fail-Closed Power-Cycle:** Any rail fault detected after a button or menu power-cycle must **turn `V_TGT` back OFF immediately**, update the OLED to `"FAULT - PWR OFF"`, and play a fault chime — never chirp "OK" on a shorted rail.

---

## 6. RF Antenna Keep-Out & PCB Verification Pipeline

Every ESP32 module uses a tiny ceramic or PCB trace antenna. Copper planes or traces directly beneath it detune the antenna and kill WiFi range. In KiCad 10, place an explicit **`ANTENNA_KEEPOUT`** rule area on **both `F.Cu` and `B.Cu`** forbidding tracks, vias, and copper pours.

Before ordering any PCB, run four automated gates in sequence:

```text
gen_schematic.py --> kicad-cli sch erc (0 errors)
        |
        v
gen_pcb.py --> kicad-cli pcb drc --schematic-parity (0 errors, 0 unconnected)
        |
        v
export gerbers + drill + pos.csv --> BOM <-> CPL 1:1 parity check (56/56)
        |
        v
kicad-cli pcb render (top & bottom PNG) --> human visual inspection
```

### IPC-2221/2152 & Signal-Integrity Routing Rules
Even when DRC reports zero errors, a clean 2-layer SPI layout follows three extra rules:
- **Keep DC power trunks off data pin rows:** The carrier routes `5V` as an explicit **`0.45 mm` `F.Cu` trunk** (`0` vias, `~1.34 A` IPC-2221 — `5.4×` the `250 mA` PTC fuse) down the open center corridor (`≥ 1.465 mm` from `J1L.2–9`, `≥ 1.185 mm` from `J1R.1–9`), eliminating hand-solder bridge risk next to `3.3 V` GPIOs and crossing `B.Cu` signals at `90°`.
- **Apply 3W spacing on clocks:** Keeping **`0.66 mm` (`3 × 0.22 mm`)** edge-to-edge clearance around `SPI_CLK` and `TGT_CLK` outside dense `2.2 mm` pad fanouts eliminates long parallel clock-to-data crosstalk runs.
- **Prefer `F.Cu` for high-speed SPI:** Routing `SPI_*` / `TGT_*` mainly on `F.Cu` keeps the `B.Cu` ground plane continuous so fast return currents stay directly under their traces (`642` segments, `135` vias, `SPI_D0` `B.Cu` cut reduced from `42.2 mm` to `16.2 mm`).

> **[Grad / Honors Extension]**  
> Notice that ERC and DRC check *electrical rules*, not *mechanical interference*! A human (or automated 3D-bounding-box check) still needs to verify connector plug clearance (such as USB-C overmold depth), silkscreen polarity markings, and real-world thermal/dropout budgets.

# Check Yourself — Module 06

Try answering each question before opening the answer block.

---

### 1. Why does the carrier feed its `3.3 V` target LDO (`U1`) from `V_SYS` instead of wiring `V_TGT` straight to the ESP32-S3's own `3.3 V` pin?

<details>
<summary>Show answer</summary>

If a SOIC-8 test clip slips and shorts `V_TGT` to `GND`, an isolated LDO + `250 mA` PTC fuse limits the fault current without pulling down the ESP32-S3's own `3.3 V` rail — preventing brown-outs, resets, and dropped USB connections.
</details>

---

### 2. Calculate the discharge time constant $\tau$ if `C_total = 10.2 µF` and the bleed divider is `R13 + R14 = 20 kΩ`. Why is `200 ms` not enough for a cold reset?

<details>
<summary>Show answer</summary>

$$\tau = 20{,}000\,\Omega \times 10.2 \times 10^{-6}\,\text{F} = 204\,\text{ms}$$

At `200 ms` (`≈ 1 τ`), roughly `37%` of the starting voltage remains (`~1.2 V` on a `3.3 V` rail), which can keep a flash chip's internal state alive. Waiting `700 ms` (`≈ 3.4 τ`) lets the rail fall below `~3.3%` (`~0.11 V`) for a clean cold reset.
</details>

---

### 3. On a `1S` LiPo battery (`3.3–4.2 V`), why does `3V3_TGT` start dropping out below `~3.8 V` while `1V8_TGT` keeps working all the way down?

<details>
<summary>Show answer</summary>

Because the battery passes through Schottky diode `D4` (`B5819W`, `~0.35–0.45 V` drop) **plus** the LDO's own dropout (`~0.05–0.10 V`). `3.30 + 0.40 + 0.10 = 3.80 V` is needed to regulate `3.3 V`, whereas `1.80 + 0.40 + 0.10 = 2.30 V` is well below the battery's cutoff voltage.
</details>

---

### 4. Why must `TXS0104E`'s `OE` pin be tied to `V_TGT` instead of `3.3 V`?

<details>
<summary>Show answer</summary>

When `V_TGT` is turned OFF, tying `OE` to `V_TGT` automatically puts all `D0–D3` translator pins into **Hi-Z** (disconnected). If `OE` stayed HIGH at `3.3 V`, signals from the ESP32 could back-power the target chip through its internal ESD diodes even with `VCC` cut.
</details>

---

### 5. What goes wrong in a UART bridge if you write `while (Serial1.available()) Serial.write(Serial1.read());` with no byte cap?

<details>
<summary>Show answer</summary>

If the target sends a continuous stream of bytes (wrong baud rate, floating RX pin, or boot-loop spam), the inner loop never yields back to the host `Serial.available()` check. The user cannot send `Ctrl+]` (`0x1D`) to exit, and on an ESP32 the watchdog timer may even reset the board.
</details>

---

### 6. Why did `kicad-cli pcb drc` pass with 0 errors on a carrier whose `J6` header was sitting directly in front of the USB-C plug?

<details>
<summary>Show answer</summary>

DRC only checks electrical rules (clearances, nets, footprints, pours) inside the board outline. It does **not** model an external USB-C cable overmold plugging into a module perched on top of headers — which is why mechanical clearance reviews and visual renders are essential.
</details>

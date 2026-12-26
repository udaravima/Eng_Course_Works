# Lab 05 — Carrier Power, Telemetry & UART Bridge

> **Companion Module:** [Module 06 — Carrier PCB Design, Power Protection & Signal Integrity](../../modules/06-carrier-pcb-power-and-signal-integrity/lesson.md)  
> **Requirements:** Python 3.10+ standard library only (zero external packages)  
> **Time:** ~30–40 minutes

---

## Goal

Implement the core safety and reliability helpers behind the **ESP32-S3 Super Mini Carrier v2.1** firmware — all runnable on your laptop in pure Python:

1. `vtgt_from_adc_mv()` & `classify_rail()` — convert the `10 kΩ / 10 kΩ` ADC voltage divider reading into `OFF / 1.8V / 3.3V / FAULT`.
2. `vbat_percent()` — piecewise-linear `1S` LiPo fuel gauge (`<= 3300 mV → 0%`, `3700 mV → 50%`, `>= 4180 mV → 100%`).
3. `check_dropout_margin()` — compute `V_SYS - V_LDO_DROP` through a Schottky diode (`B5819W`) and warn when a `1S` LiPo cannot hold regulation.
4. `power_cycle_step()` — fail-closed target power cycle that **disables `V_TGT`** and emits `"FAULT - PWR OFF"` if the rail comes back faulted or off.
5. `OledDisplay` — fail-fast `SSD1306`-style display wrapper that clears `present = False` on the first NACK instead of hanging on repeated timeouts.
6. `uart_bridge_tick()` — bounded target RX pump (`max_target_burst=64`) that guarantees `Ctrl+]` (`0x1D`) exits promptly even under a `10,000`-byte flood from the target.

---

## Steps & Checkpoints

1. Enter `starter/` and confirm the baseline runs cleanly and fails with `NotImplementedError`:
   ```bash
   cd starter
   python3 test_lab.py
   ```
2. Complete every `TODO` in `starter/carrier_lab.py`.
3. Re-run `python3 test_lab.py` — **Checkpoint:** all 7 unit tests pass (`OK`).

---

## Break It on Purpose Drill

1. Remove the `max_target_burst` cap in `uart_bridge_tick()` so it drains all of `target_rx` before checking `host_rx`. Observe how `test_uart_bridge_escape_not_starved` fails because the `10,000`-byte flood delays `Ctrl+]`.
2. Remove the `power_on = False` safety shutoff in `power_cycle_step()`. Observe how `test_power_cycle_fails_closed_on_fault` catches the unsafe energized fault state!
3. Change `OledDisplay` to ignore `write_fn(...)` returning `False` and watch `test_oled_ok_and_fail_fast_on_disconnect` fail with wasted I2C transactions.

---

## Tinker & Explore

- Compare `check_dropout_margin()` for a Schottky diode (`400 mV`) vs. an ideal-diode P-FET (`20 mV`) across `VBAT = 4200, 3800, 3600, 3400 mV`. How much extra usable battery life do you gain for `3.3 V` targets?
- What happens to the RC discharge time if you replace the `10 kΩ / 10 kΩ` divider with `100 kΩ / 100 kΩ`? How long must `off_ms` become for `3.4 × τ`?
- > **[Hardware / Hobbyist Track]** In the real firmware, these exact functions live in `src/hat_ctrl.cpp`, `src/hat_ctrl_esp.cpp`, and `src/hat_oled.cpp` (tested natively via `pio test -e native`).

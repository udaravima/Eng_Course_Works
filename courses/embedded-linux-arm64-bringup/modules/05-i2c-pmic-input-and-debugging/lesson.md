# Module 05: I2C Buses, PMIC/Touch Drivers & Real Kernel Bug Hunting

> **Prerequisites:** [Module 04: Display Pipelines & DRM](../04-display-and-gpu/lesson.md)
> **Estimated Reading Time:** 55–60 minutes
> **Paired Lab:** [Lab 03: Simulated I2C Fuel Gauge, Touchscreen & Suspend Bug Hunt](../../labs/lab-03-i2c-and-driver-bug-hunt/README.md)
> **Reference Blueprint:** [Hardware Blueprint (Sections 2–3)](../../reference/hardware-blueprint.md) · [Hardware API Cookbook](../../reference/hardware-api-cookbook.md)

---

## 1. The Problem & Stakes (Why This Exists)

Once the display works, a smartphone still has a dozen tiny chips waiting to come alive: touchscreen, capacitive buttons, battery fuel gauge, charger/PMIC, USB cable detector, accelerometer, proximity/light sensor, vibration motor, and flash LEDs.

Almost all of them talk over a two-wire bus called **I2C (Inter-Integrated Circuit)**. In theory, I2C is simple. In practice, this is where engineers encounter the sharpest real-world systems bugs:
- A battery driver that treats a **normal discharging current (`-441 mA`) as a Linux I/O error**.
- A touchscreen that fires tap interrupts, yet **never moves the cursor off `(33, 264)`** because of one missing bit in a 32-bit register address.
- A capacitive button chip that reads firmware version `0x00` because of how `STOP` conditions are framed on the wire.
- A phone that **panics and freezes hard on sleep (`s2idle`)** because an upstream Linux driver forgot one line in `probe()`.

---

## 2. Core Mental Model & Causal Chain

### Hardware I2C vs. Bit-Banged `i2c-gpio`

An I2C bus uses just two open-drain wires shared by multiple chips:
- **`SDA` (Serial Data):** Carries address bits and data bytes.
- **`SCL` (Serial Clock):** Synchronizes each bit.

Every chip on a bus has a unique **7-bit address** (for example, `0x50` for the touchscreen, `0x71` for the fuel gauge).

```mermaid
flowchart LR
    SOC["SoC (ARM64 Linux)"]
    SOC -->|"Hardware QUP I2C (400 kHz)"| BUS_HW["Hardware Buses (i2c-4, i2c-5)<br/>Touchscreen 0x50 · Accel 0x1D · Prox 0x48"]
    SOC -->|"Bit-banged i2c-gpio (software)"| BUS_SW["Software Buses (i2c-0 .. i2c-3)<br/>MUIC 0x25 · PMIC 0x49 · Fuel Gauge 0x71 · Touchkeys 0x20"]
```

**Why bit-bang 4 buses in software (`i2c-gpio`)?**
SoCs have a limited number of hardware serial engines (BLSP/QUP blocks), and several are reserved for UART, SPI, or secure functions. For low-bandwidth chips like a battery fuel gauge or touchkey controller, toggling two ordinary GPIO pins in software (`i2c-gpio`) is fast enough and frees hardware engines for high-rate sensors.

### Always Reuse Upstream Drivers Before Writing New C Code

Before writing a custom kernel driver, check what mainline Linux already supports:
- USB cable detector (`sm5703-muic` → existing `extcon-sm5502`)
- Touchscreen (`imagis,ist3038h` → existing `imagis.c`)
- Accelerometer (`st,lis2hh12` → existing `st_accel_i2c.c` + Device Tree `mount-matrix` for orientation!)
- Proximity/light sensor (`sensortek,stk3013` → existing `stk3310.c`)
- Vibration motor (`regulator-haptic` powered by a 3.3 V LDO)

**Safety rule for live USB migration:** When testing a real USB MUIC driver for the first time, keep `extcon-usb-dummy` attached to `&usb` while probing `&muic` separately. Only switch `&usb` over to `&muic` *after* `/sys/class/extcon/extcon0/state` confirms `USB=1`, so you never lose your USB rescue shell!

### One PMIC Chip, Multiple Linux Subsystems (Shared State Machine)

An auxiliary PMIC like the **SM5703** (`0x49`) often shares **one internal boost/buck power circuit** across three mutually interacting roles, controlled by bits `[2:0]` of a single control register (`0x0c`):
- `0x04` (`CHARGING_OFF`): USB powers the system rail (`VSYS`), while battery charging is paused (used for 80% battery health limits!).
- `0x05` (`CHARGING_ON`): Normal battery charging from USB/wall adapter.
- `0x06` (`FLASH_BOOST`, 4.5 V): Boosts battery voltage to drive the rear flashlight LED when unplugged.
- `0x07` (`USB_OTG`, 5.0 V / 0.9 A): Boosts battery voltage *out* onto USB VBUS to power plugged-in mice, keyboards, or flash drives.

Because all three features share one hardware circuit, a clean driver protects `0x0c` with a mutex lock and computes the exact priority state whenever any consumer (charger, OTG regulator, or torch LED) changes state.

---

## 3. Worked Example

### Decoding Fixed-Point `8.8` and `3.8` Fuel Gauge Registers (No Floating Point in the Kernel!)

The Linux kernel does **not** use floating-point math (`float`/`double`) inside drivers because saving/restoring CPU floating-point registers slows down context switches. Instead, hardware fuel gauges pack fractional numbers into **fixed-point integers** where the low 8 bits represent fractions of $1/256$:

Suppose the **SM5703 Fuel Gauge** (`0x71`) returns these 16-bit register values:
1. **Voltage (`reg 0x07`) = `0x0440`** (3.8 unsigned fixed-point, Volts):
   - Integer part: `(0x0440 & 0x0700) >> 8 = 0x04 = 4 V`
   - Fractional part: `(0x0440 & 0x00FF) = 0x40 = 64` → $\frac{64}{256}\text{ V} = 0.250\text{ V}$
   - Total voltage: $4 \times 1000 + \lfloor\frac{64 \times 1000}{256}\rfloor = \mathbf{4250\text{ mV}}$ (`4,250,000 µV`)
2. **Current (`reg 0x08`) = `0x80B4`** (sign bit 15 + 3.8 fixed-point, Amps):
   - Sign bit: `(0x80B4 & 0x8000) != 0` → **negative (discharging)**
   - Integer part: `(0x80B4 & 0x0700) >> 8 = 0`
   - Fractional part: `(0x80B4 & 0x00FF) = 0xB4 = 180` → $\lfloor\frac{180 \times 1000}{256}\rfloor = 703\text{ mA}$
   - Signed current: **`-703 mA`** (`-703,000 µA`)

---

## 4. Five Real Kernel Bugs (Common Traps & How Telemetry Exposed Them)

Every single bug below was hit on real hardware and is a timeless systems engineering lesson:

| # | Bug Class | Visible Symptom | Telemetry That Exposed It | Root Cause & Principled Fix |
| :--- | :--- | :--- | :--- | :--- |
| **1** | **Signed value vs. `-errno` collision** | `driver failed to report 'current_now': -441000` | Discharging current was `-441,000 µA`; caller checked `if (ret < 0) return ret;` | **Never mix signed physical values with negative `-errno` codes.** Return `0`/`-errno` and write the measurement via an output pointer `int *ua`. |
| **2** | **Missing register burst bit (Upstream Linux bug)** | Lock screen ignores taps; screen looks frozen | `evtest` showed `BTN_TOUCH` firing, while `ABS_MT_POSITION_X/Y` stayed frozen at `(33, 264)` | Seeing `BTN_TOUCH` immediately ruled out power/IRQ faults! Comparing against vendor code showed IST3038H requires **`BIT(27)` (`0x08000000`)** OR'd onto the coordinate register (`0xB00B0108` → `0xB80B0108`) + multi-finger `protocol_b = true`. |
| **3** | **I2C Repeated-START vs. Separate `STOP` framing** | Touchkey MCU reports `fw=0x00` and 0 interrupts | Comparing wire protocol with vendor driver | 8051-based MCU needs **150 ms** boot delay after power-on AND **two separate I2C transfers** (`write reg + STOP`, then `read byte + STOP`), not SMBus combined `REPEATED-START`. |
| **4** | **Missing `i2c_set_clientdata()` (`s2idle` crash)** | Phone freezes hard whenever entering sleep (`rtcwake -m mem -s 5`) | `pstore` `/sys/fs/pstore/console-ramoops-0` captured: `NULL pointer dereference at 0x10` in `imagis_suspend+0x1c` | `imagis_suspend()` called `ts = i2c_get_clientdata(client)` and accessed `ts->input_dev` (offset `0x10`), **but `imagis_probe()` never called `i2c_set_clientdata(i2c, ts)`!** Adding that 1 line fixed suspend (`90 ms` suspend / `185 ms` resume). |
| **5** | **Implicit power rails & inverted sensor axes** | Proximity sensor silent; auto-rotation upside down | Reading `stk3310.c` showed it never calls `regulator_get()` | Mark `regulator-boot-on; regulator-always-on;` for drivers lacking regulator support; fix axis inversion in Device Tree with a 3×3 `mount-matrix` rather than hacking C drivers. |

---

> **[Hardware / Hobbyist Track]**
> For the full 6-bus I2C pinout table (`i2c-0` through `i2c-5` with exact `SDA`/`SCL`/IRQ/power GPIOs), the complete `SM5703` PMIC register bitfields (`0x0C`, `0x1A`–`0x1E`), fuel-gauge register table (`0x00`–`0x09`), and `ABOV A96T316` `0x07` bit-decode map, see **Sections 2 & 3** of [reference/hardware-blueprint.md](../../reference/hardware-blueprint.md).

---

> **[Grad / Honors Extension]**
> **Post-Mortem Crash Capture Without Serial UART (`pstore` / `ramoops`)**
> How do you capture a kernel panic stack trace that happens *after* USB disconnects and the display turns off during `s2idle` sleep? DRAM contents survive a warm reset as long as power is not cut and the bootloader does not zero that address range. By reserving a 1 MiB `ramoops` ring buffer in physical RAM (in Device Tree `reserved-memory`) and enabling `CONFIG_PSTORE_CONSOLE` + `console_suspend=N`, every kernel `printk()`—including the exact faulting instruction pointer (`pc`) and register dump—is continuously written into that physical RAM ring. On the next boot, Linux mounts `/sys/fs/pstore/console-ramoops-0` and hands you the complete crash trace from the previous dead boot.

---

## Next Steps

1. Test your understanding with [check-yourself.md](./check-yourself.md).
2. Complete [Lab 03: Simulated I2C Fuel Gauge, Touchscreen & Suspend Bug Hunt](../../labs/lab-03-i2c-and-driver-bug-hunt/README.md) — you will compile real C code containing Bugs #1, #2, and #4, see them fail, and fix all three!

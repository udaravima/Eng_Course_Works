# Module 04: Display Pipelines, MIPI-DSI & DRM Panel Drivers

> **Prerequisites:** [Module 03: Cross-Compiling Linux & USB Bring-Up](../03-first-kernel-boot/lesson.md)
> **Estimated Reading Time:** 45 minutes
> **Paired Lab:** [Lab 02: Reserved Memory Map & MIPI-DSI Timing Validator](../../labs/lab-02-memory-map-and-dsi-validator/README.md)
> **Reference Blueprint:** [Hardware Blueprint (Section 4)](../../reference/hardware-blueprint.md)

---

## 1. The Problem & Stakes (Why This Exists)

At the end of Module 03, Linux booted to a root shell in 0.4 seconds, yet the smartphone screen turned solid blue/purple. Why? Because the display had no Linux driver holding its clocks, power rails, or pixel stream active.

Unlike a PC monitor plugged into HDMI (which reads standard EDID timing bytes over a cable), a smartphone panel is an unstandardized piece of glass bonded to a tiny controller chip. Unless Linux sends the **exact** power sequence, reset pulse, pixel timings, and vendor initialization commands in the right order, the glass stays black or shows garbled static.

---

## 2. Core Mental Model & Causal Chain

### The Four-Stage Smartphone Display Pipeline

On a Qualcomm ARM64 SoC (`MSM8917`), drawing pixels on the screen requires four hardware blocks working in strict lockstep:

```mermaid
flowchart TD
    APP["Userspace (Wayland Compositor / Terminal)<br/>Draws RGBA frames into RAM (GPU-accelerated)"] --> MDP["1. MDP5 Display Controller<br/>Reads pixels from RAM via IOMMU at 60 FPS"]
    MDP --> DSI["2. MIPI-DSI Host Controller<br/>Packs pixels & DCS commands into DSI packets"]
    DSI --> PHY["3. 28nm DSI PHY & PLL<br/>Generates ~500 MHz serial bit clock<br/>(2 data lanes + 1 clock lane)"]
    PHY --> PANEL["4. Panel Driver IC (e.g., EA8061S AMOLED)<br/>540×960 glass · powered by 3.0 V + 1.8 V · reset via GPIO"]
```

Linux's **DRM/KMS (`drivers/gpu/drm/msm`)** subsystem already knows how to drive blocks 1, 2, and 3 (plus the Adreno 308 GPU for hardware-accelerated graphics). The board-specific piece you must write is block 4: a **DRM Panel Driver**.

### Power Sequencing & LP11 State

Display driver ICs are sensitive to the exact order in which power, serial lines, and reset signals turn on:
1. Enable power rails: `vddio` (`1.8 V` logic rail) and `vdd3` (`3.0 V` panel supply via a GPIO-controlled fixed regulator).
2. Put the DSI physical lanes into **LP11** (Low-Power stop/idle electrical state) *before* releasing reset (`panel.prepare_prev_first = true` in Linux DRM).
3. Pulse the hardware **Reset GPIO** (active-low): High 20 ms → Low (reset asserted) 20 ms → High (released) 150 ms.
4. Send the panel's **DCS (Display Command Set)** initialization packets: unlock manufacturer registers, load gamma curves, set brightness mode, send **`0x11` (Exit Sleep)**, wait 120 ms, and send **`0x29` (Set Display On)**.

### How AMOLED Dimming Differs from LCD Dimming

- **LCD screens** shine a white LED backlight behind liquid crystals. Dimming is done by flickering that backlight rapidly (**PWM — Pulse Width Modulation**).
- **AMOLED screens** have no backlight; each pixel emits its own light. Many AMOLED panels dim using **AID (AMOLED Impulse Driving)**: shortening how long each pixel row stays lit during a `16.67 ms` (`60 Hz`) frame, combined with adjusting the gamma curve and cathode voltage (**ELVSS**). Linux exposes this through the standard `/sys/class/backlight/` interface so desktop sliders work automatically.

---

## 3. Worked Example

### Verifying Display Porch & Bit-Clock Math by Hand

A video-mode MIPI-DSI display behaves like a tiny monitor with invisible blanking borders called **porches** around the visible pixels (front porch, sync pulse width, back porch):

| Parameter | Value | Meaning |
| :--- | :--- | :--- |
| Active resolution | `540 × 960` (24 bits/pixel, RGB888) | Visible screen (`62 mm × 110 mm`) |
| Horizontal porches | `hfp = 126`, `hpw = 1`, `hbp = 43` | `htotal = 540 + 126 + 1 + 43 = 710` pixels |
| Vertical porches | `vfp = 4`, `vpw = 1`, `vbp = 11` | `vtotal = 960 + 4 + 1 + 11 = 976` lines |
| Refresh rate | `60 Hz` | 60 full frames per second |

Now calculate the required **pixel clock** and **MIPI-DSI serial bit clock** across **2 data lanes**:

$$\text{Pixel clock} = 710 \times 976 \times 60 = 41{,}577{,}600\text{ Hz} \approx 41.58\text{ MHz}$$

$$\text{Total pixel bandwidth} = 41.5776\text{ MHz} \times 24\text{ bits/pixel} = 997.86\text{ Mbps}$$

$$\text{Per-lane DSI bit clock (2 lanes)} = \frac{997.86\text{ Mbps}}{2} = 498.93\text{ MHz}$$

Compare that with the vendor Device Tree's `panel-clockrate = <500000000>` (`500 MHz`)—matching within `0.2%`! Whenever your hand calculation matches the vendor's clock rate closely, you know your porches, bits-per-pixel, and lane count are consistent.

### Translating Raw Vendor Hex Packets into Linux C Calls

Vendor Device Trees store raw DSI command packets as hex bytes:
```text
39 01 00 00 00 00 03 F0 5A 5A   # 0x39 = DCS Long Write, len=3: cmd 0xF0, args 0x5A 0x5A
05 01 00 00 14 00 02 11 00      # 0x05 = DCS Short Write, delay=0x14 (20 ms): Sleep Out (0x11)
```
In modern mainline Linux DRM drivers, static command sequences translate into clean helper macros:
```c
mipi_dsi_dcs_write_seq_multi(&dsi_ctx, 0xf0, 0x5a, 0x5a); /* Unlock level-1 regs */
mipi_dsi_dcs_exit_sleep_mode_multi(&dsi_ctx);
mipi_dsi_msleep(&dsi_ctx, 120);
mipi_dsi_dcs_set_display_on_multi(&dsi_ctx);              /* 0x29: Display On! */
```

---

## 4. Common Traps & Counterintuitive Behavior

| Trap | What It Looks Like | What Actually Happens | How to Avoid It |
| :--- | :--- | :--- | :--- |
| **Missing `0x29` (Set Display On)** | Panel probes cleanly, `fb0` exists, yet glass stays completely black | Some vendor DTSIs put `0x29` in a separate C driver function instead of the standard `on-command` array | Always verify both `0x11` (Exit Sleep) and `0x29` (Display On) are sent |
| **Passing runtime variables to `mipi_dsi_dcs_write_seq_multi()`** | C compiler error: *initializer element is not constant* | That macro expands into `static const u8 d[] = { ... };`, which forbids runtime expressions like `aid >> 8` | Put dynamic brightness bytes in a local array and call `mipi_dsi_dcs_write_buffer_multi()` |
| **Writing DSI commands while panel is powered off** | Kernel hangs or DSI timeouts when desktop changes brightness during sleep | `bl_update_status()` can be called while the screen is blanked (`prepared == false`) | Guard brightness updates with `if (!ctx->prepared) return 0;` |
| **OEM AMOLED vs. Aftermarket TFT Replacement Screen** | Driver sends valid AID dimming commands, yet screen never dims and black pixels glow faintly | Third-party replacement TFT screens spoof the factory AMOLED ID (`0x400002`) so stock Android accepts them, while ignoring OLED AID commands | Check live panel readback (`0x04`, `0x0A`, MTP calibration `0xC8`) and observe dark-room backlight glow before assuming a driver bug |

---

> **[Hardware / Hobbyist Track]**
> Want the complete 9-step `EA8061S` hex DCS init sequence (`0xF0` unlock, `0xCA` 33-byte gamma, `0xB2` AID duty range `0x03B3..0x000A`, `0xB6` ELVSS, `0x11` Sleep Out, `0x29` Display On), GPIO/rail power pins (`GPIO 64` 3.0 V, `pm8937_l6` 1.8 V, `GPIO 60` reset), and healthy `msm_dpu` boot logs? See **Section 4** of [reference/hardware-blueprint.md](../../reference/hardware-blueprint.md).

---

> **[Grad / Honors Extension]**
> **OF Graph Bindings, Component Master Deferred Binding & Hardware Acceleration**
> In Linux DRM (`drivers/gpu/drm/msm`), the display controller (`MDP5`), MIPI-DSI host (`1a94000.dsi`), DSI PHY, panel, and Adreno GPU (`1c00000.gpu`) are separate platform/MIPI devices that may probe in arbitrary order. Linux stitches them together using **OF Graph** (`port`/`endpoint` phandles in the Device Tree) and the **Component Framework** (`component_master_add_with_match`). The DRM card (`/dev/dri/card0`) does not register until *every* component binds—so a single missing regulator on the DSI PHY or a missing `qcom,dsi-phy-regulator-ldo-mode` property prevents `/dev/dri/card0` from appearing at all. On the GPU side, Adreno 308 requires two signed microcode blobs (`a300_pm4.fw` and `a300_pfp.fw`); without them, DRM falls back to unaccelerated software rendering.

---

## Next Steps

1. Test your understanding with [check-yourself.md](./check-yourself.md).
2. Complete [Lab 02: Reserved Memory Map & MIPI-DSI Timing Validator](../../labs/lab-02-memory-map-and-dsi-validator/README.md) on your laptop.

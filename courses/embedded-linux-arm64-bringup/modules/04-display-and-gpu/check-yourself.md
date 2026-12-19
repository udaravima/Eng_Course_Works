# Check Yourself — Module 04

Answer these questions in your own words **before** opening the reference answers.

---

### Question 1 (Core Intuition)
Why does an AMOLED panel driver check `if (!ctx->prepared) return 0;` at the top of its brightness update function (`bl_update_status`)?

<details>
<summary>Show Reference Answer</summary>

Userspace (or the desktop shell) can write to `/sys/class/backlight/.../brightness` while the screen is turned off or entering sleep. If the driver attempts to send MIPI-DSI packets while the panel's power rails are off or the DSI link is disabled, the DSI transfer will time out or hang the display controller. Checking `ctx->prepared` skips hardware writes when the panel is off (and `enable()` applies the saved brightness once the panel powers back on).

</details>

---

### Question 2 (Boundary / Trap Check)
Why does `mipi_dsi_dcs_write_seq_multi(&dsi_ctx, 0xb2, aid >> 8, aid & 0xff)` fail to compile in C, whereas passing a local `u8 buf[3]` to `mipi_dsi_dcs_write_buffer_multi()` compiles cleanly?

<details>
<summary>Show Reference Answer</summary>

`mipi_dsi_dcs_write_seq_multi()` is a C macro that declares a `static const u8 d[] = { ... };` array so constant command tables live in read-only memory without stack copying. In C, `static` initializers must be compile-time constants, so runtime variables like `aid >> 8` cause a compiler error. `mipi_dsi_dcs_write_buffer_multi()` accepts any runtime buffer pointer (such as a local stack array).

</details>

---

### Question 3 `[Grad / Honors Extension]`
A student writes a DRM panel driver whose 62-step AID dimming works on a classmate's identical phone model, yet on their own secondhand test phone, changing `/sys/class/backlight/.../brightness` has zero visible effect and black pixels glow faintly gray in a dark room. What physical telemetry checks distinguish a software bug from an aftermarket TFT replacement screen?

<details>
<summary>Show Reference Answer</summary>

1. **Physical check:** True AMOLED pixels emit zero light when black; faint white glow behind black pixels proves an LCD backlight is physically present.
2. **MIPI-DSI register readback:** Read panel ID (`0x04`), power mode (`0x0A`), and factory OLED MTP calibration bytes (`0xC8`). Aftermarket TFT bridge chips commonly spoof the OEM panel ID (`0x400002`) so stock Android boots, but return all-zero MTP calibration bytes (`0xC8 = 00 ... 00`) and ignore OLED-specific AID (`0xB2`) dimming commands.

</details>

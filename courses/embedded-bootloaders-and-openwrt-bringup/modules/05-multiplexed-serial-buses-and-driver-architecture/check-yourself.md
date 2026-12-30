# Check Yourself — Module 05: Multiplexed Serial Buses (TDM/CSI) & Driver Architecture

Answer each question in your own words before checking the explanation.

---

### Question 1
What happens if your driver releases the DXS101 SLIC's active-low `RESETQ` pin (`GPIO 2`) *before* starting the EN7528 PCM1 `FSC` (`8 kHz`) and `PCLK` (`2.048 MHz`) clocks? Why?

<details>
<summary>Show answer</summary>

The SLIC trips **Emergency Shutdown (ESD)** and stops responding until a proper clock-first reset is performed. Because the SLIC has no quartz crystal of its own, its internal PLL locks onto `FSC` and `PCLK` to clock both its DSP and its high-voltage DC/DC converter; releasing reset without stable clocks leaves the switching regulator unclocked, so the safety circuit shuts the chip down immediately.

</details>

---

### Question 2
When sending a soft reset to `SYS_CTRL` (`reg = 0x06`) in CSI mode, why must the driver write `0x0084` instead of `0x0080`, AND why are 6 bytes (`[0x7e, 0x06, 0x00, 0x84, 0x00, 0x84]`) sent over the wire instead of 4 bytes?

<details>
<summary>Show answer</summary>

1. **`0x0084` vs. `0x0080`:** Bit 7 (`0x80`) triggers the soft reset, while **Bit 2 (`0x04`) retains CSI mode** across the reset. Writing `0x0080` resets the chip into discrete SPI mode and cuts off communication on the 4-wire CSI bus.
2. **6 wire bytes instead of 4:** In CSI mode, writes to non-FIFO registers (`reg != 0x14`) with fewer than 4 payload bytes require the 16-bit register word to be duplicated into a 4-byte payload (`[0x7e, reg, hi, lo, hi, lo]`).

</details>

---

### Question 3
In `MBX_STAT` (`reg = 0x18`), you read back `0x0206`. How many free **bytes** are available in the command inbox, and how many **bytes** are waiting to be read from the outbox?

<details>
<summary>Show answer</summary>

- Low byte `0x06` = `6` free 16-bit words in the inbox → `6 << 1 = 12` free **bytes**.
- High byte `0x02` = `2` 16-bit words waiting in the outbox → `2 × 2 = 4` **bytes** ready to read from `MBX_FIFO` (`0x14`).

</details>

---

### Question 4
Why can a SLIC driver safely use a `20 ms` software polling timer for hook-switch and DTMF events when the IRQ pin is used by an LED, while PCM voice samples still require hardware DMA?

<details>
<summary>Show answer</summary>

Hook-switch, flash-hook, and DTMF keypad events happen on human timescales (`50–500 ms`), so checking `IRQ_STAT` every `20 ms` introduces negligible delay and tiny CPU overhead. In contrast, voice audio requires continuous `8,000` samples/second (`125 µs` per frame) without dropouts — software polling would jitter and burn CPU, so hardware TDM DMA rings handle audio transfers deterministically.

</details>

---

### Question 5 *(Grad / Honors)*
Why does mainline Linux split a vendor's monolithic voice stack (`pcm1.ko` + `spi.ko` + `drv_dxs.ko`) into a `spi_controller`, an ASoC PCM platform driver, a codec driver, and a Device Tree binding?

<details>
<summary>Show answer</summary>

1. **Hardware/board decoupling:** Board-specific wiring (pinmux groups, reset GPIO number, MMIO base, IRQ) lives in the Device Tree, so the same C drivers work across multiple routers without recompilation.
2. **Subsystem reuse:** Implementing standard Linux SPI and ASoC interfaces lets user-space audio/VoIP tools (`alsa-utils`, Asterisk) work out of the box and avoids duplicating locking, power management, and DMA buffer handling.
3. **Licensing & firmware separation:** Loading binary DSP/BBD blobs via `request_firmware()` keeps the GPLv2 kernel source clean-room and upstreamable.

</details>

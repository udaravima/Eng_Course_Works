# Module 05 — Multiplexed Serial Buses (TDM/CSI) & Embedded Linux Driver Architecture

> **Prerequisites:** [Foundations (Module 00)](../../../../foundations/README.md) and [Module 03](../03-computer-architecture-fifos-caches-and-exceptions/lesson.md).
> **Companion Lab:** [Lab 05 — CSI Bus Framer & Virtual SLIC Bring-Up Simulator](../../labs/lab-05-csi-mailbox-and-tdm-framing-simulator/README.md)
> **Companion Reference:** [Hardware Blueprint §6 — EN7528 PCM1/CSI & DXS101 SLIC](../../reference/hardware-blueprint.md)

---

## 1. Why Should You Care? (The Concrete Stakes)

You finish booting mainline Linux `6.18` on an ISP fiber router: Gigabit Ethernet works, dual-band Wi-Fi works, LEDs and buttons work — and then you look at the **RJ-11 telephone jack** on the back. Inside sits a tiny analog telephone chip called a **SLIC** (*Subscriber Line Interface Circuit*, such as a **MaxLinear DXS101**) that generates 48 V DC battery feed, 70 V AC ringing voltage, and converts analog voice to digital PCM audio.

You look for the usual 4 SPI control wires (`SCLK`, `MOSI`, `MISO`, `CS`) plus 4 PCM audio wires plus 1 interrupt (`IRQ`) wire — **9 pins total**. You check the board and find:
- Only **4 bus wires** (`FSC`, `PCLK`, `TXD`, `RXD`) plus 1 reset wire (`RESETQ`), because the SLIC's `SEL` pin is tied high for **CSI (Combined Serial Interface)** mode — cramming **real-time voice audio AND control-register commands onto the exact same 4 wires**!
- The SoC's dedicated SLIC interrupt pin (`GPIO 1`) is wired to the **front-panel red power LED** instead!
- If your driver releases the `RESETQ` pin *before* turning on the `8 kHz` frame clock (`FSC`) and `2.048 MHz` bit clock (`PCLK`), the SLIC immediately trips **Emergency Shutdown (ESD)** and ignores every command until power-cycled!

Understanding how real hardware multiplexes control and data onto shared wires — and how Linux splits a monolithic vendor `.ko` blob into clean, upstreamable subsystem drivers — is a core Computer Engineering skill that applies to telephony, audio codecs, automotive buses, and IoT sensors alike.

---

## 2. The Intuitive Mental Model: Two Protocols on Four Wires

### 2.1 How TDM Audio and CSI Control Share One Bus

A **PCM / TDM** (*Time-Division Multiplexing*) audio bus repeats a fixed **frame** every `125 µs` (`8,000` frames per second = `8 kHz` telephone voice rate):
- **`FSC` (Frame Sync Clock, `8 kHz`):** A pulse marking the start of every `125 µs` frame.
- **`PCLK` (PCM Bit Clock, e.g., `2.048 MHz` = `256` bits per frame):** Clocks out 1 bit per tick across 32 eight-bit timeslots (`32 × 8 = 256` bits).
- **`TXD` / `RXD`:** Serial data lines from SoC→SLIC and SLIC→SoC.

In **CSI mode**, the SoC's hardware wrapper (`0x1fbd1000` on `EN7528`) steals designated slots inside the TDM stream to ship **SPI-like control bytes** without needing a separate 4-pin SPI controller:

```text
  EN7528 SoC                                     MaxLinear DXS101 (FXS SLIC)
  ┌────────────────────────┐                     ┌──────────────────────────┐
  │ PCM1 Audio DMA Engine  │                     │ Voice Codec (G.711/Linear)│
  │  (0x1fbd0000..0x40)    │──┐  FSC (8 kHz)  ──>│  + Internal PLL          │
  │  36B DMA Desc Rings    │  │  PCLK (2 MHz) ──>│  (LOCKS TO FSC/PCLK!)    │
  ├────────────────────────┤  ├─ TXD (PCM+CSI)──>├──────────────────────────┤
  │ CSI Control Wrapper    │──┘  RXD (PCM+CSI)<──│ Host Regs (0x06..0x24)   │
  │  (0x1fbd1000..0x0c)    │                     │  + 32-bit Mailbox FIFO   │
  │  TX/RX Byte + Status   │     GPIO 2 (RESETQ) │                          │
  └────────────────────────┘ ───────────────────>│ Active-Low Reset (≥20µs) │
                                                 └──────────────────────────┘
  (Note: GPIO 1 is wired to red:power LED -> driver polls IRQ_STAT over CSI!)
```

### 2.2 The Hardware Power-On Invariant (Clocks BEFORE Reset!)

Why does releasing `RESETQ` before starting `FSC` and `PCLK` trigger Emergency Shutdown?
- The SLIC has **no external quartz crystal** of its own. Its internal **PLL** (*Phase-Locked Loop* — a clock multiplier) locks directly onto the SoC's `FSC` (`8 kHz`) and `PCLK` (`2.048 MHz`).
- When `RESETQ` goes high (`0 → 1`), the chip immediately tries to lock its PLL and start its internal 12 V inverting buck-boost DC/DC converter (`IBB12`).
- **Causal chain:** No `FSC`/`PCLK` → PLL cannot lock → DC/DC switching frequency undefined → safety circuit trips **ESD** to protect the high-voltage line stage!

Therefore, every bring-up driver **must** enforce this strict sequence:
1. Start `FSC` (`8 kHz`) and `PCLK` (`2.048 MHz` or `4.096 MHz`) on EN7528 PCM1 (`0x1fbd0000`).
2. Pull `RESETQ` (`GPIO 2`) low for **`≥ 20 µs`** (practically `10 ms`), then release high (`1`).
3. Wait **`≥ 2.0 ms`** for PLL lock before issuing the first CSI transaction.

---

## 3. Concrete Worked Example: CSI Framing & Mailbox Flow Control

Let us trace **two real transactions** on the DXS101 CSI wire protocol (`0x7e` = write command byte, `0xbe` = read command byte; maximum **4 payload bytes** per CSI burst):

### Example A — Writing `SYS_CTRL` (`reg = 0x06`) = `0x0084` (Soft Reset Retaining CSI Mode)
- `0x0084` in big-endian 16-bit wire order is `[0x00, 0x84]` (2 payload bytes).
- **The CSI Single-Word Padding Quirk:** For writes to any **non-FIFO** register (`reg != 0x14`) with payload length `< 4` bytes, the CSI controller expects a full 4-byte payload, so the driver **duplicates** the 16-bit halfword:
  ```text
  Wire bytes sent via CSI_TX_DATA (0x1fbd1004):
    [0x7e, 0x06,  0x00, 0x84,  0x00, 0x84]
     cmd   reg    word0 (BE)   word0 copy (CSI 4-byte padding quirk)
  ```
- Why `0x0084` instead of `0x0080`? Bit 7 (`0x80`) triggers soft reset; **Bit 2 (`0x04`) keeps CSI mode enabled across the reset!** Writing `0x0080` flips the chip back to discrete SPI mode and cuts off your own control link!

### Example B — Reading `BOOT_STAT` (`reg = 0x24`) Until Firmware Boots
1. Driver writes `[0xbe, 0x24]` to `CSI_TX_DATA` (`0x1fbd1004`), polling `CSI_CTRL_STAT` (`0x1fbd1008`) `BIT(1)` (TX done) after each byte.
2. Driver writes `BIT(0)` (`0x1`) to `CSI_CTRL_STAT` twice to clock in 2 bytes from `CSI_RX_DATA` (`0x1fbd100c`), waiting for `BIT(2)` (RX ready) each time.
3. Received bytes `[0x00, 0x14]` (big-endian) decode to `0x0014`. Because `(0x0014 & 0xff) = 0x14 >= 0x10`, the boot-finished check succeeds!

### Example C — Mailbox Flow Control (`MBX_STAT` `0x18` + `MBX_FIFO` `0x14`)
Higher-level commands (read firmware version, download the 498-byte DC/DC `BBD` tuning file, enable PCM timeslots, ring the phone) travel through a **32-bit Mailbox FIFO (`0x14`)**:
- Before writing an `N`-byte mailbox message (`N <= 32`), the driver reads `MBX_STAT` (`0x18`):
  - `free_inbox_bytes = (mbx_stat & 0x00ff) << 1` (low byte counts free **16-bit words**, so multiply by 2!).
  - Wait until `free_inbox_bytes >= N`, then write the message to `0x14` in chunks of at most **4 bytes** (with each 32-bit command word swapping its upper/lower 16-bit halfwords on the wire).
- To read responses, check `outbox_words = (mbx_stat >> 8) & 0xff` and read `outbox_words × 2` bytes from `0x14`.

---

## 4. Clean Mainline Linux Driver Layering (Breaking Up Monolithic Blobs)

Vendor router kernels typically ship telephony as tightly coupled proprietary modules (`pcm1.ko` + `spi.ko` + `drv_dxs.ko`) with hardcoded physical addresses (`0x1fbd0000`) and global function pointers.

Mainline Linux rejects monolithic blobs. Instead, it separates the hardware into **three reusable, Device-Tree-described layers**:

```text
  Device Tree (.dtsi)  ── describes MMIO bases, clocks, pinctrl (pcm1), reset GPIO 2
        │
        ├──> 1. SPI/CSI Bus Controller   (drivers/spi/spi-en7528-csi.c)
        │       Owns 0x1fbd1000..0x1fbd100c; exposes standard `spi_controller`
        │
        ├──> 2. ASoC PCM/TDM Platform    (sound/soc/airoha/en7528-pcm.c)
        │       Owns 0x1fbd0000..0x1fbd0040; manages 8 kHz FSC, PCLK, and 36B DMA rings
        │
        └──> 3. SLIC Codec / FXS Driver  (drivers/telephony/ or sound/soc/codecs/dxs101.c)
                Sits as a child of the CSI SPI controller; loads firmware via
                `request_firmware("dxs101/DXS_FW.bin")`, handles hook/ring & PCM DAI
```

Notice the engineering win: because Layer 1 speaks standard Linux `spi_controller` and Layer 2 speaks standard Linux **ASoC** (*ALSA System-on-Chip*), user-space tools like `aplay`/`arecord` or **Asterisk** can use the phone port without custom kernel ioctls — and changing boards only changes the Device Tree!

---

> **[Hardware / Hobbyist Track]**
> - On the Nokia G-1425G-B (`EN7528` + `DXS101`), `pinctrl-en7528` in mainline Linux `6.18` **already defines** the `"pcm1"` (`GPIO 12–15`, `CHIP_SCU 0x1fa2015c BIT(19)`) and `"pcm_spi_rst"` (`GPIO 2`, `BIT(16)`) pinmux groups, and `clk-en7523` already exports the `25 MHz` `slic` clock!
> - **Safety warning for real SLIC bench testing:** An active FXS phone port generates **~48 V DC on-hook** and **~70–90 Vrms AC ringing voltage** across Tip/Ring. Never touch exposed RJ-11 / SLIC high-voltage traces while ringing is active, and verify the exact `dcdc_type` (`IBB12` for 12 V supply) before enabling line power so you do not overheat the DC/DC stage.
> - Full register maps (`0x1fbd0000..0x1fbd0040`, `0x1fbd1000..0x1fbd100c`, `0x06..0x24`) are preserved in [Hardware Blueprint §6](../../reference/hardware-blueprint.md).

---

> **[Grad / Honors Extension]**
> ### Real-Time Audio DMA & Polling vs. Interrupt Trade-Offs
> 1. **DMA Descriptor Ring Math (`txrxRingSizeAndOff = 0x9f`):**
>    EN7528 PCM1 packs 8 TDM channels into `36-byte` (`9 × u32`) descriptors (`stride = 9`, `ring_size = 15` → `540 bytes` total ring). At `8 kHz` (`125 µs`/sample) with `80-sample` (`10 ms`) buffers per descriptor, a 15-descriptor ring holds `150 ms` of audio headroom — trading latency against jitter tolerance under Linux SMP load. Notice also that the DMA engine uses **29-bit physical addresses** (`< 512 MiB` DMA mask via `dma_set_mask_and_coherent(dev, DMA_BIT_MASK(29))`).
> 2. **Polling vs. Edge/Level IRQ for Telephony Signaling:**
>    Because `GPIO 1` is consumed by the power LED, the DXS101 driver polls `IRQ_STAT` (`0x10`) on a periodic timer (typically `10–20 ms`). Why is `20 ms` polling completely acceptable for hook-switch / DTMF signaling (`OnHookMin`, `FlashHookMin` are `80–300 ms`), whereas polling would fail for raw PCM audio? Because control events occur on human timescales (`~50–500 ms`), while PCM audio requires deterministic `125 µs` sample delivery — which is why audio uses **hardware DMA** while control events can safely use timer polling.
> 3. **Mainline Upstreamability of SLIC Firmware:**
>    Linux mainline drivers never embed proprietary firmware arrays in C files. Instead, they call `request_firmware()` to load `DXS_FW.bin` and `DXS_BBD_IBB12.bin` from `/lib/firmware/` (distributed via `linux-firmware` or user-extracted from stock flash), keeping the GPLv2 kernel driver 100% clean-room and redistributable.

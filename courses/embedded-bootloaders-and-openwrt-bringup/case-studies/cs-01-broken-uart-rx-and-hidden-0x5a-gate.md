# CS-01: Two Silent Gates on One Pin — The Open `1 kΩ` RX Trace and the Hidden `0x5a` (`'Z'`) Bootloader Lock

## 1. Context & Setup

While bringing up mainline OpenWrt on an `EN7528` (`MIPS 1004Kc`) gateway, we needed to catch the bootloader's 1-second serial recovery window (`Press 'x' or 'b' key in 1 secs to enter or skip bootloader upgrade.`) over a 3.3 V `CP2102` USB-to-UART adapter wired to the board's 3-pin header `J431` (`115200 8N1`).

```text
[Host USB-UART 3.3V]                      [Router PCB Header J431]
   RX  <----------------------------------- Pin 1 (TX) ---[1 kΩ]--- SoC UART_TX (worked!)
   TX  -----------------------------------> Pin 2 (RX) -X-[1 kΩ]--- SoC UART_RX -> serial_tstc() (== 0x5a?)
   GND ------------------------------------ Pin 3 (GND)
```

## 2. The Symptom

Boot logs streamed to the laptop terminal with zero garbled characters at `115200 8N1`. Yet pressing `x` repeatedly — both manually in a terminal emulator and at 200 Hz from a Python script (`s.write(b"x")`) — had **zero effect**. Every boot marched straight past the 1-second prompt and printed:

```text
Press any key in 3 secs to enter boot command mode.
disable serial by default
```

## 3. The Misleading Clues

Two tempting (and completely wrong) hypotheses jumped out immediately:
1. *"Look at the line `disable serial by default` — the vendor compiled out UART receive in the bootloader!"*
   - **Why it seemed plausible:** Many consumer routers disable UART RX in production builds.
   - **Why it was wrong:** `disable serial by default` printed *after* `bootram.img` loaded — *three seconds later* than Block B's `'x'` prompt!
2. *"Maybe the board uses 1.8 V or 5 V logic instead of 3.3 V, so our `CP2102` voltage isn't registering."*
   - **Why it was dangerous:** Driving 5 V into a 3.3 V SoC pin can destroy the UART pad permanently.

## 4. Telemetry & Ground Truth

Instead of guessing voltages, we checked **both** software truth (disassembling `mtd0` Block B at `0x80000000`) and physical truth (microscope + multimeter on `J431`):

1. **Software Ground Truth (`0x80001e30`, MIPS16e):**
   Disassembling `serial_tstc()` (`0x80001e30`, called by `uart_getc_timeout` at `0x80005cbc`) revealed:
   ```text
   0x80001e30: lw    v0, [0xbfbf0014]   ; read UART_LSR (discarded!)
   0x80001e34: lw    v0, [0xbfbf0000]   ; read UART_RBR
   0x80001e38: zeb   v0                 ; v0 &= 0xff
   0x80001e3a: li    v1, 0x5a           ; 'Z'
   0x80001e3c: xor   v0, v1
   0x80001e3e: sltiu v0, 1              ; return (RBR == 0x5a) ? 1 : 0
   ```
   Block B **never returns `1` unless it first sees `0x5a` (`'Z'`)**, and only *then* calls `serial_getc()` (`0x80001c44`) to read `'x'` (`0x78`)!
2. **Physical Ground Truth (`J431` Microscope + Multimeter):**
   Even `s.write(b"Zx")` initially failed! Inspecting `J431` under a microscope and probing continuity with a multimeter revealed that `J431` routes `TX` and `RX` through two tiny **`1 kΩ` SMD series resistors** right beside the pads — and the **middle pin (`RX`) had an open connection to its `1 kΩ` resistor**!
3. **Dual Confirmation:** The moment the `RX` connection to the `1 kΩ` resistor was restored:
   - Sending `b"x"` *still* booted straight past the prompt (confirming the software `0x5a` gate!).
   - Sending **`b"Zx"`** immediately halted normal boot and printed **`C`** (XMODEM-CRC ready)!

## 5. Root Cause & Fix

**Two independent gates** sat in series on the exact same path: a physical open connection ahead of the `1 kΩ` `RX` resistor **and** a vendor-patched `0x5a` (`'Z'`) software lock inside `serial_tstc()`. Fixing only one of the two produced the exact same visible symptom ("keypress ignored")!

**Principled Engineering Rule:** Whenever an interface fails silently, verify physical continuity end-to-end with power off *and* read the actual receiver state machine in the binary before concluding a feature is disabled.

## 6. Try It Yourself

In [Lab 02](../labs/lab-02-gated-xmodem-and-bootloader-sim/README.md), run the simulator with `--no-prefix` (sending bare `'x'` without `0x5a`) and watch `serial_tstc()` reject every byte until timeout — then enable `(0x5a, b)` framing to unlock `'C'`.

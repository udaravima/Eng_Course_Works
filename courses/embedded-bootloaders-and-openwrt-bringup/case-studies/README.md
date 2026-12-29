# Real-World Case Studies ("Break & Fix")

Each case study in this folder is distilled from real embedded router reverse-engineering and board bring-up sessions (strictly sanitized for open educational use). Studying how hardware faults, binary format quirks, and bare-metal firmware assumptions masquerade as one another builds debugging instincts that pure theory never teaches.

## Case Study Index

| # | Case Study | Core Lesson |
| :-: | :--- | :--- |
| **CS-01** | [Two Silent Gates on One Pin: The Open `1 kΩ` RX Trace and the Hidden `0x5a` (`'Z'`) Bootloader Lock](./cs-01-broken-uart-rx-and-hidden-0x5a-gate.md) | Why clean UART `TX` output never proves `RX` continuity, and why you must disassemble `serial_tstc()` before assuming a serial console is disabled. |
| **CS-02** | [Why Every Packet Hung in Silence: Pre-Prompt FIFO Flooding, Missing Header Rejection & `20 ms` Pair Pacing](./cs-02-xmodem-fifo-flooding-and-usb-coalescing.md) | How spamming boot keys poisons a 16-byte UART FIFO, and how a 4-step `idle → EOT → 1B → 2B` bisection solved a 75-second silent deadlock in 4 seconds. |
| **CS-03** | [The All-`0xFF` Calibration Trap and the Off-By-Two `KV` Parser Leak](./cs-03-erased-wifi-cal-and-kv-parser-leak.md) | Why non-zero file size does not mean calibration exists on flash, and how misreading a 2-digit vs. 4-digit length header leaked secret values into a key-only manifest. |
| **CS-04** | [The False RC-Filter Hypothesis, the 8-Byte FIFO Wrap, and the Write-Back L1 Cache Exception](./cs-04-fifo-wrap-false-rc-hypothesis-and-l1-cache-incoherency.md) | How a single order-swap A/B control test disproved an electrical RC theory, exposed an 8-byte circular UART RX FIFO wrap, and how `64 KiB` cache eviction fixed a MIPS `0x80000180` exception sled to achieve unsigned RAM execution. |
| **CS-05** | [The First-Interrupt Crash — GIC EIC Mode, Dirty Shadow Register Sets & the `%hi()` Trap](./cs-05-gic-eic-shadow-register-set-first-irq-crash.md) | Why clearing `CP0.SRSMap` fails when a boot ROM leaves MIPS GIC EIC mode enabled with a dirty `EIC_SHADOW_SET`, how an upstream Linux `irq-mips-gic.c` ordering quirk triggered a `0.016 s` crash, and why `%hi()` + `ori` silently breaks in MIPS assembly. |

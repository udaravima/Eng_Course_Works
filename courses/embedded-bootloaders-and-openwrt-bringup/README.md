# Embedded Bootloaders, Firmware Reverse Engineering & OpenWrt Bring-Up

> **Track:** Track A — Systems, OS & Embedded Engineering
> **Level:** Undergraduate Core (Zero Prior Domain Knowledge) + Hardware / Hobbyist Reproduction Track + Graduate / Honors Extensions
> **Prerequisites:** [Foundations (Module 00)](../../foundations/README.md), basic Python 3, and basic binary/hexadecimal numbers
> **Status:** Active

---

## Course Overview

Millions of ISP fiber gateways and home routers get thrown away when an internet provider stops updating them — even though inside sit fast multi-core processors, 512 MB of RAM, Gigabit switches, and dual-band Wi-Fi radios capable of running modern, open-source **OpenWrt Linux**. Turning a locked vendor appliance into an open router without turning it into a paperweight requires crossing three real-world engineering hurdles:

- **Silent calibration loss:** Overwrite or miss a tiny 64 KB radio or optical calibration region (or trust a backup slot that turns out to be all `0xFF` erased bytes), and the new OS boots with deaf Wi-Fi or illegal transmit power.
- **Hidden hardware and software gates on UART:** You solder three wires to a serial port (`TX`, `RX`, `GND`), watch boot text scroll cleanly on your screen, press `'x'` at `"Press 'x' in 1 secs to enter bootloader upgrade"`, and nothing happens — first because a tiny `1 kΩ` series resistor trace on `RX` is open, and second because the bootloader secretly drops every byte unless it is preceded by `0x5a` (`'Z'`).
- **State-machine, hardware FIFO & CPU cache traps in bare-metal loaders:** Even after the bootloader prints `'C'` to start an XMODEM download into RAM, spamming trigger keys too early poisons the UART FIFO, hitting **wire byte 8** wraps an 8-byte circular hardware RX FIFO back onto a stale `0x5a` byte, and even after all 128 bytes land cleanly in RAM, a **write-back L1 Data Cache** hides your new code from the **L1 Instruction Cache** and bounces `jalr 0x80080000` into a MIPS `0x80000180` exception sled!

```text
+------------------+   Read-Only Carve   +-----------------------+   Disassemble    +------------------------+
|  256 MiB NAND    | ------------------> | Identity & Cal Vault  | -------------->  | Bootloader Block B     |
|  13 Partitions   |   CRC32 + Mirrors   | mtd0, extfs, bosa, ri |  MIPS32/MIPS16e  | 0x5a Gate + XMODEM-CRC |
+------------------+                     +-----------------------+                  +-----------+------------+
                                                                                                |
                                                                      Zero-Flash-Write RAM Boot | jalr 0x80080000
                                                                                                v
+------------------+   SSH + kexec -e    +-----------------------+   2.7s Stage-1   +------------------------+
| Mainline OpenWrt | <------------------ | Stage-2 Recovery Bank | <--------------  | 128B Raw-UART Loader   |
| DTS + Drivers    |   Remote RAM Test   | Dropbear + kexec      |  Full UART/TFTP  | Escapes 20ms 0x5a Gate |
+------------------+                     +-----------------------+                  +------------------------+
```

Every hands-on lab in this course runs **100% on a standard laptop using only the Python 3 standard library** against realistic flash images and a behavioral UART + XMODEM bootloader simulator. Optional `[Hardware / Hobbyist Track]` callouts and full `reference/` blueprints preserve every real register offset, pinout rule, timing equation, and bench command for makers working on real EcoNet/Airoha `EN7528` (MIPS `1004Kc`) and MediaTek boards.

---

## Learning Outcomes

### Undergraduate Core Track
By the end of this course, you will be able to:
1. Explain how an embedded router boots stage by stage (`ROM → DDR init → bootloader → A/B OS banks → Linux`), why dual A/B firmware banks survive power failures, and which flash partitions hold irreplaceable per-device data.
2. Build a read-only partition carver and calibration auditor that checks primary-vs-backup mirrors, verifies inverted IEEE CRC32 checksums, detects blank (`0xFF`) calibration slots, and exports redacted SHA-256 manifests without leaking secrets.
3. Read mixed-ISA bootloader control flow at a conceptual and instruction level — distinguishing flash secure-boot verification (eFUSE/RSA/AES/HMAC) from unsigned UART-to-RAM recovery paths.
4. Trace bare-metal UART polling (`LSR` vs. `RBR`), hardware down-counter timeouts, and XMODEM-CRC (`0x1021`) packet handshakes, and use progressive 1-byte bisection (`idle → EOT → 1B → 2B → full packet`) to isolate silent protocol hangs.
5. Explain **computer architecture in action**: circular hardware UART FIFOs (`D = 8` stale-slot aliasing), Harvard split L1 Instruction vs. write-back Data Caches (`32 KiB` 4-way, `32 B` lines) backed by unified L2 (`256 KiB`), MIPS `BEV=0` exception vectors (`0x80000180`), and order-swap A/B control experiments.
6. Design a safe, zero-flash-write **two-stage RAM-boot workflow** (a tiny Stage-1 RAM bootstrapper plus a Stage-2 Linux `initramfs` with SSH and `kexec`) so new kernels can be tested remotely from RAM without risking the bootloader.
7. Analyze and build **multi-layer embedded configuration vaults** — separating per-device PBKDF2 key hierarchies (`key10` outer CBC vs. `key11` inner fields) from authenticated **AES-256-GCM + AAD** exports, and proving experimentally why unkeyed `CRC32` is not cryptographic authentication.
8. Drive a **4-wire multiplexed TDM/CSI bus** (`FSC`, `PCLK`, `TXD`, `RXD`) connected to an FXS SLIC codec, enforcing clock-before-reset PLL invariants, CSI framing quirks, mailbox flow control, and clean mainline Linux subsystem layering.

### Hardware / Hobbyist & Reproduction Track
Builders following the `[Hardware / Hobbyist Track]` sections and `reference/` blueprints will also be able to:
1. Probe 3.3 V UART headers safely with a multimeter, diagnose open series-resistor RX paths, and map an unknown board's subsystems (`EN7528`, `MT29F2G01` SPI-NAND, `MT7530` DSA switch, `MT7603E`/`MT7663` PCIe Wi-Fi, `DXS101` FXS SLIC) to mainline OpenWrt drivers.
2. Reproduce the exact passive-trigger, `FifoShadowEncoder` (`depth=8`), `64 KiB` cache-evicting XMODEM-1K upload at full `115200` baud (`0.00 ms` delay) to execute unsigned MIPS32 code at `0x80080000`, unlock Gigabit Ethernet (`SCU_958` bit 0), pull all 13/13 SPI-NAND partitions cleanly (avoiding 2-plane off-chip aliasing), and preserve calibrated Wi-Fi + decoded router configs privately.

### Graduate / Honors Track
In addition to the core outcomes, graduate/honors students will be able to:
1. Decode mixed **MIPS32r2 + MIPS16e** little-endian object code (`jalx` mode transitions, PC-relative literal pools, extended `SAVE`/`RESTORE` stack frames) directly from raw flash binaries without symbol tables.
2. Analyze **MIPS 1004Kc** split Harvard cache coherency (`KSEG0` cached `0x80080000` vs. `KSEG1` uncached `0xa0080000`, CP0 `Config.K0` modes, dirty D-cache lines vs. stale I-cache fetches when a bootloader jumps via `jalr` without `CACHE`/`SYNCI` barriers).
3. Model UART FIFO overrun and register-latching hazards when a non-standard `serial_tstc()` reads `RBR` without gating on `LSR.DR`.
4. Evaluate embedded crypto threat models (PBKDF2 iteration vs. HKDF, 32-bit salt birthday bounds in AES-GCM, white-box vs. hardware TEE key ladders) and real-time DMA ring sizing vs. timer-polled control planes in mainline Linux drivers.

---

## Follow a router through a restart

Start with [setup](setup/README.md). For a plain English introduction, read these five short lessons in order. Each lab uses only made-up data. Run the commands in its own guide. Finish with the [restart report](capstone/README.md#restart-report).

| Step | Lesson | Laptop lab |
|---|---|---|
| 06 | [How Linux finds a chip](modules/06-device-tree/lesson.md) | [Try it](labs/lab-06-device-tree/README.md) |
| 07 | [Why a wired port can light up and still pass no data](modules/07-switch/lesson.md) | [Try it](labs/lab-07-switch/README.md) |
| 08 | [Why a Wi-Fi driver needs factory measurements](modules/08-calibration/lesson.md) | [Try it](labs/lab-08-calibration/README.md) |
| 09 | [Will the software survive a restart?](modules/09-restart/lesson.md) | [Try it](labs/lab-09-restart/README.md) |
| 10 | [Final project — prove which system works](modules/10-final-check/lesson.md) | [Try it](labs/lab-10-final-check/README.md) |

## Course Roadmap

| # | Module / Lab / Reference | Type | Key Concepts | Estimated Time |
| :--- | :--- | :--- | :--- | :--- |
| 00 | [Environment Setup](./setup/README.md) | Setup | Python 3.10+ zero-dependency setup, optional RE tools, 3.3 V UART bench safety | 15–20 min |
| 01 | [Module 01: Boot Chains, A/B Flash Layouts & Factory Calibration Preservation](./modules/01-flash-partitions-and-identity-preservation/lesson.md) | Lesson | Multi-stage boot, 13-partition NAND layout, A/B banks, `extfs` mirrors, CRC32, `0xFF` cal trap, OpenWrt driver matrix | 50 min |
| L1 | [Lab 01: Flash Partition Carver & Calibration Vault Auditor](./labs/lab-01-partition-carver-and-cal-auditor/README.md) | Hands-On Lab | Carve MTD partitions, audit primary/backup mirrors & `0xFF` Wi-Fi slots, parse `KV` keys without leaking secrets | 60–75 min |
| 02 | [Module 02: Mixed-ISA Bootloader Disassembly, Gated UART Protocols & Safe RAM-Boot](./modules/02-bootloader-disassembly-and-uart-ram-boot/lesson.md) | Lesson | MIPS32/MIPS16e `jalx`, unsigned `'x'` path vs. eFUSE crypto, `0x5a` `RBR` gate, timer math, XMODEM traps, `kexec` RAM-boot | 60 min |
| L2 | [Lab 02: Gated UART + XMODEM-CRC Bootloader Simulator & RAM Uploader](./labs/lab-02-gated-xmodem-and-bootloader-sim/README.md) | Hands-On Lab | Fix FIFO flooding & framing deadlocks, bisect a simulated `0x5a`-gated bootloader, and execute a RAM stub | 75–90 min |
| 03 | [Module 03: Computer Architecture in Action — Hardware FIFOs, Harvard Split Caches & Exception Vectors](./modules/03-computer-architecture-fifos-caches-and-exceptions/lesson.md) | Lesson | Circular 8B RX FIFO wrap, order-swap A/B debugging, 32 KiB 4-way write-back L1 D/I-cache math, unified L2 eviction, `0x80000180` exception sled | 60–75 min |
| L3 | [Lab 03: Circular RX FIFO Shadow Tracker & Harvard L1/L2 Cache Coherency Simulator](./labs/lab-03-fifo-shadow-and-cache-coherency/README.md) | Hands-On Lab | Build `FifoShadowEncoder` (64 XMODEM-1K pkts @ 0ms), slice cache tag/index/offset, fix L1 incoherency via 64 KiB eviction & `CACHE`/`SYNCI` | 60–75 min |
| 04 | [Module 04: Embedded Configuration Cryptography & Multi-Layer Key Hierarchies](./modules/04-embedded-config-cryptography-and-key-hierarchies/lesson.md) | Lesson | Per-device PBKDF2 key hierarchies (`key10`/`key11`), CBC+CRC32 vs. AES-256-GCM+AAD, legacy `ckn` label drift, A/B bank crypto migration | 55 min |
| L4 | [Lab 04: Layered Config Vault & AEAD Migration](./labs/lab-04-layered-config-vault-and-aead-migration/README.md) | Hands-On Lab | Pure-stdlib AES-256-CBC & AES-256-GCM vault: derive device keys, encrypt inner fields + outer DB, export AEAD, and prove 1-bit tamper detection | 45–60 min |
| 05 | [Module 05: Multiplexed Serial Buses (TDM/CSI) & Embedded Linux Driver Architecture](./modules/05-multiplexed-serial-buses-and-driver-architecture/lesson.md) | Lesson | 4-wire TDM+CSI multiplexing (`FSC`/`PCLK`/`TXD`/`RXD`), clocks-before-reset PLL invariants, mailbox FIFO flow control, Linux SPI/ASoC layering | 55 min |
| L5 | [Lab 05: CSI Bus Framer & Virtual SLIC Bring-Up Simulator](./labs/lab-05-csi-mailbox-and-tdm-framing-simulator/README.md) | Hands-On Lab | Implement `0x7e`/`0xbe` CSI framing (4B padding quirk), clock-first DXS101 bring-up, halfword-swapped 32-bit mailbox RPCs & ESD fault drills | 45–60 min |
| REF | [Hardware & Register Blueprint](./reference/hardware-blueprint.md) & [Reproduction Cookbook](./reference/reproduction-cookbook.md) | Reference | Full `EN7528`/`TC3162` register map (`UART`, `GIC`, `SCU_958`, `PCM1`/`CSI`), `DXS101` protocol, 2024 config headers, 13-partition table & bench commands | As needed |
| CS | [Real-World Case Studies ("Break & Fix")](./case-studies/README.md) | Break & Fix | 8 sanitized postmortems: UART RX/`0x5a` gate, FIFO flooding, `0xFF` cal + `KV` leak, 8B wrap + L1 cache, GIC EIC first-IRQ crash, `SCU_958` + 2-plane NAND aliasing, 2-bank drift + 3-layer config crypto, and 3-stage `bootram` TRX + `.MIPS.abiflags` trap | 125 min |
| CP | [Capstone Project](./capstone/README.md) | Mini-Project | Build a Two-Stage Bootstrapping & Board-Port Verification Suite (Stage-1 -> Fast Loader -> Manifest Gate) | 3–5 hrs |

---

## Plain-English Glossary

- **Bootloader:** The tiny first program stored at the start of flash memory (`mtd0`) that wakes up RAM and loads the main operating system.
- **UART (Universal Asynchronous Receiver/Transmitter):** A simple 3-wire serial port (`TX` transmit, `RX` receive, `GND` ground) that prints early boot text one byte at a time (commonly at `115,200` bits per second, or `115200 8N1`).
- **MMIO (Memory-Mapped I/O):** Special memory addresses (such as `0xbfbf0000`) wired directly to hardware registers rather than RAM, so reading or writing an address talks straight to a chip peripheral.
- **RBR / THR / LSR:** Standard UART hardware registers. **RBR** (Receive Buffer Register) holds incoming bytes; **THR** (Transmit Holding Register) sends outgoing bytes; **LSR** (Line Status Register) has bit flags saying whether an incoming byte is actually ready (`DR`, bit 0) or the transmitter has space (`THRE`, bit 5).
- **XMODEM-CRC:** A classic serial file-transfer protocol where the receiver sends `'C'` (`0x43`) to ask for 128-byte (`SOH`) or 1024-byte (`STX`) numbered packets protected by a 16-bit CRC checksum (`0x1021`), replying `ACK` (`0x06`) or `NAK` (`0x15`) after each packet.
- **RAM-Boot:** Downloading a test bootloader or Linux kernel straight into volatile RAM (for example at `0x80080000`) and jumping to it without writing anything to flash — if it crashes, a simple power cycle restores normal boot.
- **MIPS32 / MIPS16e:** A 32-bit RISC processor instruction set (`MIPS32`) and its space-saving 16-bit compressed mode (`MIPS16e`); the `jalx` instruction switches between the two modes on function calls.
- **eFUSE:** Microscopic one-time-programmable fuses inside a processor chip used to burn permanent cryptographic keys or secure-boot flags at the factory.
- **Device Tree (DTS / DTB):** A plain-text hardware description file (`.dts`, compiled to `.dtb`) that tells a mainline Linux kernel which chips, memory addresses, interrupts, and GPIO pins exist on a specific circuit board.
- **`kexec`:** A Linux mechanism that lets a running Linux system load a brand-new kernel into RAM and reboot directly into it, skipping flash writes completely.
- **AEAD (Authenticated Encryption with Associated Data):** A modern cipher mode (such as **AES-256-GCM**) that encrypts data *and* attaches a cryptographic authentication tag over the ciphertext and unencrypted metadata (`AAD`), rejecting any single-bit tamper before decryption is trusted.
- **SLIC (Subscriber Line Interface Circuit):** An analog telephone interface chip (such as the MaxLinear `DXS101`) that supplies 48 V DC battery feed, AC ringing voltage, and analog-to-digital voice conversion for an RJ-11 phone port.
- **CSI / TDM (Combined Serial Interface / Time-Division Multiplexing):** Multiplexing real-time `8 kHz` PCM voice audio timeslots and half-duplex SPI-style control-register bursts onto the same 4 physical wires (`FSC`, `PCLK`, `TXD`, `RXD`).

---

## How to Work Through This Course

1. Complete [setup/README.md](./setup/README.md) and run the one-line verification check.
2. Read each module's `lesson.md` and answer `check-yourself.md` before expanding the solutions.
3. For labs 1 to 5, work through each lab inside `labs/<lab-name>/starter/`, verify every checkpoint with `python3 test_lab.py`, and explore the **Tinker & Explore** prompts before comparing against `solution/`.
4. Keep [reference/hardware-blueprint.md](./reference/hardware-blueprint.md) and [reference/reproduction-cookbook.md](./reference/reproduction-cookbook.md) open whenever you want exact register bitfields, disassembly addresses, or real-bench steps.
5. Study the eight postmortems in [case-studies/README.md](./case-studies/README.md) and tackle [capstone/README.md](./capstone/README.md).

See [COURSE_LOG.md](./COURSE_LOG.md) for how this course grew out of real hardware bring-up and reverse-engineering sessions.

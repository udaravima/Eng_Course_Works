# SPI Flash Memory, Non-Volatile Storage & Embedded Firmware Extraction

> **Track:** Track D — Hardware, Electronics & Cyber-Physical Systems  
> **Level:** Undergraduate Core + Hobbyist/Reproduction Track + Graduate/Honors Extensions  
> **Prerequisites:** [Foundations (Module 00)](../../foundations/README.md), basic C & Python 3  
> **Status:** Active

---

## Why This Course Exists

Have you ever wondered how a router, microcontroller, or smart appliance stores its operating system — and how engineers read that memory cleanly without corrupting a single bit?

Reading a flash chip looks simple on paper: wire up a few pins, send a "read" command, and save the bytes. In practice, real flash chips punish every hidden assumption:

- Forget a single **plane-select bit** on a 2-plane SPI NAND chip, and every odd block silently returns a copy of the previous even block — passing both CRC checks and double-read verification.
- Store a row address in a **16-bit integer** instead of 32 bits, and a 2 Gbit chip quietly wraps around halfway through, reading block 0 instead of block 1024.
- Hardcode one vendor's **status register bits**, and another chip's "corrected 1-bit error" gets misread as "uncorrectable / refresh immediately" — or quad reads fail silently because its quad-enable bit was never set.
- Stream raw pages over WiFi with no **per-page CRC32**, and a dropped TCP packet silently corrupts an entire filesystem image.

```text
+---------------+    SPI / I2C     +-------------------+    TCP / WiFi     +------------------+
|  Flash Chip   | <--------------> |  ESP32 Dumper     | <---------------> |  Host PC Tools   |
| NAND/NOR/EEP  |  CMD / Addr/Data | Profile + ECC +   |  I/P/A/G Session  | dump.py          |
| Pages, Planes |  (3.3V or 1.8V!) | Seq + Verify +    |  32B Header +     | verify_dump.py   |
| & Spare/OOB   |                  | Quad->x1 Fallback |  Page + CRC32     | ecc_stripper.py  |
+---------------+                  +-------------------+                   +------------------+
```

This course teaches you how non-volatile flash memory actually works from first principles — using a real, open-source ESP32 SPI NAND/NOR/EEPROM dumper as the engineering backbone. You do **not** need any hardware to complete the core course: every lab runs on your laptop in pure Python 3 standard library against faithful simulators and binary fixtures.

---

## Learning Outcomes

By the end of this course, you will be able to:

1. **Explain how SPI NAND, SPI NOR, and serial EEPROMs organize and address data** — including pages, spare/OOB areas, blocks, linear row addressing, multi-plane cache registers, and `9Fh` JEDEC ID vs. SFDP vs. ID-less detection.
2. **Reason about on-die ECC and factory bad-block markers** — why raw (ECC OFF) dumps preserve information that corrected dumps destroy, how status registers report bit-error severity, and why vendor differences belong in data profiles rather than hardcoded branches.
3. **Design fail-closed binary wire protocols** — implementing two-phase profile staging (`I`/`P`/`A`/`G`), 32-byte little-endian geometry headers with standard reflected CRC32 (`0xEDB88320`), golden-vector cross-language tests, and per-page CRC32 framing with cross-dump repair.
4. **Architect host-testable embedded firmware** — separating pure, hardware-free C logic (`nand_addr`, `nand_seq`, `nor_seq`, `nand_profile`, `dump_header`) from hardware drivers behind a bus callback interface, with behavioral fault-injection simulators.
5. **Diagnose silent storage corruption** using physical signatures, odd-block mirroring checks, bad-page sidecars, and datasheet register verification.

---

## Course Map

### Setup
- [Environment Setup & Verification](./setup/README.md) — Python 3.10+ zero-dependency core setup, optional C/PlatformIO firmware toolchain, and Real Hardware Options & Safety Guardrails (3.3 V vs 1.8 V warning, write protection, decoupling).

### Modules
| Module | Topic | Key Question Answered |
| :--- | :--- | :--- |
| [Module 01 — Flash Memory Organization & SPI Buses](./modules/01-flash-memory-and-spi-buses/lesson.md) | SPI x1/x4, pages/spare/blocks, 17-bit row addressing, multi-plane caches, NAND/NOR/EEPROM detection | *How does a microcontroller address a single byte inside a 256 MB multi-plane flash chip?* |
| [Module 02 — On-Die ECC, Bad Blocks & Vendor Profiles](./modules/02-ecc-bad-blocks-and-vendor-profiles/lesson.md) | Raw vs. corrected ECC dumps, factory bad-block markers, YAML-to-C 128-byte flat profiles | *Why should we dump raw bits with ECC off, and how do we support dozens of chips without fragile `if/else` chains?* |
| [Module 03 — Wire Protocols, Integrity & Dump Repair](./modules/03-wire-protocols-integrity-and-repair/lesson.md) | Two-phase `I`/`P`/`A`/`G` session, `NANDMP` v2 header, CRC32 golden vectors, per-page framing, majority-vote repair | *How do two different languages agree byte-for-byte on a stream and catch corruption down to the exact page?* |
| [Module 04 — Host-Testable Embedded Architecture](./modules/04-host-testable-embedded-architecture/lesson.md) | Pure C vs. hardware drivers, bus callbacks, fault-injecting simulators, quad→single fallback, ESP32 pin rules | *How do you thoroughly test a flash dumper before soldering a single wire?* |
| [Module 05 — Dual-Core Pipes, Read-Only Firewalls, ONFI & Carrier Hardware](./modules/05-dual-core-pipes-serprog-and-onfi/lesson.md) | Ping-pong FreeRTOS TX, `serprog` opcode firewall, ONFI 1.0 CRC-16, directional level shifters & P-FET power switch | *How do you safely double dump speed and protect 1.8 V chips on a real bench?* |
| [Module 06 — Carrier PCB Design, Power Protection & Signal Integrity](./modules/06-carrier-pcb-power-and-signal-integrity/lesson.md) | Isolated dual LDOs, boot-safe P-FET switch, `700 ms` RC discharge, Schottky OR-ing & dropout, `TXS0104E` Hi-Z, `ANTENNA_KEEPOUT`, KiCad 10 ERC/DRC | *How do you engineer a safe, pocket-sized carrier board and verify it before ordering a PCB?* |

### Hands-On Labs (Laptop-Runnable, Pure Python 3 Stdlib)
| Lab | Focus | Verification |
| :--- | :--- | :--- |
| [Lab 01 — NAND Addressing, Multi-Plane Simulator & Fallback](./labs/lab-01-nand-addressing-and-multiplane-sim/README.md) | Implement row/column/plane addressing, verified read with quad→single fallback under noise, and the odd-block plane-bug detector. | `python3 test_lab.py` passes all assertions against the 2-plane simulator. |
| [Lab 02 — Wire Header, Per-Page CRC & Cross-Dump Repair](./labs/lab-02-wire-header-and-page-crc-repair/README.md) | Pack/parse the 32-byte `NANDMP` v2 header against a pinned golden vector, verify framed streams, and repair corrupted dumps using CRC verdicts + majority vote. | `python3 test_lab.py` verifies exact golden hex, bad-page localization, and 100% recovery. |
| [Lab 03 — Profile-Driven Bad-Block Detection & OOB Stripper](./labs/lab-03-ecc-stripper-and-profile-bbm/README.md) | Implement configurable bad-block marker checking (offset, width, good byte, first/second/last page) and strip spare/OOB safely for both Micron and Dosilicon profiles. | `python3 test_lab.py` passes Micron (1-byte BBM) and DS35 (2-byte BBM) fixtures plus last-page marking. |
| [Lab 04 — Read-Only `serprog` Firewall, ONFI Parser & Ping-Pong Ring](./labs/lab-04-serprog-firewall-and-onfi-parser/README.md) | Implement ONFI 1.0 CRC-16 multi-copy recovery, a read-only `serprog` opcode firewall, and a 2-slot ping-pong ring. | `python3 test_lab.py` recovers corrupt ONFI copy 0, blocks all mutating opcodes, and verifies FIFO backpressure. |
| [Lab 05 — Carrier Power, Telemetry & UART Bridge](./labs/lab-05-carrier-power-telemetry-and-bridge/README.md) | Implement `V_TGT`/`VBAT` divider helpers, Schottky vs. ideal-diode dropout check, fail-closed power-cycle, fail-fast OLED, and bounded UART bridge tick. | `python3 test_lab.py` passes all 7 tests including `10,000`-byte flood escape. |

### Real-World Case Studies
- [Case Study Index](./case-studies/README.md)
- [CS-01 — The Two-Plane Aliasing Bug That Passed Every Check](./case-studies/cs-01-two-plane-aliasing-bug.md) — How missing column bit 12 made odd blocks mirror even blocks silently while CRC and double-read verification both reported OK.
- [CS-02 — Twin Silent Bugs: 16-Bit Row Overflow & CRC32 Polynomial Typo](./case-studies/cs-02-crc-polynomial-and-row-overflow.md) — Why self-consistent tests missed `0xEDB88420` vs `0xEDB88320`, and how `uint16_t` truncated 2 Gbit chip addresses.
- [CS-03 — Silent Stream Corruption & Vendor Register Drift](./case-studies/cs-03-silent-corruption-and-vendor-profile-drift.md) — Closing the TCP corruption gap with proto v2 per-page CRCs, catching uncorrectable ECC pages, and fixing Dosilicon DS35 vs. Micron `B0h`/`C0h` mismatches.
- [CS-04 — The Toolchain Macro That Broke CI (`#define quad quad_t`)](./case-studies/cs-04-toolchain-macro-collision-in-ci.md) — Why local `espressif32@6.13` passed while CI's `espressif32@9.0.0` failed, and how include order rewrites struct field names.
- [CS-05 — PCB Pad Rotation, USB-C Clearance & Carrier Review](./case-studies/cs-05-pcb-pad-rotation-and-carrier-review.md) — KiCad 10 absolute pad rotation (`0.015 mm` gap), Y-down `270°` vs `90°`, `J6` USB-C plug clearance, Schottky LiPo dropout, fail-open power-cycle, and bounded UART escape.

### Reference & Reproduction Guides (Hobbyist / Maker Track)
- [Hardware & Protocol Blueprint](./reference/hardware-blueprint.md) — Complete pinouts (ESP32-classic VSPI, ESP32-S3 FSPI, forbidden GPIOs, I2C-on-SPI-clip mapping), 3.3 V vs 1.8 V safety notes, MT29F2G01 & DS35Q1GA command/feature registers, 128-byte `active_profile_t` layout, 32-byte `NANDMP` v2 header, and `I`/`P`/`A`/`G` session v3 frames.
- [End-to-End Reproduction Cookbook](./reference/reproduction-cookbook.md) — Step-by-step PlatformIO build/flash, serial menu config, `dump.py` streaming, `verify_dump.py`, `ecc_stripper.py`, `check_planes.py`, adding a chip YAML, and running native + Python test suites.

### Capstone & History
- [Capstone Project](./capstone/README.md) — Build an end-to-end simulated extraction & verification pipeline with Undergraduate Core and Graduate/Honors grading rubrics.
- [Course Log](./COURSE_LOG.md) — Incremental history of lessons, labs, and case studies distilled from real engineering milestones.

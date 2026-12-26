# Course Log

Incremental record of modules, hands-on labs, case studies, and engineering principles distilled into **SPI Flash Memory, Non-Volatile Storage & Embedded Firmware Extraction**.

| Date | Area Updated | Engineering Principle / Lesson Distilled |
| :--- | :--- | :--- |
| 2026-12-26 | Initial course creation (`README.md`, `setup/`, Modules 01–04, Labs 01–03, Case Studies 01–03, `reference/`, `capstone/`) | Distilled full architecture and debugging history of a chip-agnostic ESP32 SPI NAND / SPI NOR / Serial EEPROM dumper: SPI bus & multi-plane NAND addressing, `uint16_t` row-address overflow, plane-select aliasing bug, on-die ECC raw vs. corrected trade-offs, data-driven 128-byte vendor profiles, fail-closed two-phase wire session (`I`/`P`/`A`/`G`), `NANDMP` v2 header & CRC32 golden-vector testing (`0xEDB88320`), per-page CRC32 framing with cross-dump repair, and pure hardware-free C sequencing tested via fault-injecting simulators. |

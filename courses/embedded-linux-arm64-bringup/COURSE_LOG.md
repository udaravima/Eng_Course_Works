# Course Evolution Log — Embedded Linux and ARM64 SoC Bring-Up

This log tracks how modules, hands-on labs, and case studies in `embedded-linux-arm64-bringup` were added or refined from real-world engineering work. All entries are strictly sanitized (no private project details, hostnames, IPs, device IDs, or proprietary code).

| Date | Area Updated | Engineering Principle / Lesson Distilled |
| :--- | :--- | :--- |
| 2026-12-19 | Initial scaffold & full 9-module syllabus | Distilled end-to-end ARM64 mainline Linux bring-up into 9 zero-prior-knowledge modules (`01`–`09`), each with `lesson.md`, `check-yourself.md`, diagrams, worked math, and `[Grad / Honors Extension]` blocks. |
| 2026-12-19 | 4 laptop-runnable hands-on labs (`Lab 01`–`Lab 04`) | Created hardware-independent Python & C labs with `starter/`, `solution/`, binary/JSON fixtures, and automated checkpoint tests covering ELF/GPT forensics, reserved-memory/DSI validation, 3 real C kernel driver bugs, and MIPI RAW10 Bayer unpacking + V4L2 `+1` leak debugging. |
| 2026-12-19 | 5 sanitized "Break & Fix" case studies & Capstone | Added `CS-01`–`CS-05` (IST3038H `BIT(27)` burst bug, `s2idle` `ramoops` NULL-deref, `hi846` `pm_runtime` `+1` leak, negative current vs. `-errno`, and aftermarket TFT ID spoofing) plus the automated Pre-Flight Board Auditor capstone. |
| 2026-12-19 | Three-Track Hobbyist/Reproduction upgrade & `reference/` blueprints | Adopted the Three-Track model (Undergraduate Core + `[Hardware / Hobbyist Track]` + `[Grad / Honors Extension]`), added full sanitized `reference/hardware-blueprint.md` (6 I2C buses, SM5703/ABOV/EA8061S/camera register & pinout maps) and `reference/reproduction-cookbook.md`, updated `setup/README.md` with accessible hardware options & safety guardrails, and added "Tinker & Explore" prompts across Labs 01–04. |

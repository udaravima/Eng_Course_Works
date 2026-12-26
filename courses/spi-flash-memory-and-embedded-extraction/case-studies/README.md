# Real-World Case Studies

Every case study below is distilled from a real bug uncovered while building and testing the chip-agnostic ESP32 SPI NAND / NOR / EEPROM dumper. Each follows the same forensic structure:

1. **Symptom** — What visibly went wrong
2. **Misleading Hypothesis** — What *looked* like the cause at first
3. **Ground-Truth Evidence** — The exact counter, byte signature, or datasheet clue that exposed the truth
4. **Root Cause & Principle** — The general engineering lesson
5. **Reproducible Mini-Drill** — Where to trigger and fix the same bug locally

| Case Study | Bug Class | Key Takeaway |
| :--- | :--- | :--- |
| [CS-01 — The Two-Plane Aliasing Bug That Passed Every Check](./cs-01-two-plane-aliasing-bug.md) | Hardware state assumption | Double-read verify and CRC32 cannot catch deterministic addressing bugs — verify against the datasheet's plane model. |
| [CS-02 — Twin Silent Bugs: 16-Bit Row Overflow & CRC32 Polynomial Typo](./cs-02-crc-polynomial-and-row-overflow.md) | Integer truncation & cross-language drift | Never narrow row addresses below `uint32_t`, and always pin exact golden byte vectors across languages. |
| [CS-03 — Silent Stream Corruption & Vendor Register Drift](./cs-03-silent-corruption-and-vendor-profile-drift.md) | Missing integrity seals & hardcoded silicon assumptions | Protect every page over TCP, check on-die `ECCS` bits, and move vendor register differences into data profiles. |
| [CS-04 — The Toolchain Macro That Broke CI (`#define quad quad_t`)](./cs-04-toolchain-macro-collision-in-ci.md) | Toolchain drift & macro collision | Avoid short POSIX-adjacent struct field names and verify builds against current CI toolchains. |
| [CS-05 — PCB Pad Rotation, USB-C Clearance & Carrier Review](./cs-05-pcb-pad-rotation-and-carrier-review.md) | CAD frame assumptions, mechanics & fail-open handlers | Verify absolute pad angles, external plug clearance, LiPo dropout budgets, fail-closed power cycles, and bounded I/O loops before ordering hardware. |

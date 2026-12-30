# Environment Setup — Embedded Bootloaders, Firmware Reverse Engineering & OpenWrt Bring-Up

> **Goal:** Prepare a zero-dependency laptop environment so every lab and simulator runs out of the box — plus optional disassembler tools and safe 3.3 V bench guardrails if you want to explore real router hardware.

## Required Tools (Laptop Core Track)

All ten core labs and the capstone run in **pure Python 3 standard library** (`struct`, `zlib`, `hashlib`, `json`, `argparse`) — no `pip` packages, root privileges, Docker daemon, or physical hardware required.

| Tool | Minimum Version | Purpose |
| :--- | :--- | :--- |
| `python3` | `3.10+` | Runs all partition carvers, CRC/calibration auditors, MIPS32 stub builders, and the gated UART/XMODEM bootloader simulator |
| `git` | `2.30+` | Version control and inspecting your changes |

## Short exercises for labs 6 to 10

Tested with Python 3.14.4. From the course folder run `python3 labs/lab-06-device-tree/solution/test_lab.py`. Look for `All examples passed`.

## How to edit your first short exercise

A function is a named set of steps. The lab calls a function named `check` once for each example. The names between the parentheses stand for the values you get. The word `return` sends your answer back. For example, this function checks if a room has space.

```python
def check(seats, people):
    if seats < people:
        return "full"
    return "space"
```

Try tracing `check(2, 3)` on paper. Two is less than three, so the answer is `"full"`. Keep the spaces at the start of each line. Python uses them to tell which steps belong together.

- Use `=` to save a value and `==` to check whether two values match.
- Use `>=` for “at least” and `<=` for “at most”.
- A list holds several values. For example, `sum([2, 3])` gives 5.
- Keep quotes around text. Copy the spelling of the expected answer exactly.
- If you get stuck, open the solution. Cover the last line and predict it.

### Optional Tools (For Deeper Exploration & Real Hardware)

| Tool | Purpose |
| :--- | :--- |
| `pyserial` (`python3-serial`) | Talking to a real USB-to-UART adapter (`/dev/ttyUSB0` or `/dev/cu.SLAB_USBtoUART`) |
| `capstone` (`python3-capstone`) / `radare2` / `llvm-objdump` | Disassembling real MIPS32 binaries and inspecting ELF files |
| `dtc` (`device-tree-compiler`) | Compiling and decompiling Linux Device Tree blobs (`.dts` ↔ `.dtb`) |

---

## Installation Steps

### Linux / WSL2 (Ubuntu/Debian)
```bash
sudo apt update && sudo apt install -y python3 git
# Optional tools for hardware & disassembly exploration:
sudo apt install -y python3-serial python3-capstone device-tree-compiler
```

### macOS
```bash
brew install python git dtc
```

---

## Optional Real-Hardware Options & Safety Guardrails *(Hobbyist Track)*

You do **not** need physical hardware for the core labs. If you want to practice on real hardware alongside the lessons:

| Option | Approx. Cost | What You Can Practice Safely |
| :--- | :--- | :--- |
| Any Linux laptop | \$0 | Inspect `/proc/mtd` (or `/proc/iomem`), PCIe IDs (`/sys/bus/pci/devices`), and run both simulated labs |
| CP2102 or FT232RL **3.3 V** USB-to-TTL UART adapter | \$3–\$8 | Loopback TX↔RX timing tests; passive 3.3 V boot-log capture on spare routers |
| Spare EOL OpenWrt-capable router / ISP gateway (`EN7528`, `MT7621`, `IPQ4019`) | \$5–\$20 (used) | Multimeter pinout probing, read-only flash backup, passive UART boot observation, and zero-flash-write RAM-boot |

### Mandatory Bench Safety Guardrails
- **3.3 V logic ONLY (never RS-232, never 5 V TTL, never connect `VCC`):** SoC UART pins tolerate **3.3 V** (and some modern SoCs use **1.8 V** — always measure idle TX voltage with a multimeter relative to `GND` first!). Never wire the USB-UART adapter's `3.3V`/`5V` power pin to the router's UART header; connect **only `GND`, `TX`, and `RX`**.
- **Check series resistors on UART headers:** Many production boards route UART `TX` and `RX` through small `1 kΩ` SMD series resistors next to the 3-pin header (or omit one resistor completely to lock out factory consoles). If you see boot text (`TX` works) but your keypresses do nothing (`RX` dead), power off completely and check continuity (`Ω`) from the `RX` header pin across its adjacent series resistor!
- **100% Safe (Read-Only / Volatile):** Passive UART logging, multimeter voltage checks (careful not to bridge adjacent pins), offline dump carving, and **RAM-booting** at volatile DRAM addresses (a power cycle wipes RAM cleanly).
- **Requires Verified Full-Chip Backup First:** Writing **any** flash partition (`mtd write`, UBI format, bootloader upgrade). **Never overwrite `mtd0` (`bootloader`)** while bringing up a new OS — keep stock `mtd0` and at least one of the two A/B OS banks untouched so the board can always recover.

---

## Verification Check

Run this one-line check to verify your Python 3 environment, big-endian XMODEM CRC-16 (`0x1021`), and inverted IEEE CRC-32 (`0xEDB88320`):

```bash
python3 -c 'import sys,zlib,hashlib,struct; assert sys.version_info>=(3,10); assert (zlib.crc32(b"123456789")&0xffffffff)==0xcbf43926; print("Environment OK:", sys.version.split()[0])'
```

**Expected output:** `Environment OK: 3.1x.x`

# End-to-End Reproduction Cookbook

Copy-pasteable commands for reproducing the ESP32 SPI NAND / NOR / EEPROM dumper workflow on your own bench (all IP addresses below use RFC 5737 documentation placeholder `192.0.2.42`).

---

## 1. Run Automated Tests (No Hardware Needed)

```bash
# Host-side Python tools & golden wire-format checks
pip install -r requirements-dev.txt
python3 -m pytest

# Pure C/C++ logic, golden profile blobs & multi-plane/NOR simulators
pio test -e native
```

---

## 2. Build & Flash Firmware

```bash
# ESP32-classic (VSPI / SPI3, GPIO 5/18/19/21/22/23)
pio run -e esp32dev -t upload

# ESP32-S3 (FSPI / SPI2, GPIO 9/10/11/12/13/14)
pio run -e esp32-s3-devkitc-1 -t upload

# ESP32-S3 Super Mini Carrier v2.1 (FH4R2: 4 MB flash, 2 MB PSRAM)
pio run -e esp32-s3-supermini -t upload
```

### Regenerate & Verify the Carrier PCB (KiCad 10)

```bash
python3 hardware/esp32-s3-supermini-carrier/gen_schematic.py
HOME=/tmp kicad-cli sch erc --severity-error --exit-code-violations \
  --output /tmp/s3-v21-erc.rpt hardware/esp32-s3-supermini-carrier/esp32-s3-supermini-carrier.kicad_sch
HOME=/tmp kicad-cli sch export netlist --format kicadsexpr \
  -o /tmp/s3-v21.net hardware/esp32-s3-supermini-carrier/esp32-s3-supermini-carrier.kicad_sch
python3 hardware/esp32-s3-supermini-carrier/gen_pcb.py /tmp/s3-v21.net
HOME=/tmp kicad-cli pcb upgrade hardware/esp32-s3-supermini-carrier/esp32-s3-supermini-carrier.kicad_pcb
HOME=/tmp kicad-cli pcb drc --schematic-parity --refill-zones --save-board \
  --severity-error --exit-code-violations --output /tmp/s3-v21-drc.rpt \
  hardware/esp32-s3-supermini-carrier/esp32-s3-supermini-carrier.kicad_pcb
```

PlatformIO automatically runs `pre:tools/gen_profiles.py` to compile `db/` YAML definitions into `src/nand_profiles_generated.h`. Any malformed chip YAML fails the build immediately.

---

## 3. Configure Over Serial Monitor

```bash
pio device monitor -b 115200
```

At boot, verify the detected chip ID (e.g., `Detected: MT29F2G01ABAGD (0x2C 0x24)`):
1. Enter WiFi SSID (`[1]`), Password (`[2]`), and TCP Port (`[3]`).
2. Keep **[E] ECC on read: OFF (raw)** for lossless archiving (default).
3. Start at a conservative SPI clock (e.g., `1 MHz` to validate wiring, then step up to `10 MHz` once stable).
4. Press **`S`** to save to NVS and start serving.

*(If WiFi fails to connect, press `M` in the serial monitor to re-open the menu live.)*

---

## 4. Capture, Verify & Repair Dumps

```bash
# Capture dump (IP remembered in local dump.config.json after first run)
python3 dump.py --ip 192.0.2.42
python3 dump.py                          # subsequent runs

# Check a single dump's per-page CRC32 health
python3 verify_dump.py target/nand_raw_dump_1.bin

# Repair across 3 dumps (CRC-good copy verbatim; majority vote only if all bad)
python3 verify_dump.py target/dump1.bin target/dump2.bin target/dump3.bin -o target/repaired.bin

# Alternative byte-level majority vote (no CRC sidecars needed)
python3 tools/binary_compare_fix.py target/dump1.bin target/dump2.bin target/dump3.bin
```

---

## 5. Check for Two-Plane Aliasing & Strip OOB/Spare

```bash
# Scan a 2-plane dump for odd blocks mirroring the preceding even block's last page
python3 tools/check_planes.py target/repaired.bin

# Strip spare/OOB using geometry & bad-block marker from the .meta.json sidecar
python3 ecc_stripper.py target/repaired.bin target/clean.bin \
        --meta target/nand_raw_dump_1.bin.meta.json

# Or specify an explicit profile from db/
python3 ecc_stripper.py target/repaired.bin target/clean.bin --profile DS35Q1GA
```

---

## 6. Add a New SPI NAND Chip YAML

Create `db/chips/<PART>.yml` using the JEDEC ID printed by the serial monitor:

```yaml
MY_NAND_1G:
  id: {mfr: 0xEF, dev: 0xAA, dev2: null, onfi: null}
  family: spi-nand
  profile: micron
  geometry: {page_size: 2112, spare_size: 64, pages_per_block: 64, total_blocks: 1024, planes: 1}
  read_mode: single
  vcc_mv: 3300
  resident: false
  datasheet: "Vendor datasheet reference"
  notes: "1Gb SLC example entry"
```

Validate and inspect:
```bash
python3 tools/chipdb.py
python3 tools/gen_profiles.py
pio test -e native
```

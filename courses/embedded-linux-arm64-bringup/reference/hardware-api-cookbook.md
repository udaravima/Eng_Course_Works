# Hardware API & Hobbyist Programming Cookbook (Bash & Python)

> **Purpose:** Copy-pasteable Bash and Python recipes for talking to real Linux hardware peripherals—cameras (`libcamera` / GStreamer / V4L2), IIO sensors (accelerometer, ambient light, proximity), battery/charger `power_supply`, thermal `hwmon` zones, LEDs, force-feedback haptics (`evdev`), USB OTG, and GNSS/GPS—plus 3 safe weekend hobbyist projects!
> **Works On:** Any mainline Linux ARM64 board (such as an `MSM8917` device or Raspberry Pi), and most `sysfs` / `hwmon` / `power_supply` / `evdev` commands also work on an ordinary Linux laptop.

---

## 1. Camera Capture in CLI & Python (`libcamera` / GStreamer / V4L2)

### Why Not Open `/dev/video0` Directly?
Unlike a USB webcam that delivers ready-to-display JPEG/YUYV frames, embedded MIPI-CSI2 capture nodes (`/dev/video0`) output **raw 10-bit packed Bayer** frames (`SGBRG10P` / `SGRBG10P`) and only after Media Controller links (`CSIPHY -> CSID -> ISPIF -> VFE`) are configured via `media-ctl`. For standard RGB/BGR frames with Auto Exposure (AE) and Auto White Balance (AWB), go through **`libcamera`** (`libcamerasrc`) or **PipeWire** (`pipewiresrc`).

### Option A — Quick CLI Capture (`cam`) & Manual VCM Lens Focus
```sh
cam -l                                                      # List detected cameras
cam -c 2 --capture=5 -s role=still -F/tmp/rear8mp-#.ppm     # Full 8 MP rear still (RGB)
cam -c 2 --capture=5 -s role=raw,width=3264,height=2448     # Full 8 MP rear raw10 (30 fps)
cam -c 1 --capture=5 -s role=still -F/tmp/front5mp-#.ppm    # Full 5 MP front still (RGB)

# Manual rear lens focus via VCM actuator (0 = infinity .. 1023 = macro)
v4l2-ctl -d "$(media-ctl -e 'dw9768 6-000c')" --set-ctrl focus_absolute=450
```

### Option B — Python + OpenCV (`libcamerasrc`)
```python
import cv2

pipe = (
    "libcamerasrc ! "
    "video/x-raw,width=1280,height=720,format=BGR ! "
    "appsink drop=true max-buffers=1"
)
cap = cv2.VideoCapture(pipe, cv2.CAP_GSTREAMER)
ok, frame = cap.read()
if ok:
    cv2.imwrite("shot.jpg", frame)
cap.release()
```
- Swap `libcamerasrc` for `pipewiresrc` to share the camera concurrently with desktop apps.
- If your camera sensor reports `rotation = <270>` in Device Tree and OpenCV needs explicit pixel rotation, add `! videoflip video-direction=auto !`.

### Option C — Zero-OpenCV Python (`gst-launch-1.0` Pipe + NumPy)
```python
import subprocess
import numpy as np

w, h = 640, 480
cmd = [
    "gst-launch-1.0", "-q",
    "libcamerasrc", "num-buffers=1", "!",
    f"video/x-raw,width={w},height={h},format=RGB", "!",
    "fdsink", "fd=1",
]
raw = subprocess.check_output(cmd)
img = np.frombuffer(raw, dtype=np.uint8).reshape((h, w, 3))
```

---

## 2. Linux Hardware Peripheral Map (Resolve by Identity, Never Index!)

> **Golden Embedded Rule:** Always look up `/sys/bus/iio/devices/iio:device*`, `/sys/class/hwmon/hwmon*`, and `/dev/input/event*` by their `name` attribute—never hardcode `iio:device0` or `event3`, because probe order can shift across reboots!

| Peripheral | Linux Subsystem / Identity Name | Key Sysfs / Device Attributes |
| :--- | :--- | :--- |
| **3-Axis Accelerometer** (`ST LIS2HH12`) | IIO (`name=lis2hh12`) | `in_accel_{x,y,z}_raw` × `in_accel_x_scale` (`→ m/s²`) |
| **Ambient Light** (`Sensortek STK3013`) | IIO (`name=stk3310`) | `in_illuminance_raw` × `in_illuminance_scale` (`→ lux`) |
| **Proximity** (`Sensortek STK3013`) | IIO (`name=stk3310`) | `in_proximity_raw` (higher = closer) |
| **Battery Fuel Gauge** (`SM5703 FG`) | `/sys/class/power_supply/sm5703-battery/` | `capacity` (%), `status`, `voltage_now` (µV), `current_now` (µA), `temp` (0.1 °C) |
| **Charger & 80% Charge Hold** (`SM5703`) | `/sys/class/power_supply/sm5703-charger/` | `online`, `status`, `charge_control_limit` (`0` = charge, `1` = hardware pause) |
| **Thermal Zones** | `/sys/class/hwmon/hwmon*` | `name` + `temp1_input` (`m°C → ÷ 1000`) |
| **Rear Torch / Front LED** | `/sys/class/leds/white:torch/brightness` (`0..12`), `/sys/class/leds/led/brightness` (`0..8`) | Write integer brightness level |
| **Vibration Motor** (`regulator-haptic`) | Input Force-Feedback (`name=regulator-haptic`) | `evdev` `FF_RUMBLE` effect or `fbcli -E message-new-instant` |
| **Physical Keys & Touchkeys** | Input (`GPIO Buttons`, `ABOV A96T316 Touchkeys`) | Standard Linux `evdev` `EV_KEY` events |
| **GNSS / GPS** (`Qualcomm MPSS LOC`) | `ModemManager` (`qrtr://0`) + `GeoClue` | `mmcli -m 0 --location-enable-gps-raw --location-enable-gps-nmea` |
| **USB OTG Host (`5 V` VBUS)** | `/sys/class/extcon/extcon0/state` + `sm5703_vbus` | Automatically switches to `USB-HOST=1` and enables 5 V (`0.9 A`) VBUS |

---

## 3. Copy-Pasteable Bash Recipes

```bash
# Helper: resolve an IIO sysfs directory by sensor name (reboot-safe!)
iio_by_name() {
    grep -rl "^$1$" /sys/bus/iio/devices/iio:device*/name | sed 's|/name$||'
}

# 1. Read 3-axis accelerometer (m/s^2)
ACC=$(iio_by_name lis2hh12)
awk -v x="$(cat "$ACC/in_accel_x_raw")" \
    -v y="$(cat "$ACC/in_accel_y_raw")" \
    -v z="$(cat "$ACC/in_accel_z_raw")" \
    -v s="$(cat "$ACC/in_accel_x_scale")" \
    'BEGIN { printf "Accel: X=%.2f Y=%.2f Z=%.2f m/s^2\n", x*s, y*s, z*s }'

# 2. Read ambient light (lux) and proximity
STK=$(iio_by_name stk3310)
awk -v l="$(cat "$STK/in_illuminance_raw")" \
    -v s="$(cat "$STK/in_illuminance_scale")" \
    -v p="$(cat "$STK/in_proximity_raw")" \
    'BEGIN { printf "Light: %.1f lux | Prox: %d\n", l*s, p }'

# 3. Read battery voltage, signed current, and temperature
BAT=/sys/class/power_supply/sm5703-battery
echo "Battery: $(cat "$BAT/capacity")% ($(cat "$BAT/status")), \
$(awk '{printf "%.2fV", $1/1e6}' "$BAT/voltage_now"), \
$(awk '{printf "%.0fmA", $1/1e3}' "$BAT/current_now"), \
$(awk '{printf "%.1fC", $1/10}' "$BAT/temp")"

# 4. Read all thermal zones (works on Linux laptops too!)
for h in /sys/class/hwmon/hwmon*; do
    [ -r "$h/temp1_input" ] && awk -v n="$(cat "$h/name")" \
        '{printf "%-18s %.1fC\n", n, $1/1000}' "$h/temp1_input"
done

# 5. Blink rear torch LED safely (0 = off .. 12 = max)
echo 4 | sudo tee /sys/class/leds/white:torch/brightness
sleep 1
echo 0 | sudo tee /sys/class/leds/white:torch/brightness

# 6. Enable GPS/GNSS outdoors or near a window (disable afterward to save power)
sudo mmcli -m 0 --location-enable-gps-raw --location-enable-gps-nmea
sudo mmcli -m 0 --location-set-gps-refresh-rate=1
sudo mmcli -m 0 --location-get
sudo mmcli -m 0 --location-disable-gps-raw --location-disable-gps-nmea
```

---

## 4. Python Recipes (Zero Extra Packages for Sysfs; `evdev` for Haptics/Keys)

### Reading IIO, Battery & Thermal Telemetry (`pathlib` only)
```python
from pathlib import Path


def find_iio(name: str) -> Path:
    for dev in Path("/sys/bus/iio/devices").glob("iio:device*"):
        name_file = dev / "name"
        if name_file.exists() and name_file.read_text().strip() == name:
            return dev
    raise FileNotFoundError(f"IIO device not found: {name}")


acc = find_iio("lis2hh12")
scale = float((acc / "in_accel_x_scale").read_text())
ax, ay, az = [int((acc / f"in_accel_{axis}_raw").read_text()) * scale for axis in "xyz"]
print(f"Accel: x={ax:.2f}, y={ay:.2f}, z={az:.2f} m/s^2")

for h in sorted(Path("/sys/class/hwmon").glob("hwmon*")):
    t = h / "temp1_input"
    if t.exists():
        print(f"{(h / 'name').read_text().strip():18s}: {int(t.read_text()) / 1000:.1f}C")
```

### Triggering Haptics & Reading Hardware Buttons (`python3-evdev`)
```python
import time
from evdev import InputDevice, list_devices, ecodes, ff


def find_input(name: str) -> InputDevice:
    for path in list_devices():
        dev = InputDevice(path)
        if dev.name == name:
            return dev
    raise FileNotFoundError(f"Input device not found: {name}")


# Buzz haptic motor for 250 ms
vib = find_input("regulator-haptic")
rumble = ff.Rumble(strong_magnitude=0xFFFF, weak_magnitude=0xFFFF)
effect = ff.Effect(
    ecodes.FF_RUMBLE, -1, 0,
    ff.Trigger(0, 0), ff.Replay(250, 0),
    ff.EffectType(ff_rumble_effect=rumble),
)
eid = vib.upload_effect(effect)
vib.write(ecodes.EV_FF, eid, 1)
time.sleep(0.3)
vib.erase_effect(eid)
```

---

## 5. Weekend Hobbyist Mini-Projects

Once you can read sensors and capture frames in Python, try building one of these self-contained weekend projects on a repurposed Linux phone or Raspberry Pi:

1. **Motion-Triggered Home Security Camera:** Poll the accelerometer (`lis2hh12`) or proximity sensor (`stk3310`) in a Python loop. On trigger, capture a `1280×720` snapshot via `libcamerasrc`, blink the rear torch for `150 ms`, and serve the latest photo over a local HTTP server while running plugged-in with an **80% battery charge limit**!
2. **Containerized Sensor Telemetry Exporter:** Package a lightweight Python HTTP endpoint in a **rootless Podman** container that reads `/sys/class/power_supply/`, `/sys/class/hwmon/`, and IIO sensors and exports `/metrics` in Prometheus text format for a Grafana dashboard.
3. **Tilt-Controlled Smart Flashlight:** Map the accelerometer's pitch angle (`atan2(ax, az)`) to `/sys/class/leds/white:torch/brightness` (`0..12`), using the proximity sensor (`in_proximity_raw`) as an automatic safety shutoff whenever the phone is placed face-down or in a pocket!

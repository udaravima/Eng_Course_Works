# CS-03: The `+1` Return Value That Caused `VFE sof timeout`

## 1. Context & Setup
An 8 MP rear MIPI-CSI2 camera sensor (`SK Hynix HI-846`) probed cleanly over Qualcomm's CCI I2C bus (chip ID `0x0846`), and `libcamera` listed the camera. We attempted to capture 3 raw frames through `CSIPHY0 -> CSID0 -> ISPIF0 -> VFE0 -> /dev/video0`.

## 2. The Symptom
Capture hung for several seconds and failed with zero frames:
```text
qcom-camss 1b34000.camss: VFE sof timeout
```

## 3. The Misleading Clue
`VFE sof timeout` ("Start of Frame never arrived") almost always looks like a physical MIPI-CSI2 wiring problem: wrong lane mapping (`clock-lanes` / `data-lanes`), wrong link frequency, bad MCLK clock, or an unpowered sensor rail.

## 4. Telemetry & Ground Truth
We applied **pipeline bisection** + **Linux dynamic debug (`dyndbg`)**:
1. First, we enabled `msm_csid0`'s built-in **Test Pattern Generator (`test_pattern=1`)** bypassing the sensor and `CSIPHY0`. It captured 3 frames instantly—proving 100% of `CSID`, `ISPIF`, `VFE`, clocks, and IOMMU DMA worked!
2. Next, we ran `echo "file hi846* +p" > /sys/kernel/debug/dynamic_debug/control` and captured again. `dmesg` showed:
   - `hi846_start_streaming: started streaming successfully` **never printed**!
   - On stop, V4L2 printed `WARNING: drivers/media/v4l2-core/v4l2-subdev.c:484 at call_s_stream` (`WARN_ON(sd->s_stream_enabled == !!enable)`), proving V4L2 thought streaming never started even though `qcom-camss` thought it had!

## 5. Root Cause & Fix
In upstream `drivers/media/i2c/hi846.c`:
1. `hi846_set_ctrl()` called `ret = pm_runtime_get_if_in_use(&client->dev);` — which returns **`+1`** when the sensor is powered on!
2. `ret` was **never reset to `0`**, and `hi846_write_reg_16(..., &ret)` only modifies `*err` on an error—so `hi846_set_ctrl()` returned **`+1`**.
3. `__v4l2_ctrl_handler_setup()` aborted on non-zero `ret` (`+1`), causing `hi846_start_streaming()` to abort **before writing `STREAM_ON`** and power the sensor back off!
4. `qcom-camss` checked `if (ret < 0)`—treating **`+1`** as success and waiting forever for frames from an unpowered sensor!

Checking `if (ret < 0) return ret;` and resetting **`ret = 0;`** right after `pm_runtime_get_if_in_use()` immediately unlocked sustained `30.0 fps` capture!

## 6. Try It Yourself
Compile and run **Part B** of [Lab 04 (`labs/lab-04-raw10-and-camera-pipeline/starter/v4l2_stream_sim.c`)](../labs/lab-04-raw10-and-camera-pipeline/README.md) to watch this exact four-function cascade happen live and fix it in 3 lines.

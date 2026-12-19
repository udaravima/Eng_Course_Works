# Module 06: Heterogeneous SoCs — Remoteproc, TrustZone PIL & Radio Subsystems

> **Prerequisites:** [Module 05: I2C Buses & Kernel Debugging](../05-i2c-pmic-input-and-debugging/lesson.md)
> **Estimated Reading Time:** 45 minutes
> **Paired Lab:** [Lab 02: Reserved Memory Map & MIPI-DSI Timing Validator](../../labs/lab-02-memory-map-and-dsi-validator/README.md)
> **Reference Blueprint:** [Hardware Blueprint (Sections 1 & 6)](../../reference/hardware-blueprint.md) · [Hardware API Cookbook](../../reference/hardware-api-cookbook.md)

---

## 1. The Problem & Stakes (Why This Exists)

A modern mobile System-on-Chip is not one computer—it is **four independent computers sharing a single piece of silicon and one chip of RAM**:
1. **APSS (Application Processor):** The 4× ARM Cortex-A53 cores running mainline Linux.
2. **WCNSS (Wireless Connectivity Subsystem):** Its own real-time processor handling Wi-Fi and Bluetooth.
3. **ADSP (Audio Digital Signal Processor):** A Qualcomm Hexagon DSP running audio mixing, routing, and voice processing.
4. **MPSS (Modem Processor Subsystem):** A second Hexagon DSP running 4G LTE cellular protocols and GPS/GNSS.

How does Linux load firmware into three separate real-time processors, start them safely, and talk to them—without letting a rogue co-processor overwrite Linux's RAM?

---

## 2. Core Mental Model & Causal Chain

### Remoteproc + TrustZone PIL (Peripheral Image Loading)

Linux cannot simply copy firmware into RAM and toggle a reset pin. Qualcomm hardware enforces cryptographic authentication through **TrustZone (`EL3`)**:

```mermaid
flowchart TD
    APSS["APSS (Mainline Linux, EL1)<br/>remoteproc framework"] -->|"1. Reads signed .mdt + .bXX<br/>into reserved 'no-map' RAM"| RAM["Isolated Reserved RAM<br/>mpss_mem · adsp_mem · wcnss_mem"]
    APSS -->|"2. Calls SMC (PIL Auth)"| TZ["TrustZone / QSEE (EL3)<br/>Verifies RSA signature & locks XPU firewall"]
    TZ -->|"3. Releases co-processor from reset"| SUB["Running Co-Processors"]
    SUB --> WCN["WCNSS -> SMD/RPMSG<br/>wcn36xx (wlan0) + btqcomsmd (hci0)"]
    SUB --> ADSP["ADSP -> SMD/APR<br/>QDSP6 Audio + ALSA card0"]
    SUB --> MPSS["MPSS -> QRTR / BAM-DMUX<br/>ModemManager + GNSS/GPS"]
```

Follow the five-step causal chain:
1. Linux's `remoteproc` driver reads the signed metadata header (`wcnss.mdt`, `adsp.mdt`, or `modem.mdt` + `mba.mbn`) and segments (`*.b00`, `*.b01`, ...) from `/lib/firmware/`.
2. Linux copies those segments into a **`no-map` reserved physical RAM region** that Linux's own memory allocator is forbidden from touching.
3. Linux issues an ARM **Secure Monitor Call (`SMC`)** to TrustZone (`EL3`).
4. TrustZone checks the vendor's RSA signature, programs hardware memory firewalls (**XPU**) so the co-processor can *only* access its own reserved region, and releases the co-processor from reset.
5. Once running, Linux communicates with each co-processor over shared-memory message rings (**SMD**, **APR**, **QRTR**, and **BAM-DMUX**).

### Why Linux's Deferred Probe (`-EPROBE_DEFER`) Makes Audio "Magically" Appear

Before `adsp` boots, the Linux sound card driver probes and cannot find its DSP audio endpoints (`MultiMedia1..4`). Instead of failing permanently, it returns **`-EPROBE_DEFER`**—telling the Linux driver core *"try me again whenever a new device registers!"*

The millisecond `adsp` finishes booting (even 90 seconds later!), `APR` registers its audio services, Linux retries the deferred sound card probe, the PM8937 audio codec binds, and ALSA card `0` appears automatically!

### Higher-Level Radio Features Riding on Co-Processors

Once the three co-processors are online, major smartphone features work using standard Linux userspace stacks:
- **GNSS / GPS (`MPSS` → `QRTR` → `ModemManager` → `GeoClue`):** The GPS/GLONASS receiver runs inside the modem DSP using a 2 MiB `gps_mem` carveout and speaks **QMI LOC** over `qrtr://0`. `ModemManager` feeds NMEA sentences and XTRA A-GPS ephemeris data into `GeoClue` for map apps.
- **Wi-Fi Hotspot (`wcn36xx` AP mode + `nftables` + `dnsmasq`):** The Wi-Fi driver supports `AP` mode directly, turning `wlan0` into a hotspot with IPv4 NAT masquerading.
- **Bluetooth Audio (`btqcomsmd` + BlueZ + PulseAudio):** Runs over WCNSS SMD (`hci0`) and routes wireless headphones through PulseAudio A2DP/HFP modules.

---

## 3. Worked Example

### Reserved Memory Map Arithmetic (Catching an Overflow Before Booting!)

Different devices ship co-processor firmware of different sizes. On one `MSM8917` board, upstream Linux's generic `msm8917.dtsi` reserved only **17 MiB** (`0x1100000`) for `adsp_mem`, while the vendor's actual `adsp.mdt` required **24 MiB** (`0x1800000`)!

Now check the total pool arithmetic inside the default `alloc-ranges` window (`0x86800000`, size `0x8000000` = **128 MiB**):

| Region | Size (Hex) | Size (MiB) | Placement |
| :--- | :--- | :--- | :--- |
| `mpss_mem` (LTE Modem) | `0x5a00000` | `90 MiB` | `0x86800000..0x8c1fffff` |
| `adsp_mem` (Audio DSP) | `0x1800000` | `24 MiB` | inside `128 MiB` pool |
| `wcnss_mem` (Wi-Fi/BT) | `0x0700000` | `7 MiB` | inside `128 MiB` pool |
| `gps_mem` (GNSS) | `0x0200000` | `2 MiB` | inside `128 MiB` pool |
| `mba_mem` (Modem Boot Auth) | `0x0100000` | `1 MiB` | inside `128 MiB` pool |
| **Subtotal inside pool** | — | **`124 MiB`** | Fits inside `128 MiB` (`4 MiB` spare) |
| `venus_mem` (Video Codec) | `0x0400000` | `4 MiB` | Moved to `0x8e800000..0x8fffffff` |

If `venus_mem` stayed in the first pool (or if `adsp_mem` were left at `17 MiB`), either `adsp` PIL would fail with `-ENOMEM` or the dynamic allocator would run out of space! You will check this exact arithmetic programmatically in [Lab 02](../../labs/lab-02-memory-map-and-dsi-validator/README.md).

---

## 4. Common Traps & Counterintuitive Behavior

| Trap | What It Looks Like | What Actually Happens | How to Avoid It |
| :--- | :--- | :--- | :--- |
| **Guessing firmware partition numbers (`p1`/`p2`)** | `Direct firmware load for adsp.mdt failed with error -2` (`ENOENT`) | Vendor partition numbers vary wildly (`modem` may be `p42` and `apnhlos` `p43`) | Resolve partitions by `PARTNAME` (`/sys/block/.../uevent` or `/dev/disk/by-partlabel/`), never hardcoded numbers |
| **Mounting `modem`/`apnhlos` read-write** | Risk of corrupting signed factory FAT32 firmware partitions | One unclean shutdown can corrupt the FAT table | Always mount factory firmware partitions **read-only (`-o ro`)** and symlink into `/usr/lib/firmware/` |
| **Copying `modem.mdt` from a different phone model** | TrustZone rejects the firmware with an authentication error | Firmware signatures are bound to the OEM's fused root key in the SoC | Always use the board's own factory firmware from its `modem` and `apnhlos` partitions |
| **Forgetting `WCNSS_qcom_wlan_nv.bin`** | `wcnss` boots cleanly, yet Wi-Fi fails calibration or refuses to scan | `wcn36xx` needs *both* the signed co-processor binary (`wcnss.mdt/b*`) AND the board RF calibration NV file | Archive `wlan/prima/WCNSS_qcom_wlan_nv.bin` from stock `system/etc/firmware/` before wiping Android |

---

> **[Hardware / Hobbyist Track]**
> On a running Linux ARM64 board (or your own Linux laptop), you can inspect live firmware and co-processor status read-only with `cat /sys/class/remoteproc/remoteproc*/state`, `cat /proc/asound/cards`, and `iw list`. To test GNSS/GPS (`mmcli -m 0 --location-enable-gps-raw --location-enable-gps-nmea`) or read the full reserved-memory carveout table (`mpss_mem`, `adsp_mem`, `wcnss_mem`, `gps_mem`, `venus_mem`), see **Section 1** of [reference/hardware-blueprint.md](../../reference/hardware-blueprint.md) and **Section 3** of [reference/hardware-api-cookbook.md](../../reference/hardware-api-cookbook.md).

---

> **[Grad / Honors Extension]**
> **Cellular Modem EFS Virtualization (`rmtfs`) & Dual-SIM NV Quirks**
> Unlike Wi-Fi, the cellular modem (`MPSS`) has no direct eMMC driver of its own—it stores its NV settings, IMEI, and carrier profiles in an **Embedded File System (EFS)** stored on the host's `modemst1`, `modemst2`, and `fsg` partitions. Under Linux, a userspace daemon called **`rmtfs`** (Remote Filesystem Service) listens over `QRTR` and serves raw block reads/writes to the modem. Running `rmtfs -r` (read-only mode) protects factory NV partitions during early testing, *but* any runtime QMI preference change (such as switching a dual-SIM slot from `cs-only` to `cs-ps` LTE data via `QMI_NAS_SET_SYSTEM_SELECTION_PREFERENCE`) reverts back to NV defaults whenever the modem restarts until persisted or re-applied at boot.

---

## Next Steps

1. Test your understanding with [check-yourself.md](./check-yourself.md).
2. Continue to [Module 07: Safe GPT Repartitioning & Standalone Linux OS Install](../07-storage-and-linux-os/lesson.md).

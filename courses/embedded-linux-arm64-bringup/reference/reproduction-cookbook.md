# Hardware Reproduction Cookbook — Mainline Linux on an ARM64 `MSM8917` Device

> **Purpose:** End-to-end, step-by-step field manual for hobbyists and embedded engineers reproducing a mainline ARM64 Linux bring-up on a real Qualcomm `MSM8917` smartphone (or adapting this exact workflow to another `MSM89xx` device).
> **Safety Warning:** Never skip Phase A. Never modify partitions `p1`–`p44` (bootloaders, EFS/IMEI, modem calibration). Always test new kernels with `fastboot boot` (RAM-only) before writing to flash.

---

## Phase A: Mandatory Safety Backups & Hardware Verification (Read-Only!)

Before flashing anything, unlock the bootloader, flash a Linux recovery image (such as TWRP) onto `recovery` (`mmcblk0p24`), boot into recovery over `adb shell`, and pull verified backups onto your PC:

### 1. Verify 64-Bit TrustZone Support (`ELF64`)
```sh
# Check byte 4 (01=32-bit, 02=64-bit) and bytes 18-19 (28 00=ARM32, b7 00=AArch64)
dd if=/dev/block/mmcblk0p5 bs=64 count=1 2>/dev/null | hexdump -C   # aboot (expect ELF32)
dd if=/dev/block/mmcblk0p7 bs=64 count=1 2>/dev/null | hexdump -C   # tz    (MUST be ELF64!)
dd if=/dev/block/mmcblk0p8 bs=64 count=1 2>/dev/null | hexdump -C   # hyp   (usually all 00)
```
**Stop if `tz` is not `ELF64` (`02` at byte 4, `b7 00` at bytes 18–19)** — a 32-bit TrustZone cannot boot an `aarch64` kernel.

### 2. Back Up GPT & Irreplaceable Factory Partitions
```sh
# Save primary GPT sectors and full sgdisk backup
dd if=/dev/block/mmcblk0 of=/tmp/gpt-primary.bin bs=512 count=34
sgdisk --backup=/tmp/gpt-sgdisk-original.bin /dev/block/mmcblk0
sgdisk -p /dev/block/mmcblk0 > /tmp/gpt-layout.txt

# Back up unique identity & radio calibration partitions (SHA-256 verify on your PC!)
for p in efs modemst1 modemst2 fsg fsc persist boot recovery; do
  dd if=/dev/block/by-name/$p of=/tmp/$p.img bs=1M
done
```

### 3. Archive Proprietary Firmware Blobs Before Touching Android `system`
```sh
# Mount factory partitions READ-ONLY and copy blobs to your host backup folder (NEVER commit to Git!)
mkdir -p /tmp/mnt_modem /tmp/mnt_apnhlos /tmp/mnt_sys
mount -t vfat -o ro /dev/block/by-name/modem   /tmp/mnt_modem    # adsp.*, modem.*, mba.mbn
mount -t vfat -o ro /dev/block/by-name/apnhlos /tmp/mnt_apnhlos  # wcnss.*, venus.*
mount -o ro         /dev/block/by-name/system  /tmp/mnt_sys      # CRITICAL: a300_*.fw & WCNSS_qcom_wlan_nv.bin!
```

---

## Phase B: Build & Install Secondary Bootloader (`lk2nd`) on `boot`

Keep TWRP permanently on `recovery` (`p24`) as your unbreakable rescue shell, and install `lk2nd` on `boot` (`p23`):

```bash
# Build lk2nd with the 32-bit ARM cross-compiler (aboot runs in 32-bit mode!)
make -C lk2nd TOOLCHAIN_PREFIX=arm-linux-gnueabi- lk2nd-msm8952 -j$(nproc)
```

After flashing `lk2nd.img` to `boot` (`p23`) from recovery and rebooting into `lk2nd` Fastboot, verify board detection over USB:
```bash
fastboot getvar lk2nd:compatible   # Should match your board compatible string
fastboot getvar lk2nd:panel        # Records exact display panel string from aboot
fastboot getvar lk2nd:bootloader   # Records vendor bootloader version string
```
*(Safety reminder: Never run `fastboot oem ramoops` on 1.5 GiB `MSM8917` boards; use Linux Device Tree `ramoops@86000000` instead.)*

---

## Phase C: Cross-Compile Mainline Linux (`arm64`) Out-of-Tree

```bash
mkdir -p linux-out
# Copy base msm89x7 config -> linux-out/.config, merge your board's config fragment
make -C linux O=../linux-out ARCH=arm64 CROSS_COMPILE=aarch64-linux-gnu- olddefconfig
make -C linux O=../linux-out ARCH=arm64 CROSS_COMPILE=aarch64-linux-gnu- -j$(nproc) \
    Image.gz modules qcom/msm8917-your-board.dtb
```

---

## Phase D: Non-Destructive RAM-Only USB Shell Test (`fastboot boot`)

### 1. Minimal USB RNDIS `/init` Inside a ~3.7 MiB Alpine Initramfs
```sh
#!/bin/sh
mount -t proc proc /proc
mount -t sysfs sysfs /sys
mount -t devtmpfs devtmpfs /dev
mount -t configfs configfs /sys/kernel/config

G=/sys/kernel/config/usb_gadget/g1
mkdir -p "$G/strings/0x409" "$G/configs/c.1/strings/0x409" "$G/functions/rndis.usb0"
echo 0x18d1 > "$G/idVendor"
echo 0xd001 > "$G/idProduct"
echo "02:00:00:00:00:01" > "$G/functions/rndis.usb0/host_addr"
echo "02:00:00:00:00:02" > "$G/functions/rndis.usb0/dev_addr"
ln -s "$G/functions/rndis.usb0" "$G/configs/c.1/"
echo "$(ls /sys/class/udc | head -n 1)" > "$G/UDC"

ip addr add 192.0.2.1/24 dev usb0
ip link set usb0 up
(while true; do nc -l -p 2323 -e /bin/sh; done) &
exec /bin/sh
```

### 2. Pack with Safe ARM64 Offsets & RAM-Boot
```bash
cat linux-out/arch/arm64/boot/Image.gz \
    linux-out/arch/arm64/boot/dts/qcom/msm8917-your-board.dtb > Image.gz-dtb

mkbootimg \
  --kernel Image.gz-dtb \
  --ramdisk initramfs-usb.cpio.gz \
  --base 0x80000000 \
  --kernel_offset  0x00080000 \
  --tags_offset    0x02200000 \
  --ramdisk_offset 0x02400000 \
  --pagesize 2048 \
  --cmdline "console=tty0 fbcon=nodefer loglevel=7" \
  -o boot-test.img

# Boots strictly in RAM (~1 second) — zero flash writes!
fastboot boot boot-test.img
```

Set your host USB interface to `192.0.2.2/24`, connect via `nc 192.0.2.1 2323`, and verify live telemetry:
```sh
dmesg | grep -E "Machine model|ramoops|mmc0|drm|remoteproc|i2c"
evtest /dev/input/event*                      # Verify touch coordinates & keys
cat /sys/class/power_supply/*-battery/uevent  # Verify voltage & discharging current
```

---

## Phase E: Safe GPT Merge, Standalone Linux Install & Quick Recovery

1. **Verify contiguity first** (just like Lab 01!): prove `p45`–`p48` occupy one unbroken sector span strictly after `p44`.
2. **Delete ONLY `p45`–`p48`**, create `p45` (`pmOS_boot`, `256 MiB`, `ext2`) and `p46` (`pmOS_root`, remaining space, `ext4`), and verify with `sgdisk -v /dev/mmcblk0` that `p1`–`p44` are byte-for-byte unchanged.
3. **Install OS + Custom Kernel:**
   - Place `Image.gz` → `/boot/vmlinuz`, board `.dtb` → `/boot/dtbs/qcom/`, stripped `.ko` modules → `/usr/lib/modules/<ver>/`, and backed-up GPU/Wi-Fi NV firmware → `/usr/lib/firmware/`.
   - Create `/boot/extlinux/extlinux.conf`:
     ```text
     LABEL linux-mainline
         LINUX /vmlinuz
         FDT /dtbs/qcom/msm8917-your-board.dtb
         APPEND root=/dev/mmcblk0p46 rw rootwait console=tty0
     ```
   - Mount `modem` and `apnhlos` **read-only (`-o ro`)** by `PARTNAME` in a boot hook and symlink their firmware into `/usr/lib/firmware/`.
   - Update `/etc/fstab` with the new UUIDs from `blkid`.

### 30-Second Recovery Plan (If a Kernel Update Fails)
- **Option 1 (Fastboot RAM boot):** Hold Volume Down on power-on to stop in `lk2nd` Fastboot, then run `fastboot boot last-known-good.img`.
- **Option 2 (TWRP rescue):** Hold Recovery button combo → `adb shell` → mount `/dev/block/mmcblk0p45` → restore `/boot/vmlinuz` or `extlinux.conf` without touching `/` (`p46`).

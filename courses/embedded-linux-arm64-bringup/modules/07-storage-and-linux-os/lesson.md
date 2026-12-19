# Module 07: Safe GPT Repartitioning & Standalone Linux OS Installation

> **Prerequisites:** [Module 06: Heterogeneous SoCs & Radio Subsystems](../06-heterogeneous-socs-and-radios/lesson.md)
> **Estimated Reading Time:** 30–35 minutes
> **Paired Lab:** [Lab 01: Boot-Chain ELF & Safe GPT Partition Inspector](../../labs/lab-01-elf-and-gpt-inspector/README.md)
> **Reference Blueprint:** [Reproduction Cookbook (Phase E)](../../reference/reproduction-cookbook.md)

---

## 1. The Problem & Stakes (Why This Exists)

Up to Module 06, we booted Linux into RAM over a USB cable without touching internal flash. To turn the board into a real, standalone Linux computer that boots automatically when you press Power, we need to install a full Linux root filesystem onto internal eMMC storage.

Here is the catch: stock Android splits its `14.37 GiB` user area across four separate partitions (`system`, `cache`, `hidden`, `userdata`), wasting ~3.6 GiB on empty Android partitions. Worse, putting a fake "nested" MBR partition table inside `userdata` is fragile and wastes space. How do we reclaim all `14.37 GiB` cleanly into native Linux `/boot` and `/` partitions with **zero risk** to the 44 sacred bootloader/modem partitions?

---

## 2. Core Mental Model & Causal Chain

### Clean Native GPT Layout for `lk2nd`

Remember how `lk2nd` finds Linux on normal power-on: it scans every eMMC partition `>= 16 MiB`, tries mounting it as **`ext2`**, and looks for **`/extlinux/extlinux.conf`**.

Because `p45`–`p48` occupy one contiguous sector block right after `p44`, we replace *only* those four partitions with two clean Linux GPT partitions:

```mermaid
flowchart LR
    subgraph BEFORE["Before: Stock Android GPT (48 partitions)"]
        direction LR
        B1["p1..p44 (312 MiB)<br/>SACRED<br/>8192..638975"] --- B2["p45 system<br/>3352 MiB"] --- B3["p46 cache<br/>200 MiB"] --- B4["p47 hidden<br/>60 MiB"] --- B5["p48 userdata<br/>11104 MiB"]
    end
    subgraph AFTER["After: Standalone Linux GPT (46 partitions)"]
        direction LR
        A1["p1..p44 (312 MiB)<br/>100% UNTOUCHED<br/>8192..638975"] --- A2["p45 pmOS_boot (ext2)<br/>256 MiB<br/>638976..1163263"] --- A3["p46 pmOS_root (ext4)<br/>14.12 GiB<br/>1163264..30777303"]
    end
    BEFORE -->|"Delete p45-p48 ONLY<br/>Verify with sgdisk -v"| AFTER
```

### Why `ext2` for `/boot` (`p45`) and `ext4` for `/` (`p46`)?

- **`ext2` on `/boot` (`p45`):** `lk2nd`'s tiny bare-metal filesystem reader implements simple `ext2` cleanly without needing `ext4` journal replay or 64-bit metadata checksums.
- **`ext4` on `/` (`p46`):** Once Linux boots, it mounts the `14.12 GiB` root filesystem with full `ext4` journaling (`defaults,noatime`), protecting against power-loss corruption while minimizing unnecessary flash writes (`noatime` stops updating file access timestamps on every read).

### Why ZRAM Matters on a 1.5 GiB Device

A modern graphical Wayland mobile desktop (like postmarketOS Phosh) plus a web browser can briefly spike above `1.5 GiB` of RAM.
- Putting a **swap file on eMMC flash** is slow *and* wears out the soldered flash chip's limited write cycles.
- **ZRAM** (`zstd`-compressed swap *inside RAM*) compresses idle memory pages ~3:1 in microseconds with zero flash wear, letting a 1.5 GiB phone run smoothly without hitting the Out-of-Memory (OOM) killer.

---

## 3. Worked Example

### Tracing the Complete Standalone Boot Sequence

When you unplug the USB cable and press Power, five cleanly layered pieces hand off control:

1. **Bootloader handoff:** Stock `aboot` → `lk2nd` (`p23`) → mounts `p45` (`ext2`) → reads `/extlinux/extlinux.conf`:
   ```text
   LABEL postmarketOS
       LINUX /vmlinuz
       FDT /dtbs/qcom/msm8917-example-board.dtb
       APPEND root=/dev/mmcblk0p46 rw rootwait console=tty0
   ```
   Notice there is **no `INITRD` line!** Because the eMMC controller (`sdhci-msm`) and `ext4` filesystem drivers are built into the kernel (`=y`), Linux mounts `/dev/mmcblk0p46` directly without needing an initramfs.
2. **Kernel & display:** TrustZone switches the CPUs to 64-bit `AArch64`; Linux boots, brings up the DRM panel + Adreno GPU, and mounts `/` and `/boot` (via `/etc/fstab` UUIDs).
3. **Boot hook (`05-firmware.start`):** An OpenRC local startup script mounts factory `modem` (`p42`) and `apnhlos` (`p43`) **read-only**, symlinks firmware blobs into `/usr/lib/firmware/`, starts `adsp`, `wcnss`, and `mpss`, and keeps USB networking available as a fallback.
4. **Device permissions (`udev`):** A 1-line `udev` rule gives the `video` group write permission to `/sys/class/backlight/*/brightness` so the non-root desktop user can drag the brightness slider.
5. **Userspace desktop & services:** Wayland compositor (`phoc`), mobile shell (`phosh`), PipeWire/PulseAudio, NetworkManager, ModemManager, and `zram-init` come online automatically.

---

## 4. Common Traps & Counterintuitive Behavior

| Trap | What It Looks Like | What Actually Happens | How to Avoid It |
| :--- | :--- | :--- | :--- |
| **Formatting `/boot` (`p45`) as `ext4` with default features** | `lk2nd` skips `p45` and drops straight into Fastboot | `lk2nd`'s tiny `ext2` driver rejects newer `ext4` feature flags (`metadata_csum`, `64bit`) | Always format `/boot` (`p45`) as clean `ext2` (`mkfs.ext2 -L pmOS_boot`) |
| **Forgetting `rootwait` in `extlinux.conf`** | Kernel panic: *VFS: Unable to mount root fs on unknown-block(179,46)* | eMMC probe finishes asynchronously ~0.5 s after kernel start; without `rootwait`, Linux tries to mount `/` before `mmcblk0` exists | Always pass `rootwait` on the kernel command line |
| **Mismatched UUIDs in `/etc/fstab`** | System drops into emergency shell or fails to mount `/boot` | Reformatting `p45`/`p46` generates fresh random UUIDs | Run `blkid` after `mkfs` and update `/etc/fstab` before rebooting |
| **Overwriting custom `/boot/vmlinuz` via distro package manager** | After an OS upgrade, phone stops booting or loses custom drivers | Generic distro packages (`linux-postmarketos-*` / `mkinitfs`) overwrite `/boot/vmlinuz` with a generic kernel | Pin/exclude generic kernel packages when running a custom bring-up kernel |

---

> **[Hardware / Hobbyist Track]**
> On any Linux PC or Raspberry Pi, inspect active ZRAM compression live with `zramctl` (or `swapon --show`) and check partition UUIDs safely with `blkid`. When repartitioning real ARM64 eMMC flash to install standalone Linux, follow the exact `sgdisk -v`, `extlinux.conf`, and 30-second Fastboot/TWRP recovery checklist in **Phase E** of [reference/reproduction-cookbook.md](../../reference/reproduction-cookbook.md).

---

> **[Grad / Honors Extension]**
> **Server Mode & Hardware Battery-Charge Limiting (`80%` Hysteresis)**
> Repurposed Linux smartphones make low-power (~1–2 W) home servers and rootless container hosts (e.g., Podman). However, keeping a lithium-ion battery pinned at `100%` (`4.35 V`) 24/7 accelerates electrolyte degradation and battery swelling. By wiring the charger driver's hardware charge-pause control (`/sys/class/power_supply/sm5703-charger/charge_control_limit`, which puts the PMIC into `CHARGING_OFF` while still powering `VSYS` from USB!) to a simple hysteresis daemon (pause charging at `>= 80%`, resume charging at `<= 75%`), the phone runs indefinitely from wall power while keeping the cell safely in its middle voltage band.

---

## Next Steps

1. Test your understanding with [check-yourself.md](./check-yourself.md).
2. Continue to [Module 08: End-to-End Bring-Up Workflow & Engineering Trade-Offs](../08-bringup-workflow-and-upstreaming/lesson.md).

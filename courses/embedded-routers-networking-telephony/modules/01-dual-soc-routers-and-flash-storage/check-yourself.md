# Check Yourself — Module 01

Answer each question in your own words before opening the answer.

---

### Question 1
Why does OpenWrt combine a read-only `SquashFS` partition with a writable `JFFS2` partition using `OverlayFS` instead of putting the whole OS on one writable partition?

<details>
<summary>Show answer</summary>

`SquashFS` compresses the base operating system tightly so it fits inside a tiny 16 MB flash chip, and keeping it read-only prevents accidental corruption (a factory reset simply wipes the tiny overlay). `OverlayFS` lets the system *appear* fully writable by storing only modified files in the small `JFFS2` overlay.

</details>

---

### Question 2
If a router uses a USB stick for `extroot`, what happens if the USB stick is unplugged during a reboot and a daemon writes unbounded logs to `/srv/log`?

<details>
<summary>Show answer</summary>

OpenWrt falls back to the tiny 3.6 MB internal `JFFS2` overlay. Unbounded logs written to `/srv/log` will quickly fill those 3.6 MB to 100%, causing configuration writes and system updates to fail until space is freed. Persistent logs must always have a strict size cap (e.g., 1 MiB).

</details>

---

### Question 3
Why can turning off an unused vendor diagnostic daemon (`engpc`) inside a USB-attached cellular modem break LTE internet and SMS on the router?

<details>
<summary>Show answer</summary>

The modem's early USB gadget script reads `engpc`'s config to decide which serial interfaces to advertise. Removing `ttyUSB1` and `ttyUSB2` from the USB descriptor causes the router's kernel to renumber the remaining ports (`ttyUSB3` and `ttyUSB4` shift down to `ttyUSB1` and `ttyUSB2`), so daemons configured for `ttyUSB3`/`ttyUSB4` open the wrong device or fail.

</details>

---

### Question 4
Explain in plain English why compiling a 32-bit ARM C program with modern `_TIME_BITS=64` causes `ioctl()` calls on a Linux 4.4 kernel to fail with `ENOTTY`.

<details>
<summary>Show answer</summary>

Linux packs `sizeof(struct ...)` directly into the 32-bit `ioctl` command number. Switching `time_t` from 32 bits to 64 bits enlarges structs containing `struct timespec`, which changes the computed `ioctl` number. The older Linux 4.4 kernel only recognizes the 32-bit-sized command number, so it rejects the unknown number with `ENOTTY`.

</details>

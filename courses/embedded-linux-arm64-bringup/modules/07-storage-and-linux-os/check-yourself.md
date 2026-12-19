# Check Yourself — Module 07

Answer these questions in your own words **before** opening the reference answers.

---

### Question 1 (Core Intuition)
Why is **ZRAM** (`zstd` compressed swap in RAM) much better than putting a traditional swap file on internal eMMC flash for a 1.5 GiB embedded Linux device?

<details>
<summary>Show Reference Answer</summary>

Internal eMMC flash has slow random write latency and a finite number of program/erase cycles—heavy swapping wears out the soldered flash chip permanently. ZRAM compresses cold memory pages in RAM (~3:1 with `zstd`) at RAM speeds with zero flash wear, extending effective memory capacity safely.

</details>

---

### Question 2 (Boundary / Trap Check)
Notice that our `/extlinux/extlinux.conf` has **no `INITRD` line**, yet Linux mounts `/dev/mmcblk0p46` directly. What two conditions must be true in the kernel `.config` and command line for direct root mounting without an initramfs to succeed?

<details>
<summary>Show Reference Answer</summary>

1. The storage controller (`sdhci-msm` / MMC block driver) and root filesystem (`ext4`) must be compiled **built-in (`=y`)**, not as loadable modules (`=m`), since `/lib/modules/` lives inside the root filesystem that hasn't been mounted yet.
2. The kernel command line must include **`rootwait`** so Linux waits for the asynchronous eMMC bus scan to finish registering `/dev/mmcblk0p46` before attempting to mount it.

</details>

---

### Question 3 `[Grad / Honors Extension]`
If a bad kernel update on `p45` (`/boot`) ever prevents the phone from booting into Linux, how can you recover the system in under a minute without losing any user data on `p46` (`/`)?

<details>
<summary>Show Reference Answer</summary>

Because **TWRP** sits untouched on `recovery` (`p24`) and **`lk2nd`** sits on `boot` (`p23`): either hold Volume Down to enter `lk2nd` Fastboot and RAM-boot a known-good kernel (`fastboot boot good.img`), or hold the recovery button combo to boot TWRP, mount `/dev/block/mmcblk0p45`, and restore `/boot/vmlinuz` and `/boot/extlinux/extlinux.conf`—leaving `p46` completely untouched.

</details>

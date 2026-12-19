# Check Yourself — Module 02

Answer these questions in your own words **before** opening the reference answers.

---

### Question 1 (Core Intuition)
Why must `lk2nd` be compiled with a **32-bit** ARM cross-compiler (`arm-linux-gnueabi-`) even though our entire goal is to boot a **64-bit** (`aarch64`) Linux kernel?

<details>
<summary>Show Reference Answer</summary>

Because the vendor's signed bootloader (`aboot`) runs in 32-bit ARM mode and jumps directly into `lk2nd` in 32-bit mode. `lk2nd` must execute valid 32-bit instructions first so it can initialize Fastboot, load our 64-bit kernel into RAM, and invoke TrustZone's `EL3` Secure Monitor Call to switch the CPU into 64-bit mode right when jumping to Linux.

</details>

---

### Question 2 (Boundary / Trap Check)
What is the practical difference between `fastboot boot test.img` and `fastboot flash boot test.img`? Which one should you use when testing a brand-new kernel?

<details>
<summary>Show Reference Answer</summary>

`fastboot boot test.img` transfers the image into volatile **RAM** and runs it once—if the kernel crashes or hangs, holding Power reboots cleanly back into `lk2nd` with zero flash wear. `fastboot flash boot test.img` permanently overwrites the `boot` partition on eMMC flash. Always use `fastboot boot` for experimental kernels.

</details>

---

### Question 3 `[Grad / Honors Extension]`
Why does placing `lk2nd` on `boot` (`p23`) and TWRP on `recovery` (`p24`) avoid both the persistent `boot-recovery` loop and accidental soft-bricks during Linux bring-up?

<details>
<summary>Show Reference Answer</summary>

1. Triggering recovery mode sets a vendor flag (`boot-recovery`) in `misc`/`param`; TWRP knows how to clear that flag on boot whereas `lk2nd` does not, so keeping TWRP in `recovery` prevents endless recovery loops.
2. Keeping TWRP on `recovery` guarantees an independent, working Linux rescue environment with ADB and partition tools even if you misconfigure `/boot/extlinux/extlinux.conf` or damage the Linux root filesystem.

</details>

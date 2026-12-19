# Check Yourself — Module 01

Answer these questions in your own words **before** opening the reference answers. If you cannot explain *why* an answer is true, revisit that section of [lesson.md](./lesson.md).

---

### Question 1 (Core Intuition)
Why can Linux automatically discover a USB mouse or PCIe graphics card on a desktop PC, yet fail to discover a soldered touchscreen or battery fuel gauge on an ARM smartphone?

<details>
<summary>Show Reference Answer</summary>

Desktop buses like USB and PCIe have built-in enumeration protocols: the OS asks the bus *"who is plugged in?"* and every device replies with standard vendor/product IDs and resource requirements (or UEFI/ACPI lists them). On an ARM SoC, most peripherals are soldered onto simple wires like I2C, SPI, or GPIOs that have no standard discovery protocol—you wouldn't even know which voltage rail to turn on or which GPIO pin is the interrupt wire without a **Device Tree (`.dts`)** describing the board.

</details>

---

### Question 2 (Boundary / Trap Check)
Suppose you inspect a phone with 64-bit Cortex-A53 CPU cores and find `aboot` is `ELF32` (`0x01`, `0x0028`) and `tz` is also `ELF32` (`0x01`, `0x0028`). Can this phone boot a 64-bit `aarch64` Linux kernel using `lk2nd`? Why or why not?

<details>
<summary>Show Reference Answer</summary>

**No.** On ARMv8, a 32-bit bootloader running at `EL1` cannot switch itself into 64-bit mode; only TrustZone running at `EL3` can change `EL1`'s execution width. If TrustZone (`tz`) itself is 32-bit (`ELF32`), it cannot perform the 32-bit-to-64-bit `EL1` handoff (`scm_elexec_call`), so booting a 64-bit `aarch64` kernel will fail/crash immediately.

</details>

---

### Question 3 (Partition Safety Check)
Why is checking partition *numbers* (`p45` through `p48`) not enough before merging partitions into a single Linux partition? What must you check instead?

<details>
<summary>Show Reference Answer</summary>

GPT partition numbers do not have to match physical disk order. A critical partition like `modem` (`p42`) could physically sit in the middle of the sector range between `p45` and `p48`. You must inspect the exact **start and end sector numbers** of every partition to prove that the target partitions form one contiguous block with no sacred partitions inside or overlapping that range.

</details>

---

### Question 4 `[Grad / Honors Extension]`
On a phone where `tz` is `ELF64` and `hyp` (`p8`) is completely empty (all zeros), Linux boots cleanly in 64-bit mode yet prints `kvm: HYP mode not available` in `dmesg`. Explain the exact Exception Level transition that causes this message and whether it prevents normal Linux operation.

<details>
<summary>Show Reference Answer</summary>

Because `hyp` is empty, TrustZone (`EL3`) transitions directly from `EL3` to `EL1` (`EL1h`, AArch64) when jumping into Linux, skipping `EL2` (Hypervisor mode). Normal Linux kernels, drivers, and containers run entirely in `EL1`/`EL0` and work normally without `EL2`; only hardware-accelerated virtual machines (KVM), which require Linux to install a hypervisor stub at `EL2`, are unavailable.

</details>

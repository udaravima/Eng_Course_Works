# Check Yourself — Module 03

Answer these questions in your own words **before** opening the reference answers.

---

### Question 1 (Core Intuition)
What is the difference between compiling a Linux kernel driver as `=y` (built-in) versus `=m` (loadable module)? Why can setting USB or clock drivers to `=m` silently break an early RAM-only initramfs boot?

<details>
<summary>Show Reference Answer</summary>

`=y` links the driver directly into the kernel `Image` binary so it is available at time `0.000s`. `=m` builds a separate `.ko` file that userspace must load from `/lib/modules/`. A minimal bring-up initramfs usually has no `/lib/modules/` directory, so any driver marked `=m` will never load—leaving USB networking or clocks completely dead.

</details>

---

### Question 2 (Boundary / Trap Check)
Suppose your compressed `Image.gz` is 10 MiB, your uncompressed `Image` is 24 MiB, `--base` is `0x80000000`, `--kernel_offset` is `0x00080000`, and `--tags_offset` is `0x01000000` (16 MiB). Why will the boot fail even though `10 MiB < 16 MiB`?

<details>
<summary>Show Reference Answer</summary>

The bootloader decompresses `Image.gz` in RAM before jumping into Linux. The 24 MiB uncompressed kernel spans `0x80080000` to `0x81880000`, which completely overwrites the Device Tree placed at `0x81000000` (`+16 MiB`). You must compute offsets against the **uncompressed** kernel size (e.g., placing `--tags_offset` at `+34 MiB`, `0x02200000`).

</details>

---

### Question 3 `[Grad / Honors Extension]`
At `0.396s` in `dmesg`, Linux prints `clk: Disabling unused clocks` and the bootloader splash screen freezes into a solid purple screen. Why does Linux do this automatically, and what is the clean long-term fix (as opposed to passing `clk_ignore_unused`)?

<details>
<summary>Show Reference Answer</summary>

Linux's clock framework tracks reference counts (`prepare_count` / `enable_count`) for every hardware clock. At late init (`late_initcall_sync`), any clock left enabled by the bootloader with a Linux reference count of `0` is gated off to save battery power. While `clk_ignore_unused` is a temporary diagnostic flag, the real fix is enabling the DRM display controller, MIPI-DSI host/PHY, and panel driver so Linux properly claims and manages the display clocks and power domains.

</details>

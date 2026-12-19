# Lab 01: Embedded ABI & Flash Partition Inspector

> **Linked Module:** [Module 01: Dual-SoC Routers, Flash Storage & Cross-Compilation](../../modules/01-dual-soc-routers-and-flash-storage/lesson.md)
> **Estimated Time:** 45–60 minutes
> **Tools:** Python 3 (`3.9+`)

## Goal
Build a small Python pre-flight auditor that catches three real embedded Linux deployment bugs before they ever touch hardware:
1. **32-bit vs. 64-bit `time_t` `ioctl` ABI mismatch** (`_IOWR` command-number encoding on Linux 4.4).
2. **MTD SPI NOR flash partition safety** (overlapping address ranges and erase-block alignment).
3. **Dynamic ALSA card lookup by identity** (`"saudiolte"` instead of hardcoded `card2`).

---

## Step-by-Step Instructions

1. Open `starter/inspector.py` and read the three `TODO` functions:
   - `encode_iowr(ioc_type, nr, struct_size)` and `check_kernel44_abi(userspace_size, kernel_size)`
   - `validate_mtd_layout(partitions, erase_size)`
   - `find_alsa_card_by_id(card_id_map, target_id)`
2. Run the starter tests first so you can see the expected failures:
   ```bash
   python3 starter/test_lab01.py
   ```
3. Implement each function in `starter/inspector.py` until all tests pass.

### Observable Checkpoint
When your implementation is complete, running `python3 starter/test_lab01.py` prints:
```text
......
----------------------------------------------------------------------
Ran 6 tests in 0.001s

OK
```

### Common Failure Messages
- `AssertionError: ioctl mismatch`: Check Linux `_IOWR` bit positions — `dir=3` at bits `30..31`, `size` at bits `16..29`, `type` at bits `8..15`, `nr` at bits `0..7`.
- `Overlap not detected`: Remember to sort partitions by `offset` (ignoring parent container partitions like `"firmware"` only if marked `is_container: true`) and check `prev_end > curr_start`.

---

## Tinker & Explore
1. On a Linux laptop, run `cat /proc/asound/card*/id` and pass your own machine's card map into `find_alsa_card_by_id()`.
2. Try changing `struct_size` by just 4 bytes in `encode_iowr()` and print the hex value — notice how bits `16..29` change immediately, explaining why the kernel returns `ENOTTY` instead of corrupting memory.
3. Add a custom check to `validate_mtd_layout()` that warns if `"factory"` (Wi-Fi calibration) is marked writable!

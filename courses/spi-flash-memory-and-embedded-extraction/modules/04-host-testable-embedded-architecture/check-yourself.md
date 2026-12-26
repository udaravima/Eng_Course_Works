# Module 04: Check Yourself

Answer each question before expanding the answer.

---

### Question 1
How does `nand_seq.cpp` run the exact same read-path logic on both an ESP32 and a laptop unit test without `#ifdef ESP32` scattered inside its functions?

<details>
<summary>Show Answer</summary>

It uses **dependency injection via a callback struct (`nand_bus_t`)** containing `xfer(...)` and `wait_ready(...)` function pointers plus an opaque `ctx` pointer. On the ESP32, `xfer` issues real SPI transactions; in host unit tests, `xfer` drives an in-memory simulator (`sim_nand.h`).
</details>

---

### Question 2
When quad reads fail to agree on a page, why does `nand_seq_read_verified()` **not** re-issue `PAGE READ (13h)` before falling back to single (x1) mode?

<details>
<summary>Show Answer</summary>

`PAGE READ (13h)` already loaded the page from the flash array into the chip's internal cache register (on the correct plane). Only the high-speed 4-wire cache read (`6Bh`) was noisy. Re-reading that same cache over the single-wire `0Bh` command avoids an unnecessary array read and recovers the page cleanly.
</details>

---

### Question 3
Why does the fallback logic permanently switch `s->quad = false` after 3 fallback pages instead of keeping quad enabled for every page?

<details>
<summary>Show Answer</summary>

If 3 pages already needed fallback in one session, the wiring or chip setup is likely unable to sustain reliable quad reads. Disabling quad for the rest of the session avoids paying the retry timeout cost on every remaining page (potentially 130,000+ pages!) while still keeping the dump intact. The next dump session starts fresh and can try quad again.
</details>

---

### Question 4
Which pins must you **never** use for an external SPI flash chip on an ESP32-S3, and why?

<details>
<summary>Show Answer</summary>

Never use **`GPIO26–37`** (the SoC's own internal flash/PSRAM bus, `SPI0`/`SPI1`), strapping pins (`0`, `3`, `45`, `46`), USB pins (`19`, `20`), or UART0 (`43`, `44`). Using `SPI2_HOST` (FSPI IOMUX pins `9–14`) avoids all conflicts.
</details>

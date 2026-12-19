# Check Yourself — Module 09

Answer these questions in your own words **before** opening the reference answers.

---

### Question 1 (Core Intuition)
Why was enabling `msm_csid0`'s built-in hardware **Test Pattern Generator (TPG)** the fastest first diagnostic step when facing `VFE sof timeout`? Which blocks did it prove working, and which blocks did it isolate as suspect?

<details>
<summary>Show Reference Answer</summary>

`CSID TPG` injects valid synthetic frames right into the middle of the 6-stage pipeline (`CSID -> ISPIF -> VFE -> /dev/video0`), bypassing the external image sensor and `CSIPHY`. Capturing frames instantly from TPG proved that **CSID, ISPIF, VFE, clocks, power domains, and IOMMU DMA all worked 100%**, cutting the search space in half and isolating the bug strictly to the sensor driver (`hi846`) or `CSIPHY`.

</details>

---

### Question 2 (Boundary / Trap Check)
Compare the battery fuel gauge bug from Module 05 (negative current `-441000` confused with `-errno`) with the `hi846.c` bug in Module 09 (`pm_runtime_get_if_in_use()` returning `+1` leaked through `set_ctrl()`). What single C kernel API rule prevents both bugs?

<details>
<summary>Show Reference Answer</summary>

**Strictly follow Linux's `0`-on-success / negative-`-errno`-on-error contract:** never leave a non-zero status code (whether negative physical data or a positive reference-count flag like `+1`) inside a `ret` variable returned to callers that expect `0` on success. Pass physical values via explicit output pointers (`int *out`) and explicitly normalize helper return codes (`ret = 0;`) immediately after checking them.

</details>

---

### Question 3 (Bandwidth Calculation Check)
A camera mode outputs `3264 × 2448` RAW10 (`10 bits/pixel`) with line length `LLP = 3800` and frame length `FLL = 2526` at `30 fps`. Why does 4-lane MIPI-CSI2 need a **`360 MHz`** link frequency rather than `720 MHz`?

<details>
<summary>Show Reference Answer</summary>

Total pixel rate is $3800 \times 2526 \times 30 \approx 288\text{ Mpix/s}$, which at `10 bits/pixel` is `2,880 Mbps` total, or **`720 Mbps` per lane** across 4 lanes. Because MIPI-CSI2 is **DDR (Double Data Rate)**—transmitting 1 bit on the rising clock edge and 1 bit on the falling edge—the clock frequency is half the per-lane bit rate: $720 / 2 = \mathbf{360\text{ MHz}}$.

</details>

---

### Question 4 `[Grad / Honors Extension]`
Even when the VCM autofocus lens driver (`dw9768` at `0x0c`) probes cleanly and moves the lens via `v4l2-ctl --set-ctrl focus_absolute=500`, why does GNOME Camera still not autofocus automatically on a phone using `libcamera`'s `simple` pipeline + `softisp`?

<details>
<summary>Show Reference Answer</summary>

The kernel only moves the voice-coil motor to whatever numeric position (`0..1023`) userspace commands—it does not analyze image sharpness. Automatic focus requires a closed-loop **Contrast-Detection Autofocus (CDAF)** algorithm in the userspace ISP/IPA (sweeping lens positions while computing edge-sharpness metrics from frames). `libcamera`'s `softisp` IPA implements AE/AWB/debayering, but does not yet run CDAF automatically on the `simple` pipeline.

</details>

# Check Yourself — Module 05

Answer each question in your own words before opening the answer.

---

### Question 1
How many bytes are in one 20 ms narrowband telephony frame (`8000 Hz`, `S16_LE`, mono), and why does `modemaudio` send two frames per 40 ms ALSA capture period?

<details>
<summary>Show answer</summary>

At 8,000 samples/second, 20 ms is `160` samples. At 2 bytes per sample (`S16_LE`), that is `320` bytes per frame. The modem's ALSA hardware period is 40 ms (`320` samples), which is exactly `2 × 160` samples—so each capture period splits cleanly into two 20 ms AudioSocket frames.

</details>

---

### Question 2
Why did hardcoding ALSA card index `2` cause silent calls after modem reboots, and how do we fix it?

<details>
<summary>Show answer</summary>

Two modem audio drivers (`saudiolte` and `saudiovoip`) race at boot and swap between `card2` and `card3`. Scanning `/proc/asound/card0..7/id` for the exact string `"saudiolte"` resolves the right card reliably on every boot.

</details>

---

### Question 3
Why must `pcm_stop()` run *before* resetting mixer routes, and why do we pause 10 ms between mixer control writes?

<details>
<summary>Show answer</summary>

Stopping the PCM streams first lets the DSP drain active audio cleanly while routes are still open. Pausing 10 ms between mixer writes prevents overflowing the 4-slot `sblock 5-10` control ring (`-61`/`-62`), which otherwise leaks `sblock 5-12` descriptors and wedges playback until a modem reboot.

</details>

---

### Question 4
What happens in the playback ring buffer if the router's clock ticks slightly faster than the modem's clock?

<details>
<summary>Show answer</summary>

Queued samples slowly grow until they cross the high watermark (`QHIGH = 160 ms`), at which point `modemaudio` trims the oldest samples down to `QLOW = 80 ms`. This absorbs the drift while keeping conversational latency strictly bounded.

</details>

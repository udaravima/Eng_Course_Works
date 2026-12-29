# Check Yourself — Module 01: Boot Chains, A/B Flash Layouts & Factory Calibration Preservation

Answer each question in your own words before clicking to reveal the explanation.

---

### Question 1: Why You Cannot Treat `mtd0` Like a Normal Partition
Why is overwriting `mtd0` (`bootloader`, 256 KiB) much riskier during early board bring-up than testing a kernel in RAM or writing to one of the two OS banks (`image0` / `linux`)?

<details>
<summary><strong>Reveal Answer</strong></summary>

`mtd0` holds **Block A** (the board-specific DDR3 RAM training code) and **Block B** (`bootbase`, including the serial recovery loader and A/B fallback selector). Before `mtd0` runs, external 512 MB DDR3 RAM is not even initialized. If you flash a broken or misconfigured bootloader into `mtd0`, the SoC cannot initialize RAM or reach any serial/network recovery prompt — requiring physical SPI-NAND chip desoldering or clip reflashing. By contrast, RAM-boot touches zero flash bytes, and dual A/B OS banks keep a working fallback OS in the untouched bank.
</details>

---

### Question 2: The `0xFF` Calibration Slot Trap
Your partition carver extracts `extfs/WIFI_2GCAL.bin` (`580` bytes) and `extfs/WIFI_5GCAL.bin` (`1,604` bytes) with zero I/O errors. Why is checking `os.path.getsize(...) > 0` **not** enough to conclude that Wi-Fi calibration is safely backed up?

<details>
<summary><strong>Reveal Answer</strong></summary>

Erased NAND/NOR flash bytes default to **`0xFF`**, not `0x00`, and a fixed-size directory table in `extfs` can pre-allocate `580`-byte and `1,604`-byte slots without ever writing radio data into them. If every byte in `WIFI_2GCAL.bin` and `WIFI_5GCAL.bin` is `0xFF` (and the stored CRC-32 does not match), the real radio calibration lives elsewhere — typically inside the PCIe Wi-Fi silicon's on-chip **eFuse** or a live runtime partition — and must be dumped from a live OS shell before erasing the vendor firmware.
</details>

---

### Question 3: Sentinel Checking on Erased Flash
Suppose an `extfs` directory table stores up to 16 entries, and active entries have `valid = 1`. Why did a parser written with `if valid not in (0, 1): break` work by luck on `0xFF`-padded flash, whereas `if valid != 0:` produced a bogus 5th file named `\xff\xff\xff.bin` — and why is `if valid != 1: break` better than both?

<details>
<summary><strong>Reveal Answer</strong></summary>

- `if valid != 0:` fails immediately on erased flash because unwritten bytes are `0xFF` (`255 != 0`), so the parser treats empty `0xFF` slots as active files!
- `if valid not in (0, 1): break` still mishandles a zeroed/invalidated slot (`valid == 0`), treating a deleted or uninitialized zero slot as an active file!
- `if valid != 1: break` (paired with bounds checking `offset + length <= half_size`) accepts **only** explicitly active entries (`valid == 1`).
</details>

---

### Question 4: Safe Manifest Redaction & `KV` Field Widths
A `SECURITY` blob contains records formatted as `KV` + `2-digit type` + `2-digit key_len` + `4-digit val_len` + `key` + `value`. What happens if your parser accidentally reads bytes `2..6` as a 4-digit `key_len` on `KV01080012EXT_BOOT_PWDs3cr3tP@ssw0`?

<details>
<summary><strong>Reveal Answer</strong></summary>

Reading `"0108"` as `key_len` makes the parser think the key name is **108 bytes long** instead of **8 bytes** (`"08"`, after type `"01"`). It slices right across `"EXT_BOOT_PWD"` **and** `"s3cr3tP@ssw0"` (plus subsequent records) and writes raw secret values into `"kv_keys"` inside `manifest.json`! Always parse exact field widths (`type=buf[2:4]`, `klen=int(buf[4:6])`, `vlen=int(buf[6:10])`), discard `value`, and enforce a strict regex (`^[A-Z0-9_]{1,32}$`) on any key name written to a manifest.
</details>

---

### Question 5: OpenWrt Hardware Triage
On an `EN7528` fiber gateway with `MT29F2G01` SPI-NAND, an `MT7530` 4-port Gigabit switch, `MT7603E` + `MT7663` PCIe Wi-Fi, a `UX3320S0` GPON laser transceiver (`mtd7_bosa`), and a Lantiq `DXS` phone port, which features work on mainline OpenWrt and why must you still preserve `mtd7_bosa`?

<details>
<summary><strong>Reveal Answer</strong></summary>

- **Works on mainline OpenWrt (as an Ethernet + Wi-Fi router):** The 4-core `EN7528` CPU/SMP/USB/SPI-NAND (`airoha-snfi`), the `MT7530` 4-port Gigabit switch (reassigning one LAN port as Ethernet WAN via DSA), SoC Ethernet (`econet-eth`), and both MediaTek Wi-Fi radios (`kmod-mt76`).
- **Dropped on mainline OpenWrt:** The GPON fiber MAC (`xpon.ko` + `UX3320S0`) and Lantiq `DXS` telephone port, because both rely on closed binary kernel modules built only for vendor Linux `3.18`.
- **Why still preserve `mtd7_bosa`:** `mtd7_bosa` holds per-unit optical laser bias/modulation calibration (`0xaa55` magic). Keeping `mtd7_bosa` untouched (and archived offline) guarantees you can always restore stock firmware and use the fiber port again later.
</details>

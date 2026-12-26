# Module 02: On-Die ECC, Bad Blocks & Vendor Profiles

> **Prerequisites:** [Module 01 — Flash Memory Organization & SPI Buses](../01-flash-memory-and-spi-buses/lesson.md)  
> **Next:** [Module 03 — Wire Protocols, Integrity & Dump Repair](../03-wire-protocols-integrity-and-repair/lesson.md)  
> **Companion Lab:** [Lab 03 — Profile-Driven Bad-Block Detection & OOB Stripper](../../labs/lab-03-ecc-stripper-and-profile-bbm/README.md)

---

## 1. Why This Matters (Concrete Stakes)

Suppose you wire up two different 3.3 V SPI NAND chips to the exact same dumper:
1. A **Micron `MT29F2G01ABAGD`** (2 Gbit, 8-bit ECC)
2. A **Dosilicon `DS35Q1GA`** (1 Gbit, 4-bit ECC)

If your firmware hardcodes Micron's register layout, three silent bugs hit the Dosilicon chip at once:
1. **Quad mode fails to turn on** — Micron needs *no* Quad-Enable (`QE`) bit, whereas Dosilicon requires setting bit `0` in register `B0h`.
2. **ECC status messages lie** — A harmless corrected read (`0x50`) gets decoded using Micron's 3-bit field and prints `"7–8 bits corrected, refresh urgently!"` instead of Dosilicon's 2-bit `"corrected"`.
3. **Bad blocks slip past your stripper** — Micron uses a **1-byte** factory bad-block marker; Dosilicon uses a **2-byte** marker. Checking only 1 byte can miss a bad block whose second byte was cleared.

This module explains **on-die ECC**, **factory bad-block markers**, and why real firmware stores vendor differences as **flat data profiles** instead of `if/else` code.

---

## 2. How It Works (Mental Model & Causal Chain)

### A. On-Die ECC: Why Default OFF (Raw) Is Lossless

**ECC (Error-Correcting Code)** is extra parity math stored alongside your data in the spare area. When a flash cell loses a bit of charge over time (a "bit flip"), the ECC engine detects and fixes it automatically.

Many modern SPI NAND chips include **on-die ECC** — an ECC engine built right inside the flash chip itself. It usually **powers up ENABLED**.

So should a firmware dumper leave ECC **ON** or turn it **OFF**?

| Setting | What the Chip Returns | Reversible? | Best For |
| :--- | :--- | :--- | :--- |
| **ECC OFF (raw)** *(default)* | Exact literal stored bits in main **plus** raw ECC parity bytes in spare | **Yes** — you can run ECC math offline later or majority-vote multiple raw dumps | Archiving, forensics, multi-dump repair, checking factory bad-block markers |
| **ECC ON (corrected)** | Chip's engine repairs bit flips before sending bytes, and reports status in `C0h` | **No** — raw parity is destroyed/modified, and uncorrectable pages can be silently mis-corrected | Quickly extracting a clean, mountable image when you also log `ECCS` status bits |

```text
ECC OFF (raw):       Stored bits + Parity  -->  [Unmodified]  --> Lossless archive!
ECC ON  (corrected): Stored bits + Parity  -->  [On-die math] --> Repaired data (check ECCS!)
```

**Important Trap:** If you dump with ECC **ON** and do *not* read the chip's status register (`C0h`), an **uncorrectable page** passes through looking like normal data! A WiFi CRC32 cannot catch it because the chip sent already-corrupted bytes *before* the ESP32 ever computed the CRC. Always read and record the **ECCS** status field when ECC is enabled.

---

### B. Factory Bad-Block Markers (BBM) & OOB Stripping

Manufacturing perfect NAND arrays with billions of tiny cells is impossible. Factories test every chip before shipping and mark worn/defective blocks using a **bad-block marker (BBM)** — normally writing a non-`0xFF` value (like `0x00`) into the spare area of specific pages in that block.

> **Why `0xFF` means "good":** Freshly erased NAND flash cells all read back as `1`s (`0xFF`). Marking a block bad only requires flipping bits from `1` → `0`.

Where does the marker live? **It depends on the vendor!**
- **Micron `MT29F2G01`:** `offset = 0`, `length = 1 byte`, `good = 0xFF`, checked on `[first]` page.
- **Dosilicon `DS35Q1GA`:** `offset = 0`, `length = 2 bytes`, `good = 0xFF`, checked on `[first]` page.
- **Other chips:** May mark the `first`, `second`, or **`last`** page of a block!

Because a marker on the **last page** condemns the **entire block**, an OOB stripper (`ecc_stripper.py`) must read a whole block into memory first, inspect all marker pages, and only then decide whether to write the main area or replace the entire block with `0xFF` padding so later filesystem offsets stay aligned.

> **Keep ECC OFF when trusting bad-block markers:** Factory markers live in the spare area right next to ECC metadata. Reading with ECC ON can alter or hide them, so only treat bad-block lists from ECC-ON dumps as a hint.

---

### C. Data-Driven Vendor Profiles (No More Hardcoded Branches)

Instead of scattering `if (chip == DOSILICON)` across the C firmware, we use a **three-layer YAML database** on the PC and flatten it at build time into **one fixed 128-byte C struct**:

```text
db/families/spi-nand.yml       (shared opcodes: 13h, 0Bh, 6Bh, 0Fh, 1Fh)
        │
        ▼
db/profiles/micron.yml         (ECC scheme, QE bit, OOB layout, BBM rule)
db/profiles/dosilicon.yml
        │
        ▼
db/chips/MT29F2G01ABAGD.yml    (JEDEC ID, page/spare/block geometry, planes, VCC)
db/chips/DS35Q1GA.yml
        │
        ▼   [tools/chipdb.py  +  tools/gen_profiles.py at build time]
active_profile_t (exact 128-byte flat C struct, guarded by static_assert)
```

Notice the key idea: **the microcontroller never parses YAML or merges layers.** The host PC resolves everything once and hands the device a tiny, flat, fixed-size `active_profile_t` table. Every field — opcodes, feature register addresses, `ecc_en_bit`, `ecc_shift`, `ecc_mask`, a 16-entry `ecc_map[16]` lookup table, `qe_addr`, `qe_bit`, and `bbm_off/len/good/pages` — is pure data.

---

## 3. Worked Example (Micron vs. Dosilicon Status Decoding)

Suppose both chips return status register `C0h = 0x50` (`0101_0000` in binary) after a page read with ECC enabled:

| Field | Micron (`MT29F2G01`, `micron3`) | Dosilicon (`DS35Q1GA`, `generic2`) |
| :--- | :--- | :--- |
| Config reg `B0h` QE bit | **None** (`qe_addr = 0x00`) | **Bit 0** (`qe_addr = 0xB0`, `qe_bit = 0x01`) |
| ECC status shift / mask | `shift = 4`, `mask = 0x07` (3 bits: `SR[6:4]`) | `shift = 4`, `mask = 0x03` (2 bits: `SR[5:4]`) |
| Extract field from `0x50` | `(0x50 >> 4) & 0x07 = 5` | `(0x50 >> 4) & 0x03 = 1` |
| `ecc_map[value]` meaning | `NAND_ECC_CORRECTED_REFRESH` *(7–8 bits corrected — refresh soon!)* | `NAND_ECC_CORRECTED` *(normal corrected read)* |
| BBM rule | `1 byte` at `spare[0]`, `good = 0xFF`, `[first]` | `2 bytes` at `spare[0..1]`, `good = 0xFF`, `[first]` |

One tiny lookup formula works for **every** chip without changing a single line of C driver code:
```c
uint8_t field = (status >> profile.ecc_shift) & profile.ecc_mask;
nand_ecc_sev_t sev = (nand_ecc_sev_t)profile.ecc_map[field];
```

---

## 4. Common Traps & Deep Dives

- **Trap 1: Checking only `first` page when a chip marks `last` page.** If you stream-write pages to disk one by one as you read them, you've already written pages `0..62` before discovering page `63` says the block is bad! Always buffer or inspect the full block.
- **Trap 2: C/Python struct drift.** When Python packs a 128-byte binary profile and C reads it, one extra padding byte ruins every field after it. Guard the C struct with `static_assert(sizeof(active_profile_t) == 128)` and `offsetof(...)` checks, plus golden-blob tests.
- **Trap 3: Dropping bad blocks instead of padding them.** If you delete bad blocks instead of writing `0xFF` padding, every filesystem offset after the bad block shifts backward and breaks partition alignment.

> **[Hardware / Hobbyist Track]**  
> You can check the exact YAML profiles in `db/profiles/micron.yml` and `db/profiles/dosilicon.yml`. Adding a brand-new SPI NAND chip only requires creating a ~10-line YAML file under `db/chips/<PART>.yml` using the JEDEC ID printed in your serial monitor (`0x9F`). See [reference/reproduction-cookbook.md](../../reference/reproduction-cookbook.md).

> **[Grad / Honors Extension]**  
> **One Flat Schema Across Multiple Memory Families (Schema v2):**  
> The 128-byte `active_profile_t` reserves offset `77` for `family` (`0 = SPI NAND`, `1 = SPI NOR`, `2 = I2C EEPROM`, `3 = SPI EEPROM`).  
> - On **SPI NOR**, `page_size` is repurposed as the read frame (`4096 B`), `spare_size = 0`, NAND-only fields are zeroed, and offsets `118..122` carry `addr_bytes`, `addr4_mode`, `dummy_x1`, `dummy_x4`, and JESD216 `qer`.  
> - On **Serial EEPROMs**, `id_n_bytes = 0` and offsets `123..124` (`dev_addr_bits`, `dev_addr_shift`) encode where upper address bits travel inside the I2C device address (e.g., `24C04..16`, `24CM01/02`) or bit 3 of the SPI opcode (`25xx040`).  
> Because every field is **naturally aligned**, no compiler-specific `__attribute__((packed))` is needed — reducing undefined behavior across architectures.

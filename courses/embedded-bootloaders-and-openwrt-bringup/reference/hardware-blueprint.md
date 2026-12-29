# Reference Blueprint — EN7528 SoC, SPI-NAND Layout, `extfs` Schema & Bootloader Registers

> **Purpose:** Complete, sanitized low-level hardware and firmware reference tables for an EcoNet/Airoha `EN7528` (`MIPS 1004Kc` little-endian) GPON/Wi-Fi residential gateway board. All public silicon registers, partition offsets, disassembly addresses, and wire framing formulas are preserved; all per-unit serials, MAC addresses, credentials, and private network addresses are replaced with RFC/placeholder values.

---

## 1. System & Silicon Overview

| Block | Part / Architecture | Key Parameters |
| :--- | :--- | :--- |
| **Main SoC** | EcoNet / Airoha `EN7528` (`TC3162` heritage) | 4-core `MIPS 1004Kc` SMP @ `900 MHz`, `32 KiB` I-cache + `32 KiB` D-cache (4-way, `32 B` line), `256 KiB` L2 (8-way), **little-endian (`mipsel`, `MIPS32r2`)** |
| **DRAM** | External DDR3-900 | `512 MiB` physical (`~422 MiB` Linux usable; trained by `mtd0` Block A `7528DRAMC V1.8`) |
| **Primary Flash** | Micron `MT29F2G01` SPI-NAND (`mfr=0x2c, dev=0x24`) | `256 MiB` (`0x10000000` B stripped), `2048 + 128 B` pages, `128 KiB` (`0x20000`) erase blocks, 2-plane, SPI clock `40 MHz`, EcoNet BMT pool `163` blocks |
| **LAN Switch** | Integrated `MT7530`-class 4-port GbE switch | 4× `1000BASE-T` ports (`port 1..4`) fed by SoC Frame Engine / QDMA (`econet,en7528-eth`) |
| **2.4 GHz Radio** | MediaTek `MT7603E` (`PCIe RC0`, `0000:01:00.0`) | `2×2` `802.11b/g/n` (`20/40 MHz`), BAR0 `0x20000000–0x200fffff` → mainline `mt7603e` |
| **5 GHz Radio** | MediaTek `MT7663` (`PCIe RC1`, `0000:02:00.0`) | `2×2` `802.11ac` (`ChipID=0x7663`, `HWVer=0x8b10`, `FWVer=0x8a01`), BAR0 `0x20100000–0x20204fff` → mainline `mt7615e`/`mt7663e` |
| **USB Host** | `EN7528` xHCI (`0x1fb90000`, IRQ `10`) | USB 3.0 / USB 2.0 host controller (`port0`, `port1`) |
| **Optical / VoIP** | On-die xPON MAC + `UX3320S0` BOSA; Lantiq `DXS` | Closed vendor Linux `3.18` kernel modules (`xpon.ko`, `bosa_ux3320.ko`, `drv_dxs.ko`) — dropped on mainline OpenWrt |

---

## 2. Complete 13-Partition SPI-NAND Flash Map (`256 MiB` Stripped)

| MTD | Partition Name | Byte Offset | Size (Hex / Human) | Format / Role | Preservation Policy |
| :-: | :--- | :---: | :---: | :--- | :--- |
| `0` | `bootloader` | `0x00000000` | `0x00040000` (`256 KiB`) | Block A (`0x00000`: DDR3 init) + Block B (`0x10000`: `bootbase` @ `0x80000000`) + `bootram.img` | **Carve & never overwrite** during bring-up |
| `1` | `romfile` | `0x00040000` | `0x00040000` (`256 KiB`) | Legacy config slot (`0xFF` on reference board) | Carve & preserve |
| `2` | `image0` | `0x00080000` | `0x02980000` (`41.5 MiB`) | OS Bank A (`tclinux`, `HDR2` container: LZMA kernel + SquashFS rootfs) | Keep 100% untouched as golden fallback OS |
| `3` | `linux` | `0x02a00000` | `0x02980000` (`41.5 MiB`) | OS Bank B (`tclinux_slave`, `HDR2`: LZMA kernel + encrypted/locked rootfs) | Target bank for Stage-2 OpenWrt recovery loader *after* RAM-boot succeeds |
| `4` | `config` | `0x05380000` | `0x00800000` (`8 MiB`) | UBI volume (`configs`, overlays `/configs`) | Optional archive |
| `5` | `log` | `0x05b80000` | `0x00c00000` (`12 MiB`) | UBI volume (`logs`) | Expendable |
| `6` | `extfs` | `0x06780000` | `0x00600000` (`6 MiB`) | Redundant factory vault: Primary @ `+0x000000` (`3 MiB`), Backup @ `+0x300000` (`3 MiB`) | **Mandatory offline backup** |
| `7` | `bosa` | `0x06d80000` | `0x00040000` (`256 KiB`) | `UX3320S0` optical laser calibration (`0xaa55` header magic) | **Mandatory offline backup** (needed to restore fiber later) |
| `8` | `flag` | `0x06dc0000` | `0x00040000` (`256 KiB`) | Dual-bank boot selection flags & image counters | **Mandatory offline backup** (`flag == flagback`) |
| `9` | `flagback` | `0x06e00000` | `0x00040000` (`256 KiB`) | Mirror of `mtd8` `flag` | **Mandatory offline backup** |
| `10` | `ri` | `0x06e40000` | `0x00040000` (`256 KiB`) | Factory `RepositoryInfo` (serial, base MACs, HW rev, operator ID) | **Mandatory offline backup** (scrub from Git!) |
| `11` | `riback` | `0x06e80000` | `0x00040000` (`256 KiB`) | Mirror of `mtd10` `ri` | **Mandatory offline backup** |
| `12` | `data` | `0x06ec0000` | `0x06e00000` (`110 MiB`) | UBI user data volume (`datas`; top `~20.4 MiB` reserved for `163`-block BMT pool) | Expendable (do **not** overwrite BMT tail!) |

---

## 3. `extfs` Container & `SECURITY` `KV` Binary Schema

- **Mirror geometry:** `mtd6` (`6 MiB`) splits into two identical `3 MiB` (`0x300000`) halves (`erasesize = 0x20000`). Healthy flash satisfies `extfs[0:0x300000] == extfs[0x300000:0x600000]`.
- **Directory entries:** Fixed-stride table at the start of each `3 MiB` half:
  - `valid == 1` marks an active slot (`0xFF` or `0x00` marks unused/end-of-table — always test `valid == 1`, never `valid != 0`).
  - Typical slots on `EN7528` boards:
    - `RI` (`+0x060000`, `256 B`) — often `0xFF` when `mtd10`/`mtd11` hold live `ri`.
    - `SECURITY` (`+0x080000`, `8192 B`) — populated `KV` store protected by **inverted IEEE CRC-32** (`(~zlib.crc32(payload)) & 0xFFFFFFFF`).
    - `WIFI_2GCAL` (`+0x0a0000`, `580 B`) & `WIFI_5GCAL` (`+0x0e0000`, `1604 B`) — **warning:** may be `0xFF` (all erased) when calibration resides in PCIe radio `eFuse`!
- **`KV` record grammar inside `SECURITY`:**
  ```text
  Bytes 0..2   : ASCII "KV"
  Bytes 2..4   : 2-digit ASCII decimal/hex type (e.g. "01")
  Bytes 4..6   : 2-digit ASCII decimal key length K (00..99)
  Bytes 6..10  : 4-digit ASCII decimal value length V (0000..9999)
  Bytes 10..10+K     : ASCII key name (e.g. EXT_OPID, EXT_BOOT_PWD, EXT_SHA256_VAR)
  Bytes 10+K..10+K+V : Raw/ASCII secret value (NEVER commit to public Git!)
  ```

---

## 4. UART Header, MMIO Registers & Timer Equations

### 3-Pin UART Header (`J431`, `3.3 V TTL`, `115200 8N1`)
- Routed to `TC3162` `UART0` (`ttyS0`) through **`1 kΩ` SMD series protection resistors** right beside the 3-pin footprint (`middle pin = RX into SoC`).
- **Never connect `VCC`** (`3.3 V` or `5 V`); connect only `GND`, adapter `RX ← board TX`, and adapter `TX → board RX`.

### Memory-Mapped I/O (`KSEG1` Uncached `0xbfb00000`–`0xbfbf02ff`)

| MMIO Address | Register Name | Access & Key Bitfields in Block B |
| :--- | :--- | :--- |
| `0xbfbf0000` | `CR_UART_RBR` / `THR` | Read = Receive Buffer (`RBR`); Write = Transmit Holding (`THR`); `DLL` when `LCR.DLAB=1` |
| `0xbfbf0004` | `CR_UART_IER` / `DLM` | Interrupt Enable (`0x01` enabled at init; `DLM=0x00` when `LCR.DLAB=1`) |
| `0xbfbf0008` | `CR_UART_IIR` / `FCR` | Written `0x0f` at `0x80001c76` → enables **16-byte RX/TX FIFOs** and resets both FIFOs |
| `0xbfbf000c` | `CR_UART_LCR` | `0x80` (`DLAB=1`) during baud setup; `0x03` (`8N1`) during normal operation |
| `0xbfbf0014` | `CR_UART_LSR` | Bit `0` (`0x01`) = `DR` (Data Ready); Bit `5` (`0x20`) = `THRE` (TX Holding Register Empty) |
| `0xbfbf0024` | `CR_UART_MISC` | Live value `0x00000000` at `115200` baud |
| `0xbfbf0028` | `CR_UART_XINCLKDR` | Clock divider: `4` (`div = 10`, `115,200` baud) → write **`1`** (`div = 2`) for exact **`5×` (`576,000` baud, `0.000%` error)**; write `4` to restore `115,200` |
| `0xbfbf002c` | `CR_UART_XYD` | Fractional baud-rate multiplier/divider (`0xea00fde8` = `59904 / 65000` at `hbus = 225 MHz`) |
| `0xbfbf0100` | `CR_TIMER_CTL` | Written `0x00000000` at `0x80000468` right before `jalr 0x80080000` to stop timers |
| `0xbfbf010c` | `CR_TIMER1_LDV` | Timer 1 reload value (`500 × hbus_MHz × 10` = `10 ms` period, set at `0x800071b4`) |
| `0xbfbf0110` | `CR_TIMER1_CVR` | Timer 1 current down-counter value (`read_timer1()` @ `0x80007240`), ticks at `hbus_MHz / 2` MHz |
| `0xbfb00284` | `CR_CHIP_SCU_CLK` | Live value `0x02038400` → Bits `[19:10]` = `225 MHz` (`hbus_MHz`); Bit `28` (`0x10000000`) = TX mute flag |
| `0xbf8e0080` | `GCR_GIC_BASE` | MIPS Coherence Manager GIC base register (live value `0x1f8c0001`: GIC enabled at `0x1f8c0000`) |
| `0xbf8c0300` | `GIC_SH_RMASK0/1` | Shared GIC interrupt mask-clear registers (`0xbf8c0300` & `0xbf8c0304`, write `0xffffffff` to mask all shared IRQs) |
| `0xbf8c8000` | `GIC_VL_CTL` | VPE-Local Control: Bit `0` = `GIC_VX_CTL_EIC`. Block A (`0xbfc00f44`) sets `EIC = 1` (`0x0000001f`) on all 4 VPEs — **must clear bit 0 before booting Linux!** |
| `0xbf8c8080` | `GIC_VL_OTHER` | VPE-Other selector (`0..3`): selects which VPE appears in the `0xbf8cc000` (`GIC_VO_*`) window |
| `0xbf8c8100` | `GIC_VL_EIC_SHADOW_SET[n]` | Per-vector EIC shadow register set (`0xbf8c8100 + 4*n`, `n = 0..63`; mirrored at `0xbf8cc100` for VPE-Other). Zero all 64 entries across VPEs `0..3` before Linux handoff |

### Exact Timeout Equations (`0x80005cbc`)
$$\text{timer\_freq} = \frac{\text{hbus\_MHz}}{2}\text{ ticks}/\mu\text{s}, \qquad \text{target\_ticks}(a_0) = \left(\frac{\text{hbus\_MHz}}{2}\right) \times a_0 \times 10{,}000 \implies T(a_0) = 10\text{ ms} \times a_0$$

- Prompt loop (`0x800003a4`): `11` calls with `a_0 = 1` (`10 ms` each; respond immediately on seeing `"bootloader upgrade"`).
- XMODEM byte read (`0x80005d6e`, `0x80005e0e`) and `flushinput()` (`0x80005d34`): `a_0 = 0x64 = 100` → **`1.00 s`** (`0.99 s` measured `'C'` interval; `+1.01 s` `EOT` `ACK`; `+2.00 s` truncated-packet `NAK`).

---

## 5. Block B Disassembly Map (`mtd0 + 0x10000` → VA `0x80000000`)

| Virtual Address | ISA Mode | Function / Role | Verified Behavior |
| :--- | :---: | :--- | :--- |
| `0x80000000` | `MIPS32` | Exception `nop` sled (`0x80000000..0x8000027c`) | All `0x00000000` (`nop`): any `BEV=0` exception (`0x80000180`) slides down 64 `nop`s directly into `0x80000280` (`_start`) |
| `0x80000280` | `MIPS32` | `_start` | Sets `$gp = 0x80036f50`, `$sp = 0x80038f20`, zeroes `.bss`, jumps to init |
| `0x80000360` | `MIPS32` | `boot_upgrade_prompt` | Prints `'x'`/`'b'` prompt; on `'x'`, calls `0x80005f10(0x80080000, 0)`, checks **only `bgtz $s0`**, masks IRQs/timers, executes **`jalr 0x80080000`** |
| `0x80001c18` | `MIPS16e` | `serial_putc(a0)` | Spins on `LSR & 0x20` (`THRE`), writes `THR` (`0xbfbf0000`) if `!(SCU_284 & 0x10000000)` |
| `0x80001c44` | `MIPS16e` | `serial_getc()` | **Infinite spin** on `LSR & 0x01` (`DR`), then reads & sign-extends `RBR` (`0xbfbf0000`) |
| `0x80001c74` | `MIPS16e` | `serial_init()` | Writes `FCR = 0x0f` (16-byte FIFO + reset), configures `115200 8N1` (`LCR = 0x03`) |
| `0x80001e30` | `MIPS16e` | `serial_tstc()` | Reads `LSR` (discarded), reads `RBR` (**no `DR` check!** — returns stale `fifo[tail]` from `8` wire bytes earlier when empty), returns **`(RBR & 0xff) == 0x5a`** |
| `0x80005bd0` | `MIPS16e` | `ram_copy_cb(buf, n)` | Copies `n` (`128` or `1024`) bytes into `*0x8000e1e0` (starts at `0x80080000`) and advances pointer |
| `0x80005c38` | `MIPS16e` | `crc16_byte(crc, b)` | Standard XMODEM-CRC16 bit loop (polynomial `0x1021`, big-endian) |
| `0x80005cbc` | `MIPS16e` | `uart_getc_timeout(a0)` | Polls `TIMER1_CVR` + `serial_tstc()` for `10 ms × a0`; when `tstc()==1`, calls `serial_getc()` |
| `0x80005d34` | `MIPS16e` | `flushinput()` | Calls `uart_getc_timeout(0x64)` repeatedly until `-1` (`1.00 s` of silence) |
| `0x80005d44` | `MIPS16e` | `xmodemReceive(cb)` | Georges Menie XMODEM-CRC/1K receiver; **note `0x80005d8e` has no `default:` start-byte reject!** |
| `0x80005f10` | `MIPS16e` | `receive_image(dst,0)` | Sets `*0x8000e1e0 = dst` (`0x80080000`), registers UART callbacks, invokes `0x80005d44` |
| `0x800093b0` | `MIPS16e` | `verify_flash_img` | eFUSE + RSA/AES/HMAC checks — **called only for flash images, NEVER by `0x80000360`** |

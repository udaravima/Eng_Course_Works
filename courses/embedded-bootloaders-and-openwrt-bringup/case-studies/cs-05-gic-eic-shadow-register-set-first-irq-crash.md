# Case Study 05: The First-Interrupt Crash — GIC EIC Mode, Dirty Shadow Register Sets & the `%hi()` Trap

> **Domain:** Computer Architecture, Interrupt Controllers (MIPS GIC), OS-Bootloader Handoff Contracts, Assembly Verification
> **Sanitized Context:** First RAM boot of mainline OpenWrt Linux (`6.18.x`) on a 4-core `MIPS 1004Kc` (`EcoNet EN7528`) board via our custom Stage-1 RAM loader (`576,000` baud).

---

## 1. The Symptom

After solving the 8-byte circular UART FIFO wrap and the Harvard L1 cache coherency trap ([CS-04](./cs-04-fifo-wrap-false-rc-hypothesis-and-l1-cache-incoherency.md)), we built a `1.5 KB` MIPS32 Stage-1 loader that boosted UART0 `5×` to `576,000` baud, streamed a `7.18 MiB` mainline OpenWrt `initramfs` kernel into RAM with a verified 32-bit FNV-1a checksum, flushed L1 D/I caches, and jumped to `0x80020000`.

At first, everything looked like a dream:

```text
Uncompressing Linux at load address 81000000
Copy device tree to address  81EB89C0
Now, booting the kernel...
[    0.000000] VPE topology {2,2} total 4
[    0.008527] timer: using 200.000 MHz high precision timer (separate IRQ mode)
[    0.016478] CPU 0 Unable to handle kernel paging request at virtual address 0000205c, epc == 8100d714, ra == 81b0bdfc
```

Sixteen milliseconds into boot — the exact instant `start_kernel()` executed `ei` (Enable Interrupts) for the very first time — the kernel crashed inside its vectored interrupt handler (`except_vec_vi_handler`) and then spiraled into an infinite chain of `Oops[#2]`, `Oops[#3]`, ..., `Oops[#21]`.

---

## 2. The Impossible-Looking Clue in the Crash Dump

Disassembling `vmlinux` around the crashing instruction (`0x8100d714`) showed something that looked physically impossible:

```mips
8100d704: mfc0  $26, $4, 0          # $k0 = CP0.Context (CPU ID in upper bits)
8100d708: lui   $27, 0x81fc         # $k1 = 0x81fc0000
8100d70c: srl   $26, $26, 23        # $k0 = CPU ID * 4 (0..12)
8100d710: addu  $27, $27, $26       # $k1 = 0x81fc0000 + (CPU ID * 4)
8100d714: lw    $8, 0x205c($27)     # <-- CRASH! BadVA = 0x0000205c!
```

And in `Oops[#2]` (`epc = 0x8100d73c`):

```mips
8100d734: lui   $1, 0x81fc          # $1 = 0x81fc0000
8100d738: addu  $1, $1, $2          # $1 = 0x81fc0000 + vector_offset
8100d73c: lw    $2, 0x2310($1)      # <-- CRASH! BadVA = 0x00002311 (then 0x41a02350)!
```

Look closely at the register dump from `Oops[#1]`:
- Right before `0x8100d714`, the interrupt handler was supposed to subtract `0xb8` from `$sp` and copy `$sp` into `$17`.
- **Yet in the register dump, `$sp`, `$17`, `$18`, `$19`, and `$ra` still held `start_kernel()`'s untouched values!**
- And in `Oops[#2]`, the register dump still held `die()`'s untouched registers (`$1 = 0x00000001`, `$2 = 0x00000000`) even though `0x8100d734` had just loaded `0x81fc0000` into `$1`!

### What That Proved Immediately
How can the CPU execute `except_vec_vi_handler` without changing a single register seen by `show_registers()`?

**Shadow Register Sets (SRS)!** Many MIPS32r2 processors include extra hardware banks of all 32 general-purpose registers so an interrupt handler can run in a separate bank ("Shadow Set 1") without saving and restoring normal registers ("Set 0"). If an interrupt switches into a shadow bank and then faults back into a non-shadow exception handler, the fault handler reads **Set 0's** untouched registers while the fault itself happened with a different bank's registers!

---

## 3. Why Our First Fix Didn't Work

Our first hypothesis was that the vendor's early boot ROM (**Block A**) had left `CP0.SRSCtl` (`$12, 2`) or `CP0.SRSMap` (`$12, 3`) dirty because we bypassed the vendor's Stage-2 bootloader.

So we added a clean CP0 reset to Stage-1 right before jumping to Linux:
- `CP0.SRSCtl = 0`
- `CP0.SRSMap = 0` (map all 8 standard vectored interrupts to register set 0)
- `CP0.Cause = 0`, `CP0.Status = ST0_CU0 | ST0_EXL`, and `eret` (to force `CSS <- PSS = 0` and clear `EXL`)

We rebooted — **and got the exact same crash, bit for bit!**

---

## 4. The Real Root Cause: GIC EIC Mode + an Upstream Linux Ordering Quirk

When a fix changes nothing, stop guessing and read both the hardware and the ROM! We did two things:
1. Disassembled the vendor's **Block A** boot ROM where it touches the MIPS Global Interrupt Controller (**GIC** at `0xbf8c0000`).
2. Added a `'C'` diagnostic command to Stage-1 to read the live `CP0` and `GIC` registers right before Linux starts.

### What Block A Did (`0xbfc00f44`)
```mips
bfc00f44: lui   a1, 0xbf8c
bfc00f48: ori   a1, a1, 0x8000     # a1 = 0xbf8c8000 (GIC_VL_CTL, VPE-Local Control)
bfc00f4c: lw    a0, 0(a1)
bfc00f50: ori   a0, a0, 0x1        # Set bit 0: GIC_VX_CTL_EIC = 1 (ENABLE EIC MODE!)
bfc00f54: sw    a0, 0(a1)
```

### What Our Live Stage-1 `'C'` Probe Read Back
```text
[+] CP0: Status=0x10000015 Cause=0xe0000040 Config3=0x2000246c IntCtl=0x5f800000 SRSCtl=0x00000000 SRSMap=0x00000000
[+] GIC: GCR_GIC=0x1f8c0001 VL_CTL=0x0000001f (EIC=1) EIC_SS0=0x00000003 EIC_SS1=0x0000000a
```

Look at that single line of live evidence:
- **`VL_CTL = 0x0000001f`** → bit 0 (`EIC`) is **`1`**!
- **`EIC_SS0 = 0x00000003`**, **`EIC_SS1 = 0x0000000a`** → the GIC's EIC Shadow Register Set table for vector 1 held **`0xa`** (non-zero)!

### The Complete 4-Link Causal Chain
1. **Block A turned on GIC EIC (External Interrupt Controller) mode** (`GIC_VL_CTL.EIC = 1`) on all 4 CPU threads (VPEs `0..3`), which asserts the hardware `SI_EICPresent` line and makes `CP0.Config3.VEIC` read as `1`.
2. **In MIPS32r2 EIC mode, the CPU completely ignores `CP0.SRSMap`!** Instead, the GIC supplies the shadow register set number directly from `GIC_VL_EIC_SHADOW_SET[vec]` (`0xbf8c8100 + 4 * vec`).
3. **Upstream Linux `drivers/irqchip/irq-mips-gic.c` had an initialization ordering quirk:**
   - Because `Config3.VEIC == 1`, Linux took the `if (cpu_has_veic)` branch in `gic_of_init()`.
   - On line 975, it called `set_vi_handler(1, __gic_irq_dispatch)` — which only clears `GIC_VL_EIC_SHADOW_SET[1]` if `board_bind_eic_interrupt` is already set.
   - **Twenty-one lines later (line 996)**, Linux finally set `board_bind_eic_interrupt = &gic_bind_eic_interrupt`!
   - So Linux **never** cleared `GIC_VL_EIC_SHADOW_SET[1]` (still `0xa` from power-on/Block A).
4. **Result:** The instant `start_kernel()` ran `ei`, the first 200 MHz timer interrupt fired on EIC vector 1 with a bogus shadow register bank — corrupting register reads inside `except_vec_vi_handler`.

---

## 5. The Fix (Plus a Classic MIPS Assembler Trap Caught by `objdump`)

In Stage-1 (`stage1_loader.S`), right before jumping to Linux, we loop across all 4 VPEs (`0..3`) using the GIC VPE-Other selector (`GIC_VL_OTHER` at `0xbf8c8080`):

1. Mask all shared GIC interrupts (`0xbf8c0300 = ~0`, `0xbf8c0304 = ~0`).
2. For each `vpe` in `0..3`:
   - Write `GIC_VL_OTHER = vpe` and `sync`.
   - Clear bit 0 (`EIC`) of `GIC_VO_CTL` (`0xbf8cc000 &= ~1`).
   - Mask all local interrupts (`GIC_VO_RMASK` at `0xbf8cc00c = ~0`).
   - Zero all 64 `GIC_VO_EIC_SHADOW_SET[0..63]` entries (`0xbf8cc100..0xbf8cc1fc = 0`).
3. Restore `GIC_VL_OTHER = 0`, `sync`, clear `CP0.SRSCtl`/`SRSMap`/`Cause`/`Status`, and `eret` to force `CSS = 0` before jumping to Linux.

### Bonus Lesson: Always Disassemble Your Own Assembly Before Booting!
On the first compile of that fix, we wrote:
```mips
lui   $t0, %hi(0xbf8c8000)
ori   $t0, $t0, %lo(0xbf8c8000)
```
Before touching the router, we inspected `objdump -d stage1_loader.o` and immediately caught:
```mips
3d8: 3c08bf8d   lui  t0, 0xbf8d    # WRONG! Should be 0xbf8c!
3dc: 35088000   ori  t0, t0, 0x8000
```
**Why?** In MIPS assembly, `%hi(X)` is designed for **signed** `addiu`/`lw`/`sw` offsets (`-32768..+32767`). Because bit 15 of `0x8000` is `1` (negative in 16-bit two's complement!), `%hi(0xbf8c8000)` adds `+1` → `0xbf8d` so that `0xbf8d0000 + (-0x8000) == 0xbf8c8000`. Pairing `%hi()` with **unsigned** `ori` silently produces `0xbf8d8000` — an unmapped address that would have hung the loader!

Replacing it with explicit `lui $t0, 0xbf8c; ori $t0, $t0, 0x8000` and re-verifying `objdump` solved it cleanly. On the very next boot:

```text
[    0.016690] Calibrating delay loop... 597.60 BogoMIPS (lpj=2988032)
[    0.162938] smp: Brought up 1 node, 4 CPUs
...
root@OpenWrt:~# uname -a
Linux OpenWrt 6.18.71 #0 SMP mips GNU/Linux
```

All 4 CPUs, 432 MiB RAM, all 13 read-only SPI-NAND partitions, USB 3.1, and both PCIe Wi-Fi radios booted straight to `root@OpenWrt:~#` on the first try!

---

> **[Grad / Honors Extension] Bootloader-to-OS Handoff Contracts & Multi-Core Hardware State**
>
> Operating systems assume the bootloader hands off a **quiescent, reset-like hardware state**: interrupts masked, DMA engines stopped, caches coherent, and optional hardware accelerators (like EIC mode, shadow register sets, or SMMU/IOMMU translation tables) either disabled or documented in the platform ABI.
>
> When you **bypass a vendor's Stage-2 bootloader** (as we did to skip an authenticated prompt and jump directly from Stage-1 into Linux), you inherit whatever half-configured state **Stage-0 / Block A** left behind. On multi-core/multi-VPE SoCs (`MIPS CPS`, `ARM GICv2/v3`), remember that per-core interrupt controller state (`GIC_VL_*` / `GICR_*`) is banked per CPU thread — cleaning only Core 0 leaves Cores 1–3 with stale EIC or mask bits that detonate later during `smp_init()`. Always audit and sanitize **every** VPE/core bank, and always verify handoff assembly with `objdump -d` before booting.

---

## Key Takeaways

1. **When a register dump contradicts the instructions right before `epc`, suspect banked/shadow registers (or cache incoherency).**
2. **Never assume `CP0.SRSMap` is the only register-bank selector:** in MIPS EIC mode, the external GIC owns shadow-set selection.
3. **Never pair `%hi()` with `ori` in MIPS assembly** — `%hi()` adjusts for *signed* 16-bit offsets (`addiu`/`lw`/`sw`), not unsigned `ori`.
4. **Always add a live register-probe command to your Stage-1 loader** — reading `VL_CTL=0x1f` and `EIC_SS1=0xa` turned hours of guesswork into a 2-minute fix.

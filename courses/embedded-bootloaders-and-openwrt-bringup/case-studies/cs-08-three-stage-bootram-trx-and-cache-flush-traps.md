# Case Study 08 · The `CP0_EPC=81f00000` Mystery: 3-Stage `bootram` TRX, Cache-Flush Sizing & the `.MIPS.abiflags` Trap

## Plain-English Summary

After getting mainline Linux 6.18 running from RAM, our next goal was a **permanent flash boot** from the second OS bank (`mtd3`, `linux`), leaving both the stock bootloader (`mtd0`) and the stock vendor OS (`mtd2`, `image0`) untouched.

Everything looked ready: we unlocked the bootloader's serial port in the `flag` partition (`serial_disable = 0`), formatted the `ubi` rootfs partition, packed a valid 280-byte `HDR2` kernel image with a matching CRC32 checksum, flashed it to `mtd4`, and rebooted.

The bootloader happily printed `enable serial`, selected bank 1 (`0x2a00000`), printed `Uncompressing [LZMA] ... done.`, and then **immediately crashed**:

```text
#######select1  0x2a00000
#######bootram_size 0
#######kernel_size 4194024
#######rootfs_size 0
75xx: 0x0
Uncompressing [LZMA] ...  done.
Undefined Exception happen.CP0_STATUS=10000003
CP0_CAUSE=28
CP0_EPC=81f00000
```

We had hit **two classic bare-metal traps** back-to-back:
1. The vendor's Stage-2 bootloader does **not** jump to the kernel in `kernel_size` — it expects a 3rd-stage **`bootram`** payload at header offset `+0x9c`, decompresses it to `0x81f00000`, flushes `kernel_size * 4` bytes of cache, and jumps straight to `0x81f00000`! Because `bootram_size` was `0`, the bootloader decompressed **zero bytes** and jumped into uninitialized random DRAM!
2. Earlier, when rebuilding our bare-metal MIPS assembly stub with `objcopy -O binary` (without `-j .text`), the linker silently placed 24 bytes of ELF metadata (`.MIPS.abiflags`) at byte `0` of the raw binary — shifting every instruction by 24 bytes and causing an instant reset.

---

## 1. The Symptom & First Clues

Look closely at two numbers in the crash dump:

1. **`CP0_CAUSE = 0x28`:** On MIPS, bits `6..2` hold `ExcCode`. Shifting `0x28 >> 2` gives `ExcCode = 10` (`RI` — **Reserved Instruction**). The CPU tried to execute garbage bytes that are not valid MIPS32 instructions.
2. **`CP0_EPC = 0x81f00000`:** The Exception Program Counter tells us the exact address where the CPU failed — `0x81f00000` (not `0x80002000` or `0x80020000`, where Linux was supposed to load!).
3. **`#######bootram_size 0`:** Right before `Uncompressing [LZMA] ... done.`, the bootloader printed three sizes read straight out of our `HDR2` header: `bootram_size = 0`, `kernel_size = 4194024`, `rootfs_size = 0`.

> **Key debugging habit:** Never guess why a bootloader jumped to an unexpected address (`0x81f00000`). Disassemble the exact string (`#######bootram_size`) inside Stage-2 (`mtd0+0x20000`, linked at `0x83fb0000`) and read the instructions!

---

## 2. Root Cause A · Vendor Stage-2 Uses a 3-Stage `bootram` Loader (`hdr+0x9c`)

Disassembling Stage-2 around `0x83fb96ac..0x83fb9880` revealed the exact memory choreography:

```text
  SPI-NAND Bank 1 (0x02a00000, 4 MiB tclinux_kernel)
  +-------------------+----------------------+-------------------------------+--------------+
  | HDR2 Header       | kernel_size bytes    | bootram_size bytes (LZMA)     | 0xFF pad     |
  | 280 B (0x118)     | (dummy 0x1000 = 4KB) | offset = 280 + ksize + rsize  | -> 4 MiB     |
  +-------------------+----------------------+-------------------------------+--------------+
           |                    |                            |
           | hdr+0x9c           | cache flush size =         | LZMA stream decompressed
           | = bootram_size     | kernel_size * 4 = 16 KiB   | directly into 0x81f00000!
           v                    v                            v
  Stage-2 checks:        Flushes 16 KiB of             DRAM @ 0x81f00000:
  1. Magic == "HDR2"     L1 D/I cache at               [ 512 B MIPS32r2 relocator stub ]
  2. hdr_len >= 280      0x81f00000 (covers            [ OpenWrt vmlinuz.bin + DTB     ]
  3. ~CRC32 (JAMCRC)     our 512 B stub!)                      |
     (NO RSA at boot!)                                         | jalr 0x81f00000
                                                               v
                                                       Stub copies payload -> 0x80020000,
                                                       flushes L1 D/I caches, clears
                                                       SCU_958 + GIC EIC, jumps to Linux!
```

Look at the subtle **second catch** hidden inside that disassembly:
- Stage-2 passes `kernel_size * 4` as the byte count to its cache-flush routine at `0x81f00000`!
- If you set `kernel_size = 0` and put everything in `bootram_size`, Stage-2 decompresses your stub into write-back L1 D-Cache and flushes `0 * 4 = 0` bytes — bringing back the exact same Harvard L1 cache incoherency from [CS-04](./cs-04-fifo-wrap-false-rc-hypothesis-and-l1-cache-incoherency.md)!
- Setting a tiny dummy `kernel_size = 4096` (`0x1000` zero bytes) forces Stage-2 to flush `4096 × 4 = 16,384` bytes (`16 KiB`) at `0x81f00000`, which completely covers our **512-byte** relocator stub so the CPU fetches clean instructions on `jalr 0x81f00000`.

---

## 3. Root Cause B · The `objcopy -O binary` `.MIPS.abiflags` Trap

When compiling bare-metal MIPS assembly (`stage1_loader.S` or `nokia_bootram_stub.S`) with modern GCC (`15.x`) and GNU Binutils (`2.46`):

```bash
# BROKEN: includes .MIPS.abiflags (24 bytes) before .text!
mipsel-linux-musl-objcopy -O binary stub.o stub.bin

# CORRECT: extracts ONLY executable machine code (.text)!
mipsel-linux-musl-objcopy -O binary -j .text stub.o stub.bin
```

Without `-j .text`, `objcopy` sees the `ALLOC` flag on `.MIPS.abiflags` (24 bytes of ABI metadata starting with `00 00 00 00 20 01 ...`), places it at offset `0x00` of the raw flat binary, and shifts `_start` to offset `0x18`. The bootloader jumps to byte `0`, executes metadata as MIPS instructions, and resets silently!

**Permanent verification rule:** Always check the first 4 bytes of every bare-metal `.bin` against `objdump -d` before flashing or uploading (for `nokia_bootram_stub.bin`, offset `0x0` must be `0x3c0881f0` = `lui $t0, 0x81f0`).

---

## 4. Built-In Hardware Safety Net (`flag` Struct + 9-Boot Rollback)

Disassembling Stage-2's `flag` partition (`mtd10`/`mtd11`, 124-byte struct with **no checksum**) also solved two practical problems without ever touching `mtd0`:

| Offset | Field | Meaning |
| :--- | :--- | :--- |
| `+0x00` | `commit` | `1` = bank committed |
| `+0x04` | `current_image` | `0` = Bank A (`image0`, stock OS), `1` = Bank B (`linux`, OpenWrt) |
| `+0x08` / `+0x0c` | `image0_is_valid` / `image1_is_valid` | `1` / `1` |
| `+0x10` | `boot_fail_num` | Stage-2 increments by `+1` on **every** boot; auto-rolls back to the other bank when it reaches `9` |
| `+0x38` | `serial_disable` | `0xffffffff` disables UART via `SCU_284` bits 28–29; **`0x00000000` prints `enable serial` and leaves UART permanently open** |
| `+0x3c` | Signature | ASCII `"Bootbase1.1-..."` (safety magic verified before any write) |

On every clean boot, a tiny `/etc/init.d/nokia-boot-confirm` script (`START=99`) checks the `"Bootbase"` signature and resets `boot_fail_num = 0` and `serial_disable = 0`. If a broken kernel ever fails to reach userspace 9 times in a row, the stock bootloader automatically falls back to untouched Bank A (`image0`).

---

## 5. Laptop-Runnable Verification Drill (Python 3 Standard Library)

Run this self-contained drill on any laptop to build and verify a synthetic 280-byte `HDR2` `bootram` TRX container — checking `JAMCRC`, the LZMA-alone header (`5d 00 00 80 00` + exact 64-bit size), the 4 KiB cache-flush pad, and the 512-byte stub boundary:

```python
import lzma, struct, zlib

HDR_LEN = 280
DUMMY_KSIZE = 4096          # Stage-2 flushes DUMMY_KSIZE * 4 = 16 KiB @ 0x81f00000
PART_SIZE = 64 * 1024       # Small 64 KiB test partition (4 MiB on real board)

# 1. Build synthetic 512 B stub (first word = lui $t0, 0x81f0) + 1 KiB payload
stub = bytearray(512)
struct.pack_into("<I", stub, 0x000, 0x3c0881f0)
payload = b"DEMO_KERNEL_AND_DTB" + b"\x00" * (1024 - 19)
struct.pack_into("<I", stub, 0x1fc, len(payload))
uncomp = bytes(stub) + payload

# 2. Compress with LZMA-alone (-lc3 -lp0 -pb2, 8 MiB dict -> 5d 00 00 80 00)
comp = bytearray(lzma.compress(
    uncomp, format=lzma.FORMAT_ALONE,
    filters=[{"id": lzma.FILTER_LZMA1, "dict_size": 1 << 23, "lc": 3, "lp": 0, "pb": 2}],
))
struct.pack_into("<Q", comp, 5, len(uncomp))

# 3. Assemble body = 4 KiB dummy zeros + LZMA bootram + 0xFF pad
body = (b"\x00" * DUMMY_KSIZE) + bytes(comp) + (b"\xff" * (PART_SIZE - HDR_LEN - DUMMY_KSIZE - len(comp)))
jamcrc = (~zlib.crc32(body)) & 0xffffffff

# 4. Pack 280-byte HDR2 header with bootram_size at +0x9c
hdr = bytearray(HDR_LEN)
hdr[0:4] = b"HDR2"
struct.pack_into("<III", hdr, 0x04, HDR_LEN, PART_SIZE, jamcrc)
struct.pack_into("<III", hdr, 0x50, DUMMY_KSIZE, 0, 0)
struct.pack_into("<I", hdr, 0x7c, 0x80002000)
struct.pack_into("<I", hdr, 0x9c, len(comp))
trx = bytes(hdr) + body

# 5. Simulate Stage-2 verification + decompression
magic, hlen, flen, crc = struct.unpack_from("<4sIII", trx, 0)
ksize, rsize, _ = struct.unpack_from("<III", trx, 0x50)
(bsize,) = struct.unpack_from("<I", trx, 0x9c)
assert magic == b"HDR2" and hlen == 280 and flen == PART_SIZE
assert ((~zlib.crc32(trx[hlen:])) & 0xffffffff) == crc
lz_slice = trx[hlen + ksize + rsize : hlen + ksize + rsize + bsize]
assert lz_slice[:5] == bytes.fromhex("5d00008000")
out = lzma.LZMADecompressor().decompress(lz_slice)
assert out == uncomp and struct.unpack_from("<I", out, 0)[0] == 0x3c0881f0
print(f"PASS: bootram={bsize} B, flush_window={ksize * 4} B, JAMCRC=0x{crc:08x}")
```

> **[Hardware / Hobbyist Track]**
> On the real `EN7528` board, OpenWrt's `Build/nokia-bootram-stub` + `tclinux-trx.sh --bootram` runs this exact pipeline natively during `make` (`lzma-no-dict -lc3 -lp0 -pb2 -d23`), producing both a 4 MiB `tclinux_kernel` TRX and a standard `sysupgrade.bin` tarball that upgrades cleanly over SSH or LuCI.

> **[Grad / Honors Extension]**
> Notice why OpenWrt's default `Build/lzma` (`-lc1 -lp2 -pb2`, producing properties byte `0x6d`) differs from standard LZMA (`-lc3 -lp0 -pb2`, properties byte `0x5d`): `-lc1 -lp2` trades literal context bits for 4-byte aligned MIPS instruction compression density, saving ~3–5% flash space. However, stripped-down vendor Stage-2 LZMA decoders sometimes hard-code or size static probability tables for `lc=3, lp=0, pb=2` (`0x5d`). Always verify the LZMA properties byte (`lz[0]`) and 64-bit uncompressed length (`lz[5:13]`, never `0xffffffffffffffff` streaming mode) against the vendor decompressor before flashing.

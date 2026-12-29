#!/usr/bin/env python3
"""Lab 02 Starter — 0x5a-Gated XMODEM-CRC RAM Uploader & MIPS32 Stub Builder."""

from __future__ import annotations

import struct

from bootloader_sim import ACK, EOT, PREFIX_Z, SOH, BootloaderSim


def build_hello_stub() -> bytes:
    """Assemble a 121-byte, 0x5a-free MIPS32 LE stub @ 0x80080000 that prints over 0xbfbf0000."""
    insns = [
        0x3C08BFBF,  # lui   $t0, 0xbfbf          (UART base 0xbfbf0000)
        0x3C098008,  # lui   $t1, 0x8008
        0x25290040,  # addiu $t1, $t1, 0x40       (msg @ 0x80080040)
        0x912A0000,  # lbu   $t2, 0($t1)          (loop:)
        0x11400008,  # beq   $t2, $zero, +8       (-> halt @ 0x80080034)
        0x00000000,  # nop
        0x8D0B0014,  # lw    $t3, 0x14($t0)       (wait_tx: UART_LSR)
        0x316B0020,  # andi  $t3, $t3, 0x20       (THRE bit 5)
        0x1160FFFD,  # beq   $t3, $zero, -3       (-> wait_tx)
        0x00000000,  # nop
        0xAD0A0000,  # sw    $t2, 0($t0)          (UART_THR)
        0x08020003,  # j     0x8008000c           (-> loop)
        0x25290001,  # addiu $t1, $t1, 1          (delay slot: msg++)
        0x0802000D,  # j     0x80080034           (halt: self-loop)
        0x00000000,  # nop
        0x00000000,  # nop
    ]
    code = b"".join(struct.pack("<I", w) for w in insns)
    msg = b"\r\n*** HELLO FROM UNSIGNED RAM @0x80080000 (EN7528) ***\r\n\x00"
    return code + msg


def crc16_xmodem(data: bytes) -> int:
    """TODO 1: Compute 16-bit XMODEM CRC (init 0x0000, poly 0x1021, big-endian bit shift)."""
    raise NotImplementedError("TODO 1: Implement crc16_xmodem(data)")


def encode_wire_pair(byte_val: int) -> bytes:
    """TODO 2: Prefix `byte_val` with 0x5a ('Z') for Block B's serial_tstc() gate."""
    raise NotImplementedError("TODO 2: Implement encode_wire_pair(byte_val)")


def trigger_xmodem_cleanly(sim: BootloaderSim, max_wait_s: float = 2.0) -> bool:
    """TODO 3: Listen PASSIVELY until `b"bootloader upgrade"` appears, then send ONE `Zx` trigger.

    Steps:
      1. Loop while `sim.now_s < max_wait_s`:
           - Advance `sim.advance(0.05)` and append `sim.read_tx()` to a buffer.
           - Do NOT call `sim.send_rx(...)` before `b"bootloader upgrade"` is in the buffer!
      2. Once `b"bootloader upgrade"` appears, send ONE trigger: `sim.send_rx(encode_wire_pair(ord("x")))`.
      3. Advance `sim.advance(0.02)` and read any new TX bytes; return `True` iff `b"C"` arrived after the prompt.
    """
    raise NotImplementedError("TODO 3: Implement trigger_xmodem_cleanly(sim)")


def upload_single_packet_ram(
    sim: BootloaderSim,
    payload: bytes,
    pair_delay_s: float = 0.020,
) -> bytes:
    """TODO 4: Upload a <=128 B `0x5a`-free payload to 0x80080000 with `pair_delay_s` pacing.

    Steps:
      1. Validate `0 < len(payload) <= 128`, then right-pad `payload` with `b"\\x00"` to 128 bytes.
      2. Build the 133-byte XMODEM packet: `[SOH, 0x01, 0xFE] + chunk_128 + big_endian_crc16`.
      3. Raise `ValueError` if `PREFIX_Z (0x5a)` appears anywhere in the 133-byte packet (Trap 3!).
      4. Send each byte `b` in the 133-byte packet individually as `encode_wire_pair(b)`,
         calling `sim.advance(pair_delay_s)` after each pair so consecutive pairs are >=15ms apart.
      5. Check `sim.read_tx()` contains `ACK (0x06)` (raise RuntimeError if missing).
      6. Advance `pair_delay_s`, send `encode_wire_pair(EOT)`, and advance `1.10` seconds so
         Block B's `1.00s` `flushinput()` completes and jumps to `0x80080000`!
      7. Return `sim.read_tx()` (contains EOT ACK + `received len=0x00000080` + stub output).
    """
    raise NotImplementedError("TODO 4: Implement upload_single_packet_ram(sim, payload, pair_delay_s)")

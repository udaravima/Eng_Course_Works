#!/usr/bin/env python3
"""Lab 02 Reference Solution — 0x5a-Gated XMODEM-CRC RAM Uploader & MIPS32 Stub Builder."""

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
    """Compute 16-bit XMODEM CRC (init 0x0000, poly 0x1021, big-endian bit shift)."""
    crc = 0
    for b in data:
        crc ^= b << 8
        for _ in range(8):
            if crc & 0x8000:
                crc = ((crc << 1) ^ 0x1021) & 0xFFFF
            else:
                crc = (crc << 1) & 0xFFFF
    return crc


def encode_wire_pair(byte_val: int) -> bytes:
    """Prefix `byte_val` with 0x5a ('Z') for Block B's serial_tstc() gate."""
    return bytes([PREFIX_Z, byte_val & 0xFF])


def trigger_xmodem_cleanly(sim: BootloaderSim, max_wait_s: float = 2.0) -> bool:
    """Listen PASSIVELY until `b"bootloader upgrade"` appears, then send ONE `Zx` trigger."""
    seen = bytearray()
    while sim.now_s < max_wait_s:
        sim.advance(0.05)
        chunk = sim.read_tx()
        if chunk:
            seen.extend(chunk)
            if b"bootloader upgrade" in seen:
                # Send exactly ONE 2-byte 'Zx' trigger so RX FIFO stays empty after 'C'!
                sim.send_rx(encode_wire_pair(ord("x")))
                sim.advance(0.02)
                reply = sim.read_tx()
                return b"C" in reply
    return False


def upload_single_packet_ram(
    sim: BootloaderSim,
    payload: bytes,
    pair_delay_s: float = 0.020,
) -> bytes:
    """Upload a <=128 B `0x5a`-free payload to 0x80080000 with `pair_delay_s` pacing."""
    if not (0 < len(payload) <= 128):
        raise ValueError(f"Stage-1 payload must fit in 1..128 bytes (got {len(payload)})")

    chunk = payload.ljust(128, b"\x00")
    crc = crc16_xmodem(chunk)
    pkt = bytes([SOH, 0x01, 0xFE]) + chunk + struct.pack(">H", crc)

    if PREFIX_Z in pkt:
        raise ValueError("Stage-1 packet contains literal 0x5a byte — would latch UART_RBR!")

    for b in pkt:
        sim.send_rx(encode_wire_pair(b))
        sim.advance(pair_delay_s)

    ack = sim.read_tx()
    if bytes([ACK]) not in ack:
        raise RuntimeError(f"Packet 1 was not ACKed (got {ack!r}, sim.state={sim.state})")

    sim.advance(pair_delay_s)
    sim.send_rx(encode_wire_pair(EOT))
    # Block B runs flushinput() (1.00 s silence) before emitting EOT ACK and jumping to RAM
    sim.advance(1.10)
    return sim.read_tx()

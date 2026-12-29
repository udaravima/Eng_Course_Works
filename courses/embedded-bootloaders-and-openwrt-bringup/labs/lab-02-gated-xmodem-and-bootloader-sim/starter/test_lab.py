#!/usr/bin/env python3
"""Automated 7-checkpoint verification suite for Lab 02."""

from __future__ import annotations

from bootloader_sim import ACK, EOT, NAK, PREFIX_Z, SOH, BootloaderSim
from xmodem_uploader import (
    build_hello_stub,
    crc16_xmodem,
    encode_wire_pair,
    trigger_xmodem_cleanly,
    upload_single_packet_ram,
)


def main() -> int:
    # 1. CRC-16 golden vector & 0x5a-free stub check
    assert crc16_xmodem(b"123456789") == 0x31C3, "CRC-16/XMODEM of '123456789' must be 0x31c3"
    stub = build_hello_stub()
    chunk = stub.ljust(128, b"\x00")
    assert crc16_xmodem(chunk) == 0x1AF5
    assert PREFIX_Z not in chunk
    assert encode_wire_pair(ord("x")) == b"\x5ax"
    print("[PASS] 1/7 XMODEM CRC-16 matches 0x31c3 golden vector & hello stub is 0x5a-free")

    # 2. Bare 'x' without 0x5a is ignored -> boots flash OS
    sim_bare = BootloaderSim()
    sim_bare.advance(0.55)
    sim_bare.read_tx()
    sim_bare.send_rx(b"xxxx")
    sim_bare.advance(1.10)
    assert sim_bare.state == "BOOTED_FLASH_OS"
    print("[PASS] 2/7 Bare 'x' without 0x5a is ignored and boots flash OS")

    # 3. Clean passive trigger + --probe-idle (1.00s 'C' heartbeat)
    sim_idle = BootloaderSim()
    assert trigger_xmodem_cleanly(sim_idle) is True
    c_times = []
    t0 = sim_idle.now_s
    for _ in range(300):
        sim_idle.advance(0.01)
        tx = sim_idle.read_tx()
        if b"C" in tx:
            c_times.append(round(sim_idle.now_s - t0, 2))
    assert len(c_times) == 3 and all(0.95 <= c_times[i] - (c_times[i - 1] if i else 0.0) <= 1.05 for i in range(3)), (
        f"Expected ~1.00s 'C' intervals, got {c_times}"
    )
    print("[PASS] 3/7 Passive prompt trigger + idle probe measures 1.00s 'C' heartbeat")

    # 4. --probe-eot -> +1.00s flushinput() -> ACK + received len=0x00000000
    sim_eot = BootloaderSim()
    assert trigger_xmodem_cleanly(sim_eot) is True
    sim_eot.send_rx(encode_wire_pair(EOT))
    sim_eot.advance(0.50)
    assert sim_eot.read_tx() == b"", "Must still be inside 1.00s flushinput() at +0.50s!"
    sim_eot.advance(0.60)
    eot_out = sim_eot.read_tx()
    assert eot_out.startswith(bytes([ACK])) and b"received len=0x00000000" in eot_out
    print("[PASS] 4/7 EOT probe returns ACK + 'received len=0x00000000' after 1.00s flushinput()")

    # 5. Pre-prompt 'Zx' spam reproduces 16-byte FIFO poisoning (132-byte body trap!)
    sim_spam = BootloaderSim()
    for _ in range(8):
        sim_spam.send_rx(b"\x5ax")
        sim_spam.advance(0.08)
    assert sim_spam.state == "XMODEM_WAIT_BODY" and sim_spam.pkt_buf[0] == ord("x"), (
        f"Expected stray 'x' to trap XMODEM in 132-byte body read, got state={sim_spam.state}"
    )
    print("[PASS] 5/7 Pre-prompt 'Zx' spam reproduces 132-byte FIFO trap / serial_getc deadlock")

    # 6. Bisection: 0ms 2-pair burst hangs in serial_getc(), while 20ms pacing returns NAK at +2.00s
    sim_burst = BootloaderSim()
    assert trigger_xmodem_cleanly(sim_burst) is True
    sim_burst.send_rx(encode_wire_pair(SOH) + encode_wire_pair(0x01))  # 0ms 4-byte burst
    assert sim_burst.state == "DEADLOCK_SERIAL_GETC"

    sim_paced2 = BootloaderSim()
    assert trigger_xmodem_cleanly(sim_paced2) is True
    sim_paced2.send_rx(encode_wire_pair(SOH))
    sim_paced2.advance(0.020)
    sim_paced2.send_rx(encode_wire_pair(0x01))
    sim_paced2.advance(2.10)  # 1.00s body timeout + 1.00s flushinput()
    assert bytes([NAK]) in sim_paced2.read_tx()
    print("[PASS] 6/7 0ms burst hangs at byte #2 while 20ms pacing returns clean NAK at +2.00s")

    # 7. Full unsigned MIPS32 hello stub upload + execution @ 0x80080000!
    sim_exec = BootloaderSim()
    assert trigger_xmodem_cleanly(sim_exec) is True
    banner_out = upload_single_packet_ram(sim_exec, stub, pair_delay_s=0.020)
    assert sim_exec.state == "EXECUTED_RAM_PAYLOAD"
    assert b"received len=0x00000080" in banner_out
    assert b"*** HELLO FROM UNSIGNED RAM @0x80080000 (EN7528) ***" in banner_out, (
        f"Missing executed MIPS32 banner in output: {banner_out!r}"
    )
    print("[PASS] 7/7 Unsigned MIPS32 stub uploaded & executed @ 0x80080000!")

    print("ALL LAB 02 CHECKPOINTS PASSED!")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

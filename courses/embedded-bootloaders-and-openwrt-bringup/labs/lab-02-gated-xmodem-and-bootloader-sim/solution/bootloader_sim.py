#!/usr/bin/env python3
"""Behavioral EN7528 Block B UART + Timer + XMODEM-CRC + MIPS32 RAM Simulator.

Faithfully models every hardware and firmware quirk uncovered in Module 02:
  1. 0.50s DDR3 boot delay before serial_init() (FCR=0x0f resets 16-byte RX FIFO,
     which can split a pre-prompt 'Zx' pair and leave an orphan 0x5a!).
  2. serial_tstc() @ 0x80001e30: reads RBR without checking LSR.DR and returns 1
     iff (RBR & 0xff) == 0x5a; RBR stays latched with the last popped byte when
     the RX FIFO is empty!
  3. serial_getc() @ 0x80001c44: blocks forever with ZERO timeout until LSR.DR == 1.
  4. USB-UART burst coalescing model: if a second 2-byte pair arrives < 15 ms after
     the previous pair, the trailing byte is dropped in burst collision, leaving an
     orphan 0x5a that deadlocks serial_getc() (matching bench measurements: 0 ms &
     5 ms hang; 20 ms succeeds).
  5. xmodemReceive() @ 0x80005d44: 1.00 s timeout (0x64 * 10 ms), NO default reject
     for unknown start bytes (stray 'x' enters 132-byte body read!), 1.00 s
     flushinput() before EOT ACK or packet NAK, and unsigned jump to 0x80080000.
  6. Delay-slot-accurate MIPS32 little-endian mini-interpreter @ 0x80080000 wired to
     TC3162 UART_LSR (0xbfbf0014) and UART_THR (0xbfbf0000).
"""

from __future__ import annotations

import struct
from collections import deque

SOH = 0x01
STX = 0x02
EOT = 0x04
ACK = 0x06
NAK = 0x15
CAN = 0x18
PREFIX_Z = 0x5A
RAM_LOAD_VA = 0x80080000


def _crc16_ccitt(data: bytes) -> int:
    crc = 0
    for b in data:
        crc ^= b << 8
        for _ in range(8):
            crc = ((crc << 1) ^ 0x1021) & 0xFFFF if (crc & 0x8000) else ((crc << 1) & 0xFFFF)
    return crc


class BootloaderSim:
    FIFO_DEPTH = 16
    MIN_PAIR_GAP_S = 0.015  # < 15 ms triggers back-to-back burst drop (5 ms fails, 20 ms passes)
    BYTE_TIMEOUT_S = 1.000  # uart_getc_timeout(0x64) = 100 * 10 ms = 1.00 s

    def __init__(self) -> None:
        self.now_s: float = 0.0
        self.rx_fifo: deque[int] = deque()
        self.tx_buf = bytearray()
        self.rbr_latch: int = 0x00
        self.state: str = "DDR_INIT"
        self.state_since_s: float = 0.0
        self.last_pair_rx_s: float = -1.0
        self.in_xmodem_data_phase: bool = False

        # XMODEM internal state
        self.trychar: int = ord("C")
        self.expected_seq: int = 1
        self.retries_left: int = 32
        self.pkt_buf = bytearray()
        self.pkt_target_len: int = 133
        self.ram = bytearray()
        self.pending_reply: int | None = None
        self.eot_pending: bool = False

        self._emit(b"QFP IC\r\nDDR3 init.\r\nDRAM size=512MB\r\n7528DRAMC V1.8 (0)\r\n")

    def _emit(self, data: bytes) -> None:
        self.tx_buf.extend(data)

    def read_tx(self) -> bytes:
        out = bytes(self.tx_buf)
        self.tx_buf.clear()
        return out

    def send_rx(self, raw: bytes) -> None:
        """Feed wire bytes from the host USB-UART adapter into the router RX pin."""
        if not raw:
            return
        # Model back-to-back multi-pair burst hazard during XMODEM packet phase:
        # sending >2 wire bytes in a single 0ms burst, or two pairs < 15ms apart,
        # drops the trailing data byte after 0x5a (leaving serial_getc() hung!).
        if self.in_xmodem_data_phase:
            if len(raw) > 2:
                # First pair arrives, second pair's 0x5a arrives, trailing byte drops!
                raw = raw[:3]
            elif len(raw) == 2 and self.last_pair_rx_s >= 0 and (self.now_s - self.last_pair_rx_s) < self.MIN_PAIR_GAP_S:
                raw = raw[:1]  # Only 0x5a latches before collision drops data byte
            self.last_pair_rx_s = self.now_s

        for b in raw:
            if len(self.rx_fifo) < self.FIFO_DEPTH:
                self.rx_fifo.append(b & 0xFF)
            # Bytes beyond 16-byte hardware FIFO are lost (overrun)
        self._step_logic()

    def advance(self, dt_s: float) -> None:
        """Advance virtual simulation clock in 10 ms ticks."""
        remaining = dt_s
        while remaining > 1e-9:
            step = min(0.010, remaining)
            self.now_s += step
            remaining -= step
            self._step_logic()

    def _try_gated_getc(self) -> int | None:
        """Execute Block B's serial_tstc() (0x80001e30) + serial_getc() (0x80001c44)."""
        # If RBR was left latched at 0x5a with an empty FIFO (Trap 3: literal 0x5a byte!),
        # serial_tstc() immediately returns 1 without consuming a new 0x5a prefix!
        if not self.rx_fifo:
            if self.rbr_latch == PREFIX_Z:
                self.rbr_latch = 0x00
                self.state = "DEADLOCK_SERIAL_GETC"
            return None

        while self.rx_fifo:
            b = self.rx_fifo.popleft()
            self.rbr_latch = b
            if b == PREFIX_Z:
                # serial_tstc() returned 1 -> immediately enters blocking serial_getc()!
                if not self.rx_fifo:
                    self.state = "DEADLOCK_SERIAL_GETC"
                    return None
                actual = self.rx_fifo.popleft()
                self.rbr_latch = actual
                return actual
        return None

    def _step_logic(self) -> None:
        if self.state in ("BOOTED_FLASH_OS", "EXECUTED_RAM_PAYLOAD"):
            return

        # If stuck inside serial_getc() waiting for LSR.DR == 1, only a new byte unsticks it
        if self.state == "DEADLOCK_SERIAL_GETC":
            if not self.rx_fifo:
                return
            actual = self.rx_fifo.popleft()
            self.rbr_latch = actual
            # Resume packet body read with this byte
            self.state = "XMODEM_WAIT_BODY"
            self.state_since_s = self.now_s
            self._consume_body_byte(actual)
            return

        if self.state == "DDR_INIT":
            if self.now_s >= 0.50:
                # serial_init() writes FCR = 0x0f; if host was spamming mid-frame,
                # simulate partial FIFO tail left behind across prompt boundary
                if len(self.rx_fifo) >= 4:
                    # Keep queued spam bytes that arrived right as prompt starts
                    pass
                self._emit(b"Press 'x' or 'b' key in 1 secs to enter or skip bootloader upgrade.\r\n")
                self.state = "WAIT_PROMPT_KEY"
                self.state_since_s = self.now_s

        if self.state == "WAIT_PROMPT_KEY":
            ch = self._try_gated_getc()
            if self.state == "DEADLOCK_SERIAL_GETC":
                return
            if ch == ord("x"):
                self.state = "XMODEM_WAIT_HDR"
                self.in_xmodem_data_phase = True
                self.state_since_s = self.now_s
                self._emit(bytes([self.trychar]))
                self._step_logic()
                return
            if ch == ord("b") or (self.now_s - self.state_since_s) >= 1.00:
                self._emit(b"\r\nEN7528 free bootbase\r\ndisable serial by default\r\n")
                self.state = "BOOTED_FLASH_OS"
                return

        if self.state == "XMODEM_WAIT_HDR":
            while True:
                ch = self._try_gated_getc()
                if self.state == "DEADLOCK_SERIAL_GETC":
                    return
                if ch is None:
                    break
                if ch == EOT:
                    self.eot_pending = True
                    self.pending_reply = ACK
                    self.state = "XMODEM_FLUSHINPUT"
                    self.state_since_s = self.now_s
                    return
                # Block B quirk @ 0x80005d8e: STX=1024B, EVERYTHING ELSE (including SOH
                # AND stray 'x'=0x78!) falls through to 0x80005de0 as a packet header!
                blk_sz = 1024 if ch == STX else 128
                self.pkt_buf = bytearray([ch])
                self.pkt_target_len = 1 + 2 + blk_sz + 2  # hdr + seq + ~seq + data + crc16
                self.state = "XMODEM_WAIT_BODY"
                self.state_since_s = self.now_s
                break

            if self.state == "XMODEM_WAIT_HDR" and (self.now_s - self.state_since_s) >= self.BYTE_TIMEOUT_S:
                self.retries_left -= 1
                if self.retries_left <= 0:
                    self._emit(b"\x18\x18\x18\r\nreceived len=0x00000000\r\n\r\nReceived error.\r\n")
                    self.state = "BOOTED_FLASH_OS"
                    return
                self._emit(bytes([self.trychar]))
                self.state_since_s = self.now_s

        if self.state == "XMODEM_WAIT_BODY":
            while self.state == "XMODEM_WAIT_BODY":
                ch = self._try_gated_getc()
                if self.state == "DEADLOCK_SERIAL_GETC":
                    return
                if ch is None:
                    break
                self._consume_body_byte(ch)

            if self.state == "XMODEM_WAIT_BODY" and (self.now_s - self.state_since_s) >= self.BYTE_TIMEOUT_S:
                self.trychar = NAK
                self.pending_reply = NAK
                self.state = "XMODEM_FLUSHINPUT"
                self.state_since_s = self.now_s

        if self.state == "XMODEM_FLUSHINPUT":
            # Drain any incoming gated bytes and reset 1.00s silence timer
            drained = self._try_gated_getc()
            if self.state == "DEADLOCK_SERIAL_GETC":
                return
            if drained is not None:
                self.state_since_s = self.now_s
                return
            if (self.now_s - self.state_since_s) >= self.BYTE_TIMEOUT_S:
                if self.pending_reply is not None:
                    self._emit(bytes([self.pending_reply]))
                    self.pending_reply = None
                if self.eot_pending:
                    self._finish_boot_or_jump()
                else:
                    self.state = "XMODEM_WAIT_HDR"
                    self.state_since_s = self.now_s

    def _consume_body_byte(self, ch: int) -> None:
        self.pkt_buf.append(ch)
        self.state_since_s = self.now_s
        if len(self.pkt_buf) < self.pkt_target_len:
            return

        # Complete packet received -> check header, seq == ~seq, and big-endian CRC-16
        hdr = self.pkt_buf[0]
        seq = self.pkt_buf[1]
        inv_seq = self.pkt_buf[2]
        data = bytes(self.pkt_buf[3:-2])
        rx_crc = struct.unpack(">H", self.pkt_buf[-2:])[0]

        if hdr in (SOH, STX) and (seq == ((~inv_seq) & 0xFF)) and (_crc16_ccitt(data) == rx_crc) and seq == self.expected_seq:
            self.ram.extend(data)
            self.expected_seq = (self.expected_seq + 1) & 0xFF
            self.trychar = ACK
            self._emit(bytes([ACK]))
            self.state = "XMODEM_WAIT_HDR"
            self.state_since_s = self.now_s
        else:
            self.trychar = NAK
            self.pending_reply = NAK
            self.state = "XMODEM_FLUSHINPUT"
            self.state_since_s = self.now_s

    def _finish_boot_or_jump(self) -> None:
        n = len(self.ram)
        self._emit(f"\r\nreceived len=0x{n:08x}\r\n\r\n".encode("ascii"))
        if n <= 0:
            self._emit(b"Received error.\r\n")
            self.state = "BOOTED_FLASH_OS"
            return
        # Unsigned jump @ 0x80000470: jalr 0x80080000!
        self._exec_mips32_ram(max_steps=4000)
        self.state = "EXECUTED_RAM_PAYLOAD"

    def _exec_mips32_ram(self, max_steps: int = 4000) -> None:
        """Delay-slot-accurate MIPS32 LE subset interpreter @ 0x80080000."""
        regs = [0] * 32
        mem = bytearray(self.ram.ljust(4096, b"\x00"))
        pc = RAM_LOAD_VA

        def sext16(v: int) -> int:
            return v - 0x10000 if (v & 0x8000) else v

        def exec_non_branch(word: int) -> None:
            if word == 0:
                return
            op = (word >> 26) & 0x3F
            rs = (word >> 21) & 0x1F
            rt = (word >> 16) & 0x1F
            imm = word & 0xFFFF
            if op == 0x0F:  # lui
                regs[rt] = (imm << 16) & 0xFFFFFFFF
            elif op == 0x09:  # addiu
                regs[rt] = (regs[rs] + sext16(imm)) & 0xFFFFFFFF
            elif op == 0x0C:  # andi
                regs[rt] = regs[rs] & imm
            elif op == 0x24:  # lbu
                addr = (regs[rs] + sext16(imm)) & 0xFFFFFFFF
                off = addr - RAM_LOAD_VA
                regs[rt] = mem[off] if 0 <= off < len(mem) else 0
            elif op == 0x23:  # lw
                addr = (regs[rs] + sext16(imm)) & 0xFFFFFFFF
                if addr == 0xBFBF0014:  # CR_UART_LSR -> THRE ready (0x20)
                    regs[rt] = 0x20
                else:
                    off = addr - RAM_LOAD_VA
                    regs[rt] = struct.unpack_from("<I", mem, off)[0] if 0 <= off <= len(mem) - 4 else 0
            elif op == 0x2B:  # sw
                addr = (regs[rs] + sext16(imm)) & 0xFFFFFFFF
                if addr == 0xBFBF0000:  # CR_UART_THR -> emit character!
                    self._emit(bytes([regs[rt] & 0xFF]))
                else:
                    off = addr - RAM_LOAD_VA
                    if 0 <= off <= len(mem) - 4:
                        struct.pack_into("<I", mem, off, regs[rt])
            regs[0] = 0

        for _ in range(max_steps):
            off = pc - RAM_LOAD_VA
            if not (0 <= off <= len(mem) - 4):
                break
            word = struct.unpack_from("<I", mem, off)[0]
            op = (word >> 26) & 0x3F
            if op == 0x04:  # beq rs, rt, offset (with delay slot!)
                rs = (word >> 21) & 0x1F
                rt = (word >> 16) & 0x1F
                simm = sext16(word & 0xFFFF)
                cond = regs[rs] == regs[rt]
                delay_word = struct.unpack_from("<I", mem, off + 4)[0]
                exec_non_branch(delay_word)
                pc = (pc + 4 + (simm << 2)) & 0xFFFFFFFF if cond else (pc + 8)
            elif op == 0x02:  # j target (with delay slot!)
                target = ((pc + 4) & 0xF0000000) | ((word & 0x03FFFFFF) << 2)
                delay_word = struct.unpack_from("<I", mem, off + 4)[0]
                exec_non_branch(delay_word)
                if target == pc and delay_word == 0:
                    break  # Clean infinite halt loop (`j self; nop`)
                pc = target
            else:
                exec_non_branch(word)
                pc += 4

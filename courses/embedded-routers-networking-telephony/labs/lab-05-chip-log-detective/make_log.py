#!/usr/bin/env python3
"""Lab 05: make a SYNTHETIC radio-chip log.

Everything this program writes is made up. Only the record layout and the
format of the key lines are real. It lets you practise without a modem, and
it knows the right answers, so the tests can check your work.

    python3 make_log.py /tmp/lab05-demo.bin          write a practice log
    python3 make_log.py /tmp/lab05-demo.bin --crlf   the same log, damaged on
                                                     purpose (see "Break It")

You do not have to change this file. Reading it is a good way to learn the
record layout.
"""
from __future__ import annotations

import random
import struct
import sys

MARK = b"~~~~"          # 7e 7e 7e 7e: every record starts with these 4 bytes
KIND_PROGRAM = 0x9C     # written by the chip's programs (text or binary)
KIND_SIGNAL = 0x9D      # written by the signal processor (always binary)
HOLDS_TEXT = 0x0198     # in the file: 98 01
HOLDS_BINARY = 0x01F8   # in the file: f8 01

# In this made-up log, the counter of the program records goes up by 1,000 a
# second. The real speed is not known.
TICKS_PER_SECOND = 1000
PACKET_TICKS = 20       # one key packet every 20 ms
PACKETS_PER_KEY = 9     # a press of about 160 ms


def record(kind: int, counter: int, rest: bytes) -> bytes:
    """Put the 16-byte header in front of `rest`."""
    length = 12 + len(rest)     # everything after the 4 mark bytes
    return MARK + struct.pack("<HBBHHI", length, 0x01, kind, 0x5A5A, 0, counter) + rest


def text_item(text: str) -> bytes:
    """tag (2 bytes), length (2 bytes, header included), text, zero bytes."""
    raw = text.encode("ascii") + b"\n\0"
    raw += b"\0" * (-len(raw) % 4)      # fill up to a multiple of 4
    return struct.pack("<HH", 0x9101, 4 + len(raw)) + raw


def text_record(counter: int, texts: list[str]) -> bytes:
    items = b"".join(text_item(t) for t in texts)
    # payload length = length - 8 = (12 + 6 + items) - 8
    return record(KIND_PROGRAM, counter, struct.pack("<HHH", 10 + len(items), HOLDS_TEXT, 0) + items)


def binary_record(counter: int, payload: bytes) -> bytes:
    return record(KIND_PROGRAM, counter, struct.pack("<HH", 8 + len(payload), HOLDS_BINARY) + payload)


def key_texts(digit: int, packet: int) -> list[str]:
    """The lines the chip writes for one packet of a key (real line format)."""
    status = 0 if packet == 0 else 256
    texts = [f"[IMS]ve: [DTMF] Decode digit={digit}, coderType=8 status:{status} playDtmf:1"]
    if packet == 0:
        texts.append(f"[IMS]ve: [DTMF]Start Play: dtmf_key:{digit},duration:1000,isStarted:0")
    if packet == PACKETS_PER_KEY - 1:
        texts.append("[IMS]ve: [DTMF]: Stop DTMF playing, status=256")
        texts.append("[IMS]ve: [DTMF]Stop Play: isStarted=1")
    return texts


class ChipLog:
    """Writes records the way the chip does, and can lose some of them."""

    def __init__(self, seed: int, counter: int) -> None:
        self.rng = random.Random(seed)
        self.out = bytearray()
        self.counter = counter      # program records
        self.signal_counter = 500   # signal processor records
        self.lost = 0

    def tick(self, texts: list[str] | None = None, lose: bool = False) -> None:
        """One program record, and every second time a signal record too."""
        self.counter += 1
        if lose:                    # the number is used up, but nobody sees the record
            self.lost += 1
            return
        if texts is None and self.counter % 5 == 0:
            self.out += binary_record(self.counter, self.rng.randbytes(40))
        else:
            self.out += text_record(self.counter, texts or [f"demo: ordinary line {self.counter}"])
        if self.counter % 2 == 0:
            self.signal_counter += 1
            self.out += record(KIND_SIGNAL, self.signal_counter, self.rng.randbytes(2004))

    def quiet(self, ticks: int) -> None:
        for _ in range(ticks):
            self.tick()

    def quiet_until(self, size: int) -> None:
        while len(self.out) < size:
            self.tick()

    def press(self, digit: int, seen: set[int] | None = None) -> None:
        """Press one key. `seen` = the packets that reach the reader (0 to 8).

        A packet that is not seen is lost together with the records around it.
        """
        seen = set(range(PACKETS_PER_KEY)) if seen is None else seen
        for t in range(PACKETS_PER_KEY * PACKET_TICKS):
            packet, rest = divmod(t, PACKET_TICKS)
            texts = key_texts(digit, packet) if rest == 0 else None
            self.tick(texts, lose=packet not in seen and rest < 12)

    def trap(self) -> None:
        """A binary record that has a copy of a whole key record inside it."""
        self.counter += 1
        copy_inside = text_record(4242, key_texts(5, 0))
        self.out += binary_record(self.counter, b"\x11" * 8 + copy_inside + b"\x22" * 8)


def make_log(seed: int = 7) -> tuple[bytes, dict]:
    """Return the log and the right answers."""
    log = ChipLog(seed, counter=3_000_000)

    # Old records, left over from before. The two sizes and the two jumps are
    # those of one real read. Both old blocks hold a key of an EARLIER call.
    log.quiet(20)
    log.press(7)
    log.quiet_until(257_000)
    log.counter += 1_820_194            # first jump
    log.press(9, seen={5, 6, 7, 8})
    log.quiet_until(403_000)
    log.counter += 3_852                # second jump
    log.lost = 0

    # Fresh records: the call we want to read.
    log.quiet_until(900_000)
    log.press(2)                                # every line arrives
    log.quiet(400)
    log.press(0, seen={4})                      # one single line arrives
    log.quiet(400)
    log.press(4, seen={0, 1, 3})                # its stop lines are lost
    log.quiet(300)
    log.press(4, seen={2, 3, 6})                # the same key again, its first line is lost
    log.quiet(300)
    log.trap()
    log.press(10, seen={1, 2, 5, 7, 8})         # 10 is *
    log.quiet(400)
    log.press(11, seen={3, 4, 6})               # 11 is #
    log.quiet(100)

    data = bytes(log.out)
    answers = {
        "keys": "2044*#",
        "lines_per_key": [9, 1, 3, 3, 5, 3],
        "lost": log.lost,
        "old_keys": "79",
        "whole_records": data_records(log),
    }
    # The reader stopped in the middle of a record.
    return data + text_record(log.counter + 1, ["demo: cut off"])[:30], answers


def data_records(log: ChipLog) -> int:
    """Count the records we wrote, by walking our own output."""
    n = i = 0
    while i < len(log.out):
        i += 4 + struct.unpack_from("<H", log.out, i + 4)[0]
        n += 1
    return n


if __name__ == "__main__":
    if len(sys.argv) not in (2, 3) or sys.argv[2:] not in ([], ["--crlf"]):
        sys.exit("usage: python3 make_log.py OUTPUT_FILE [--crlf]")
    made, _ = make_log()
    if sys.argv[2:]:
        made = made.replace(b"\n", b"\r\n")     # what a terminal link may do
    with open(sys.argv[1], "wb") as f:
        f.write(made)
    print(f"wrote {len(made):,} bytes of synthetic log to {sys.argv[1]}")

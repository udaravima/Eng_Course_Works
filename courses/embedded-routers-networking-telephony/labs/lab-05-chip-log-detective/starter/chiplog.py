"""Lab 05 Starter: read a radio chip's log and find the keys that were pressed.

Write the six functions marked TODO, in order. After each step, run its tests.
"""
from __future__ import annotations

import pathlib
import re
import struct
import sys
from dataclasses import dataclass, field

MARK = b"~~~~"
KIND_PROGRAM = 0x9C
KIND_SIGNAL = 0x9D
HOLDS_TEXT = 0x0198
HEADER_BYTES = 16           # mark, length, 01, kind, 5a5a, unknown, counter

SKIP_BYTES = 768_000        # treat this much at the start as old
QUIET_TICKS = 200           # synthetic log: a longer silence means a new press
QUIET_BYTES = 400_000       # real key lines: the same idea, counted in bytes
KEY_NAMES = "0123456789*#ABCD"      # RFC 4733, Table 3: 10 is *, 11 is #

REAL_LINES = pathlib.Path(__file__).resolve().parent.parent / "fixtures" / "real-key-lines.txt"


@dataclass
class Record:
    offset: int             # where the record starts in the file, in bytes
    kind: int               # KIND_PROGRAM or KIND_SIGNAL
    counter: int            # the number the chip gave this record
    texts: list[str] = field(default_factory=list)


@dataclass
class KeyLine:
    what: str               # "packet" or "stop"
    key: str = ""           # "0" to "9", "*", "#" (empty for "stop")
    first: bool = False     # True for status:0


@dataclass
class Press:
    key: str
    lines: int              # how many packet lines we saw
    start: int              # position of the first line we saw
    end: int                # position of the last line we saw
    saw_first: bool         # did we see the status:0 line?


def read_items(body: bytes) -> list[str]:
    """Step 1a. Take the texts out of a text record.

    `body` is a chain of items, one after the other:
      2 bytes  tag (you can ignore it)
      2 bytes  length of this item in bytes, these 4 header bytes included
      the rest: the text, then "\\n" and zero bytes that only fill up space

    Return the texts in order, without the "\\n" and zero bytes at the end.
    Stop if a length is below 4 (you would never move on) or goes past the end.
    """
    # TODO (step 1a): struct.unpack_from("<HH", body, i) reads the two numbers
    raise NotImplementedError("Implement read_items")


def walk_records(data: bytes) -> list[Record]:
    """Step 1b. Cut the file into records.

    All numbers are little-endian. Positions count from the start of a record:
       0  4 bytes  the mark ~~~~
       4  2 bytes  length: everything after the 4 mark bytes
       6  1 byte   always 01
       7  1 byte   kind
      12  4 bytes  counter
      18  2 bytes  only in KIND_PROGRAM: HOLDS_TEXT, or something else
      22  ...      only if it holds text: the items, up to the end of the record

    Rules:
      - Step by length. Do not search for the next mark: the same 4 bytes can
        also turn up inside a record.
      - Only if there is no mark where you expect one, you lost your place.
        Then search for the next mark (data.find) and go on from there.
      - Leave out a last record that is cut off.
    """
    # TODO (step 1b): the next record starts at i + 4 + length
    raise NotImplementedError("Implement walk_records")


def count_lost(records: list[Record]) -> int:
    """Step 2. How many program records are missing?

    The counter goes up by 1 for each KIND_PROGRAM record. 10, 11, 14 means that
    2 records (12 and 13) are missing. KIND_SIGNAL records have a counter of
    their own, which never shows a gap. Leave them out.
    """
    # TODO (step 2)
    raise NotImplementedError("Implement count_lost")


def skip_old(records: list[Record], skip_bytes: int = SKIP_BYTES) -> list[Record]:
    """Step 3. Drop the old records at the start.

    Keep the records that start at byte `skip_bytes` or later.
    """
    # TODO (step 3)
    raise NotImplementedError("Implement skip_old")


def parse_key_line(text: str) -> KeyLine | None:
    """Step 4. Turn one line of text into a KeyLine, or None.

    "[IMS]ve: [DTMF] Decode digit=10, coderType=8 status:256 playDtmf:1"
        -> KeyLine("packet", "*", first=False)     (status:0 means first=True)
    "[IMS]ve: [DTMF]: Stop DTMF playing, status=256"
    "[IMS]ve: [DTMF]Stop Play: isStarted=1"
        -> KeyLine("stop")
    Every other line, "Start Play" too -> None
    """
    # TODO (step 4): KEY_NAMES[10] is "*"
    raise NotImplementedError("Implement parse_key_line")


def group_presses(lines: list[tuple[int, KeyLine]], quiet_gap: int) -> list[Press]:
    """Step 5. Turn many lines into key presses.

    `lines` holds (position, KeyLine) pairs in order. A packet line belongs to
    the press before it, unless at least one of these is true. Then it starts a
    new press:
      - there is no press yet
      - it is a different key
      - it is a first packet (line.first)
      - a "stop" line came since the last packet line
      - its position is more than `quiet_gap` after the last packet line
    Why so many signs? Because each of them can be missing.
    """
    # TODO (step 5): make a new Press, or add the line to the last one
    #                (lines, end, saw_first)
    raise NotImplementedError("Implement group_presses")


# ---- ready made: puts your functions together ---------------------------------

def key_lines(pairs: list[tuple[int, str]]) -> list[tuple[int, KeyLine]]:
    """(position, text) pairs -> (position, KeyLine) pairs, other lines left out."""
    found = ((position, parse_key_line(text)) for position, text in pairs)
    return [(position, line) for position, line in found if line]


def presses_in_log(data: bytes) -> list[Press]:
    fresh = skip_old(walk_records(data))
    # The counter is our clock. It also counts the records that we lost.
    return group_presses(key_lines([(r.counter, t) for r in fresh for t in r.texts]), QUIET_TICKS)


def presses_in_real_lines(path: pathlib.Path = REAL_LINES) -> list[Press]:
    pairs = []
    for row in path.read_text(encoding="ascii").splitlines():
        position, text = row.split("\t", 1)
        pairs.append((int(position), text))
    return group_presses(key_lines(pairs), QUIET_BYTES)


def show(presses: list[Press]) -> None:
    print("key  lines  first line seen  from        to")
    for p in presses:
        print(f" {p.key}   {p.lines:5}  {'yes' if p.saw_first else 'LOST':15}  {p.start:<10}  {p.end}")
    print("keys pressed:", " ".join(p.key for p in presses))


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("usage: python3 chiplog.py LOG_FILE    or    python3 chiplog.py --real")
    if sys.argv[1] == "--real":
        show(presses_in_real_lines())
    else:
        content = pathlib.Path(sys.argv[1]).read_bytes()
        every = walk_records(content)
        new = skip_old(every)
        print(f"{len(every)} records, {len(new)} after the old part, {count_lost(new)} lost in between")
        show(presses_in_log(content))

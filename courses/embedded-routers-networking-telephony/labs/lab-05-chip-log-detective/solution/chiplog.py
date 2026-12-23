"""Lab 05 Solution: read a radio chip's log and find the keys that were pressed."""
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
    texts = []
    i = 0
    while i + 4 <= len(body):
        _tag, length = struct.unpack_from("<HH", body, i)
        # A length below 4 would keep us on the same spot for ever.
        if length < 4 or i + length > len(body):
            break
        texts.append(body[i + 4:i + length].decode("ascii", "replace").rstrip("\0\r\n"))
        i += length
    return texts


def walk_records(data: bytes) -> list[Record]:
    records = []
    i = 0
    while i + HEADER_BYTES <= len(data):
        if data[i:i + 4] != MARK:
            i = data.find(MARK, i + 1)      # we lost our place: look for the next mark
            if i < 0:
                break
            continue
        length, _one, kind = struct.unpack_from("<HBB", data, i + 4)
        end = i + 4 + length                # the 4 mark bytes are not in the length
        if end > len(data):
            break                           # the last record was cut off
        counter = struct.unpack_from("<I", data, i + 12)[0]
        texts = []
        if kind == KIND_PROGRAM and struct.unpack_from("<H", data, i + 18)[0] == HOLDS_TEXT:
            texts = read_items(data[i + 22:end])
        records.append(Record(i, kind, counter, texts))
        i = end                             # step by length, never by searching
    return records


def count_lost(records: list[Record]) -> int:
    lost = 0
    last = None
    for r in records:
        if r.kind != KIND_PROGRAM:
            continue                        # its counter never shows a gap
        if last is not None:
            lost += r.counter - last - 1
        last = r.counter
    return lost


def skip_old(records: list[Record], skip_bytes: int = SKIP_BYTES) -> list[Record]:
    # By amount, not "after the first jump": there can be more than one jump.
    return [r for r in records if r.offset >= skip_bytes]


def parse_key_line(text: str) -> KeyLine | None:
    m = re.search(r"\[DTMF\] Decode digit=(\d+), coderType=\d+ status:(\d+)", text)
    if m and int(m[1]) < len(KEY_NAMES):
        return KeyLine("packet", KEY_NAMES[int(m[1])], first=m[2] == "0")
    if "[DTMF]: Stop DTMF playing" in text or "[DTMF]Stop Play" in text:
        return KeyLine("stop")
    return None


def group_presses(lines: list[tuple[int, KeyLine]], quiet_gap: int) -> list[Press]:
    presses: list[Press] = []
    stopped = False                         # a stop line since the last packet line?
    for position, line in lines:
        if line.what == "stop":
            stopped = True
            continue
        now = presses[-1] if presses else None
        # Any one of these is enough. Each of them alone can go missing.
        if (now is None or line.key != now.key or line.first or stopped
                or position - now.end > quiet_gap):
            now = Press(line.key, 0, position, position, False)
            presses.append(now)
        now.lines += 1
        now.end = position
        now.saw_first = now.saw_first or line.first
        stopped = False
    return presses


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

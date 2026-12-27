"""Turns the tool's answer into something we can show, and says so when we don't know."""
import re
from datetime import datetime, timedelta

from ask import NoAnswer

OLDEST = (2, 10)        # the first version that knows the word "report"
MONTHS = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()


def version(line):
    """'quota 2.10.1' -> (2, 10, 1). As text, '2.9' would be newer than '2.10'."""
    found = re.search(r"\d+(\.\d+)+", line)
    if not found:
        raise ValueError(f"no version in {line!r}")
    return tuple(int(part) for part in found.group().split("."))


def read_report(line, now):
    """Returns (percent used, time of the reset). An answer in another form is an error."""
    found = re.fullmatch(r"Print quota: (\d+)% used, resets ([A-Z][a-z]{2}) (\d+), (\d+):(\d+)", line)
    if not found or found[2] not in MONTHS:
        raise ValueError(f"not understood: {line!r}")
    month = MONTHS.index(found[2]) + 1
    return int(found[1]), nearest(month, int(found[3]), int(found[4]), int(found[5]), now)


def nearest(month, day, hour, minute, now):
    """The report leaves out the year. Take the one that puts the date closest to now."""
    candidates = []
    for year in (now.year - 1, now.year, now.year + 1):
        try:
            candidates.append(datetime(year, month, day, hour, minute))
        except ValueError:
            pass                            # 29 February doesn't exist in every year
    if not candidates:
        raise ValueError("no such date in these years")
    return min(candidates, key=lambda time: abs(time - now))


def fixed_reset(asked_1, reset_1, asked_2, reset_2):
    """Compares two answers. Returns the reset time, or None if it isn't a fixed time yet.

    Before the first page is printed, the period hasn't started. The tool then reports
    "a whole period from now", and this moves along with the clock.
    """
    clock = asked_2 - asked_1
    moved = reset_2 - reset_1
    if clock < timedelta(minutes=2):
        return None                         # too close together: the report shows only minutes
    if clock / 2 < moved < clock * 3 / 2:
        return None
    return reset_2


class Gauge:
    """What the screen shows: the last good value, and whether it can be trusted now."""

    def __init__(self):
        self.used = None                    # percent; None means that we never knew
        self.asked = None                   # the time of the last good answer
        self.problem = "not asked yet"      # None after a good answer

    def good(self, used, now):
        self.used, self.asked, self.problem = used, now, None

    def failed(self, problem):
        self.problem = problem              # the old value stays, but it is marked as old

    def text(self, now):
        if self.problem is None:
            return f"{self.used}% used"     # 0 is a value like any other
        if self.used is None:
            return f"unknown ({self.problem})"
        minutes = int((now - self.asked).total_seconds() // 60)
        return f"unknown ({self.problem}; {self.used}% used {minutes} min ago)"


async def refresh(ask, tool, gauge, seconds, now):
    """Asks the tool (a list of words) and updates the gauge. It never raises NoAnswer."""
    try:
        found = version(await ask(tool + ["--version"], seconds, lambda line: line.startswith("quota ")))
        if found < OLDEST:
            raise NoAnswer("the tool is too old")
        line = await ask(tool + ["report"], seconds, lambda line: line.startswith("Print quota:"))
        used, _ = read_report(line, now)
        gauge.good(used, now)
    except (NoAnswer, ValueError) as problem:
        gauge.failed(str(problem))

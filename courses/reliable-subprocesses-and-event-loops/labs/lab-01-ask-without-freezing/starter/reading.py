"""Turns the tool's answer into something we can show. It is right most of the time."""
import re
from datetime import datetime, timedelta        # noqa: F401 (you will need timedelta)

from ask import NoAnswer

OLDEST = (2, 10)        # the first version that knows the word "report"
MONTHS = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()


def version(line):
    """'quota 2.10.1' -> (2, 10, 1)"""
    # TODO 4 (Step 5): return the numbers of the version, so that 2.10 is newer than 2.9.
    raise NotImplementedError("version")


def read_report(line, now):
    """Returns (percent used, time of the reset). An answer in another form is an error."""
    # TODO 5 (Step 6): what does this return for "Print quota: plenty left"?
    percent = re.search(r"(\d+)%", line)
    used = int(percent[1]) if percent else 0
    date = re.search(r"([A-Z][a-z]{2}) (\d+), (\d+):(\d+)", line)
    if not date:
        return used, None
    month = MONTHS.index(date[1]) + 1
    return used, nearest(month, int(date[2]), int(date[3]), int(date[4]), now)


def nearest(month, day, hour, minute, now):
    """The report leaves out the year."""
    # TODO 6 (Step 6): on 30 December, which year does "Jan 2" mean?
    return datetime(now.year, month, day, hour, minute)


def fixed_reset(asked_1, reset_1, asked_2, reset_2):
    """Compares two answers. Returns the reset time, or None if it isn't a fixed time yet."""
    # TODO 7 (Step 7): before the period starts, the reset moves along with the clock.
    return reset_2


class Gauge:
    """What the screen shows: the last good value, and whether it can be trusted now."""

    def __init__(self):
        self.used = 0
        self.asked = None

    def good(self, used, now):
        self.used, self.asked = used, now

    def failed(self, problem):
        self.used = 0

    def text(self, now):
        # TODO 8 (Step 6): show "unknown", the reason, and the last good value with its age.
        return f"{self.used}% used"


async def refresh(ask, tool, gauge, seconds, now):
    """Asks the tool (a list of words) and updates the gauge. It never raises NoAnswer."""
    try:
        # TODO 4 (Step 5): ask for "--version" first. A tool that is older than OLDEST
        #         must never be asked for a report.
        line = await ask(tool + ["report"], seconds, lambda line: line.startswith("Print quota:"))
        used, _ = read_report(line, now)
        gauge.good(used, now)
    except (NoAnswer, ValueError) as problem:
        gauge.failed(str(problem))

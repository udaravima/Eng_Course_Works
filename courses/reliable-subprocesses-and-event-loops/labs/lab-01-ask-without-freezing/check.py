#!/usr/bin/env python3
"""Checks one folder of this lab.

  python3 check.py starter              your own work
  python3 check.py solution             the reference
  python3 check.py starter dates        only one check

Each check runs in a process of its own and is stopped after 15 seconds, so even a
program that hangs gives a result here. The solution takes about 6 seconds, the
starter about 25.
"""
import asyncio
import os
import pathlib
import subprocess
import sys
import tempfile
import time
from datetime import datetime, timedelta

LAB = pathlib.Path(__file__).resolve().parent
LIMIT = 1           # seconds for one question
SLACK = 1.5         # seconds for the tidying up afterwards


# ---- helpers ----------------------------------------------------------------

def tool(behaviour):
    return [sys.executable, str(LAB / "fake_quota.py"), behaviour]


def wanted(line):
    return line.startswith("Print quota:")


def expect(good, what):
    if not good:
        raise AssertionError(what)


def notes():
    """What the fake tools have written: (word, process number)."""
    lines = pathlib.Path(os.environ["QUOTA_NOTES"]).read_text().split("\n")
    return [(line.split()[0], int(line.split()[1])) for line in lines if line]


def running(process):
    """Is this process still at work? One that has ended but isn't collected doesn't count."""
    state = subprocess.run(["ps", "-o", "stat=", "-p", str(process)], stdout=subprocess.PIPE, text=True).stdout.strip()
    return bool(state) and not state.startswith("Z")


def nothing_left(words=("slow", "helper", "stuck")):
    end = time.monotonic() + 1
    while True:
        left = [f"{word} ({process})" for word, process in notes() if word in words and running(process)]
        if not left:
            break
        expect(time.monotonic() < end, f"still running afterwards: {', '.join(left)}")
        time.sleep(0.05)
    try:
        process, _ = os.waitpid(-1, os.WNOHANG)
    except ChildProcessError:
        return          # there is no child at all, neither running nor waiting to be collected
    expect(False, "a child has ended but was never collected (a zombie)" if process else "a child is still running")


async def question(behaviour):
    """Asks once. Returns (answer or None, seconds)."""
    from ask import NoAnswer, ask
    start = time.monotonic()
    try:
        answer = await ask(tool(behaviour) + ["report"], LIMIT, wanted)
    except NoAnswer:
        answer = None
    return answer, time.monotonic() - start


# ---- part 1: asking ---------------------------------------------------------

async def check_answer():
    """a good answer arrives"""
    answer, _ = await question("good")
    expect(answer == "Print quota: 42% used, resets Jan 2, 03:00", f"got {answer!r}")


async def check_clock():
    """the clock goes on while we wait"""
    gaps = []

    async def clock():
        last = time.monotonic()
        while True:
            await asyncio.sleep(0.05)
            gaps.append(time.monotonic() - last)
            last = time.monotonic()

    ticking = asyncio.ensure_future(clock())
    await asyncio.sleep(0.2)
    await question("slow")
    await asyncio.sleep(0.2)
    ticking.cancel()
    expect(max(gaps) < 0.5, f"the clock stood still for {max(gaps):.1f} s")


async def check_empty():
    """a tool that ends without an answer isn't waited for"""
    answer, took = await question("empty")
    expect(answer is None, f"got {answer!r}")
    expect(took < 0.9 * LIMIT, f"noticed only after {took:.1f} s")


async def check_helper():
    """the answer counts at once, even if a helper keeps the output open"""
    answer, took = await question("helper")
    expect(answer is not None, "no answer, although the tool printed one")
    expect(took < LIMIT + SLACK, f"the answer was there after 0.3 s, but we returned after {took:.1f} s")
    nothing_left()


async def check_limit():
    """the time limit holds, and nobody is left behind"""
    answer, took = await question("stuck")
    expect(answer is None, f"got {answer!r}")
    expect(took < LIMIT + SLACK, f"a limit of {LIMIT} s took {took:.1f} s")
    nothing_left()


async def check_escaped():
    """the time limit holds even if a helper can't be ended"""
    _, took = await question("escaped")
    expect(took < LIMIT + SLACK, f"a limit of {LIMIT} s took {took:.1f} s")


async def check_cancel():
    """cancelling works at once and ends the tool"""
    from ask import ask
    task = asyncio.ensure_future(ask(tool("slow") + ["report"], 60, wanted))
    await asyncio.sleep(0.4)
    start = time.monotonic()
    task.cancel()
    try:
        await task
        expect(False, "the task went on after it was cancelled")
    except asyncio.CancelledError:
        pass
    expect(time.monotonic() - start < SLACK, f"cancelling took {time.monotonic() - start:.1f} s")
    nothing_left()


async def check_old():
    """an old tool is recognised and never opens its window"""
    import ask
    import reading
    gauge, now = reading.Gauge(), datetime(2026, 12, 30, 12, 0)
    await reading.refresh(ask.ask, tool("old"), gauge, LIMIT, now)
    expect("window" not in [word for word, _ in notes()], "it was asked for a report and opened its window")


# ---- part 2: reading --------------------------------------------------------

async def check_versions():
    """2.10 is newer than 2.9"""
    from reading import version
    expect(version("quota 2.10.1") > version("quota 2.9.4"), "2.10.1 should be newer than 2.9.4")
    expect(version("quota 2.10.1") == (2, 10, 1), f"got {version('quota 2.10.1')!r}")


async def check_dates():
    """a date without a year means the nearest one"""
    from reading import read_report
    for now, text, right in [
        (datetime(2026, 12, 30, 12, 0), "Jan 2, 03:00", datetime(2027, 1, 2, 3, 0)),
        (datetime(2027, 1, 1, 0, 5), "Dec 31, 23:59", datetime(2026, 12, 31, 23, 59)),
        (datetime(2026, 6, 10, 12, 0), "Jun 11, 03:00", datetime(2026, 6, 11, 3, 0)),
        (datetime(2028, 2, 27, 12, 0), "Feb 29, 03:00", datetime(2028, 2, 29, 3, 0)),
    ]:
        _, found = read_report(f"Print quota: 42% used, resets {text}", now)
        expect(found == right, f"on {now:%d %b %Y}, {text!r} should mean {right}, got {found}")


async def check_moving():
    """a reset time that moves with the clock is no reset time"""
    from reading import fixed_reset
    noon, five = datetime(2026, 12, 30, 12, 0), datetime(2026, 12, 30, 17, 0)
    ten, minute = timedelta(minutes=10), timedelta(minutes=1)
    expect(fixed_reset(noon, five, noon + ten, five + ten) is None, "it moved by 10 minutes in 10 minutes")
    expect(fixed_reset(noon, five, noon + ten, five) == five, "it didn't move, so it is fixed")
    expect(fixed_reset(noon, five, noon + ten, five + minute) == five + minute, "one minute is only rounding")
    later = five + timedelta(hours=5)
    expect(fixed_reset(noon, five, noon + ten, later) == later, "a jump of 5 hours is a new period")


async def check_unknown():
    """an answer that isn't understood is never shown as a number"""
    import ask
    import reading
    now = datetime(2026, 12, 30, 12, 0)
    gauge = reading.Gauge()
    expect("unknown" in gauge.text(now), f"before the first answer the screen shows {gauge.text(now)!r}")
    await reading.refresh(ask.ask, tool("changed"), gauge, LIMIT, now)
    expect("unknown" in gauge.text(now), f"after an answer in a new format the screen shows {gauge.text(now)!r}")


async def check_age():
    """after a failure the last value stays, marked as old"""
    import reading
    now = datetime(2026, 12, 30, 12, 0)
    gauge = reading.Gauge()
    gauge.good(42, now)
    expect(gauge.text(now) == "42% used", f"after a good answer the screen shows {gauge.text(now)!r}")
    gauge.failed("no answer")
    text = gauge.text(now + timedelta(minutes=12))
    expect("unknown" in text and "42" in text and "12" in text,
           f"12 minutes after 42% it should say unknown, 42 and 12, but shows {text!r}")
    gauge.good(0, now)
    expect(gauge.text(now) == "0% used", f"a real 0 is a value too, but the screen shows {gauge.text(now)!r}")


# ---- the runner -------------------------------------------------------------

CHECKS = {name[6:]: run for name, run in list(globals().items()) if name.startswith("check_")}


def run_one(folder, name):
    """In a process of its own: runs one check. Exit code 0 means that it passed."""
    sys.path.insert(0, str(LAB / folder))
    try:
        asyncio.run(CHECKS[name]())
    except AssertionError as problem:
        print(problem)
        return 1
    except Exception as problem:
        print(f"{type(problem).__name__}: {problem}")
        return 1
    return 0


def main():
    if len(sys.argv) not in (2, 3) or not (LAB / sys.argv[1] / "ask.py").exists() or sys.argv[2:] and sys.argv[2] not in CHECKS:
        sys.exit(__doc__ + "\nThe checks: " + ", ".join(CHECKS))
    folder, failed = sys.argv[1], 0
    for name in sys.argv[2:] or CHECKS:
        with tempfile.TemporaryDirectory() as place:
            # The result goes into a file and not into a pipe: a file has no end to wait for.
            output, seen = pathlib.Path(place, "output"), pathlib.Path(place, "notes")
            seen.touch()
            with output.open("w") as out:
                child = subprocess.Popen([sys.executable, __file__, folder, name], stdout=out, stderr=out,
                                         env={**os.environ, "QUOTA_NOTES": str(seen), "ONE_CHECK": "1"})
                try:
                    good = child.wait(15) == 0
                    hint = output.read_text().strip()
                except subprocess.TimeoutExpired:
                    child.kill()
                    child.wait()
                    good, hint = False, "it was still not finished after 15 s"
        failed += not good
        print(f"[{'PASS' if good else 'FAIL'}] {name:9} {CHECKS[name].__doc__}", flush=True)
        if not good:
            print(f"                 {hint}", flush=True)
    print(f"\n{failed} of {len(sys.argv[2:] or CHECKS)} checks failed." if failed else "\nALL CHECKS PASSED")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(run_one(*sys.argv[1:3]) if os.environ.get("ONE_CHECK") else main())

#!/usr/bin/env python3
"""A small screen program with a clock. Watch the clock while it asks the quota tool.

  python3 watch.py starter slow          FOLDER, then a behaviour of fake_quota.py

It prints a dot every 0.1 seconds. Dots that don't come are a frozen window.
"""
import asyncio
import pathlib
import sys
import time
from datetime import datetime

LAB = pathlib.Path(__file__).resolve().parent


async def clock(gaps):
    """The part of the program that must never stop."""
    last = time.monotonic()
    while True:
        await asyncio.sleep(0.1)
        now = time.monotonic()
        gaps.append(now - last)
        print("." if now - last < 0.5 else f"[frozen for {now - last:.1f} s]", end="", flush=True)
        last = now


async def main(behaviour):
    import ask
    import reading
    gaps, gauge = [], reading.Gauge()
    ticking = asyncio.ensure_future(clock(gaps))
    await asyncio.sleep(0.5)
    start = time.monotonic()
    tool = [sys.executable, str(LAB / "fake_quota.py"), behaviour]
    await reading.refresh(ask.ask, tool, gauge, 1, datetime.now())
    took = time.monotonic() - start
    await asyncio.sleep(0.5)
    ticking.cancel()
    print(f"\nscreen shows : {gauge.text(datetime.now())}")
    print(f"asking took  : {took:.1f} s (the limit for one question is 1 s)")
    print(f"longest pause: {max(gaps):.1f} s")


if __name__ == "__main__":
    if len(sys.argv) != 3 or not (LAB / sys.argv[1] / "ask.py").exists():
        sys.exit(__doc__)
    sys.path.insert(0, str(LAB / sys.argv[1]))
    asyncio.run(main(sys.argv[2]))

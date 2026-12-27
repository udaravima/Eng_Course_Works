#!/usr/bin/env python3
"""A pretend command-line tool that says how much of a print quota is used.

  python3 fake_quota.py BEHAVIOUR --version      prints "quota 2.10.1"
  python3 fake_quota.py BEHAVIOUR report         prints "Print quota: 42% used, resets Jan 2, 03:00"

The first word chooses how it misbehaves. A real tool has no such word.

  good      answers and ends
  empty     ends without an answer
  slow      never answers
  helper    answers and ends, but leaves a helper behind that keeps the output open
  stuck     like helper, but never answers
  escaped   like stuck, and the helper has left the family (a session of its own)
  old       version 2.9.4: it doesn't know "report" and opens a window instead
  changed   answers in a new format

"Never" is 5 seconds here, so that nothing stays on your computer for long. If the
variable QUOTA_NOTES names a file, the process numbers are written into it.
"""
import os
import subprocess
import sys
import time

NEVER = 5   # seconds


def note(word):
    if os.environ.get("QUOTA_NOTES"):
        with open(os.environ["QUOTA_NOTES"], "a") as notes:
            notes.write(f"{word} {os.getpid()}\n")


def leave_helper(own_session=False):
    # The helper inherits our output. That is all it takes.
    subprocess.Popen([sys.executable, __file__, "--helper"], start_new_session=own_session)


def main():
    behaviour, question = sys.argv[1], sys.argv[-1]
    note(behaviour if behaviour != "--helper" else "helper")
    if behaviour == "--helper":
        time.sleep(NEVER)
        return
    if question == "--version":
        print("quota 2.9.4" if behaviour == "old" else "quota 2.10.1")
        return
    if behaviour == "old":
        note("window")
        print("Welcome to quota! Click anywhere to begin.", flush=True)
        time.sleep(NEVER)
        return
    if behaviour in ("helper", "stuck", "escaped"):
        leave_helper(own_session=behaviour == "escaped")
        time.sleep(0.3)         # time for the helper to start
    if behaviour in ("slow", "stuck", "escaped"):
        time.sleep(NEVER)
        return
    print("Checking your account ...")
    if behaviour == "empty":
        sys.exit(3)
    if behaviour == "changed":
        print("Print quota: plenty left")
    else:
        print("Print quota: 42% used, resets Jan 2, 03:00")


if __name__ == "__main__":
    main()

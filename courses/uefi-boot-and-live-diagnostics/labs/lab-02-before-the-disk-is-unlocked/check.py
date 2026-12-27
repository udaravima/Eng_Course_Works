#!/usr/bin/env python3
"""Checks one folder of this lab from start to finish.

  python3 check.py starter       your own work
  python3 check.py solution      the reference

It builds the folder, starts the test machine, types a wrong passphrase, types the
right one, and reads what the machine prints. It takes about 15 seconds with
/dev/kvm and about 30 seconds without it.
"""
import gzip
import os
import pathlib
import re
import select
import subprocess
import sys
import time

LAB = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(LAB / "tools"))
import machine  # noqa: E402

QUESTION = r"Passphrase for testdisk: "
# With the end of the line: output arrives in pieces, and "process 8" may be the first
# half of "process 83".
BEAT = r"HEARTBEAT (\d+) from process (\d+)\n"
SECRET = b"lab-secret-4711"
results = []


def report(good, what, hint=""):
    results.append(good)
    print(f"[{'PASS' if good else 'FAIL'}] {what}" + ("" if good or not hint else f"\n       {hint}"), flush=True)
    return good


class Machine:
    """The test machine, with everything it has printed so far in self.text."""

    def __init__(self, folder):
        self.text = ""
        self.process = subprocess.Popen(machine.command(folder), stdin=subprocess.PIPE,
                                        stdout=subprocess.PIPE, stderr=subprocess.STDOUT)

    def read(self):
        """Adds what the machine has printed. Says False when the machine has ended."""
        if select.select([self.process.stdout], [], [], 0.2)[0]:
            new = os.read(self.process.stdout.fileno(), 65536)
            self.text += new.decode(errors="replace").replace("\r", "")
            return bool(new)
        return True

    def wait(self, enough, seconds):
        """Reads until enough(text) is true. Gives up at the time limit or at the end."""
        end = time.monotonic() + seconds
        while not enough(self.text):
            if time.monotonic() > end or not self.read():
                return bool(enough(self.text))
        return True

    def type(self, line):
        self.process.stdin.write(line.encode() + b"\n")
        self.process.stdin.flush()

    def end(self):
        if self.process.poll() is None:
            self.process.kill()
        self.process.wait()


def beats(text):
    return [(int(number), int(process)) for number, process in re.findall(BEAT, text)]


def rising(found):
    """One process, and each number is one more than the number before it."""
    return len({process for _, process in found}) == 1 and all(
        after[0] == before[0] + 1 for before, after in zip(found, found[1:]))


def boot(m):
    # The first start may take a while on a computer without /dev/kvm.
    if not report(m.wait(lambda text: re.search(QUESTION, text), 60), "the passphrase question comes",
                  "Look at work/early-*/etc/crypttab. Which disks are on the list? (Step 2)"):
        return
    m.wait(lambda text: len(beats(text)) >= 3, 6)
    before = beats(m.text)
    running = report(len(before) >= 3 and rising(before), "the heartbeat counts while nobody has typed anything",
                     "Write early/heartbeat and early/start.d/heartbeat. (Step 3)")

    m.type("wrong")
    asked_again = m.wait(lambda text: len(re.findall(QUESTION, text)) >= 2, 20)
    count = len(beats(m.text))
    m.wait(lambda text: len(beats(text)) >= count + 2, 6 if running else 0)
    after = beats(m.text)
    report(running and asked_again and len(after) >= count + 2 and rising(after),
           "a wrong passphrase changes nothing: the same process counts on",
           "The heartbeat must not end or start again when the question is repeated. (Step 4)")

    m.type("test")
    m.wait(lambda text: "REAL system ends" in text, 30)
    early, started, real = m.text.partition("REAL system started")
    report(bool(started), "the right passphrase starts the real system")
    report(running and "HEARTBEAT stopped after" in early, "the heartbeat says goodbye before the real system starts",
           "Write the trap in early/heartbeat, and early/stop.d/heartbeat. (Step 5)")
    leftovers = sorted(set(re.findall(r"REAL leftover[^\n]*", real)))
    report(running and "REAL no program from the early system is left" in real and not beats(real),
           "nothing from the early system is left in the real system",
           "; ".join(leftovers) or "Without a running heartbeat this proves nothing yet.")


def main():
    if len(sys.argv) != 2 or not (LAB / sys.argv[1] / "early").is_dir():
        sys.exit(__doc__)
    folder = sys.argv[1]
    if subprocess.run([LAB / "tools" / "build.sh", folder], cwd=LAB).returncode:
        sys.exit("The build failed. The lines above say why.")
    m = Machine(folder)
    try:
        boot(m)
    finally:
        m.end()
        log = LAB / "work" / f"last-{folder}.log"
        log.write_text(m.text)
    archive = gzip.decompress((LAB / "work" / f"initrd-{folder}").read_bytes())
    disk = (LAB / "work" / f"disk-{folder}").read_bytes()
    report(SECRET not in archive and SECRET not in disk and "REAL secret was found" in m.text,
           "the secret can be read only after the right passphrase",
           "Move etc/lab-secret from early/ to disk/. (Step 6)")
    good = all(results)
    print("\nALL CHECKS PASSED" if good else f"\nNOT READY YET. Everything the machine printed is in work/{log.name}")
    return 0 if good else 1


if __name__ == "__main__":
    sys.exit(main())

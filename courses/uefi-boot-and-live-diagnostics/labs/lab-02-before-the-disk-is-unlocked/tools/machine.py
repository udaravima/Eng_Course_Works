#!/usr/bin/env python3
"""Starts the test machine. It is a window into a virtual computer: nothing in it can
reach your own disks.

  tools/machine.py starter                 you type the passphrase yourself ("test")
  tools/machine.py starter --memory 256    the same with 256 MB of memory

To leave before it ends by itself, press Ctrl-A, let go, and press X.
"""
import argparse
import os
import pathlib
import sys

LAB = pathlib.Path(__file__).resolve().parent.parent
WORK = LAB / "work"


def command(folder, memory=512):
    """The words that start the machine for one folder of the lab."""
    options = " ".join(line for line in (LAB / folder / "kernel-options").read_text().splitlines()
                       if not line.startswith("#"))
    return [
        "qemu-system-x86_64",
        # The fast way if /dev/kvm can be used, and the slow way otherwise.
        "-accel", "kvm", "-accel", "tcg", "-cpu", "max",
        "-m", str(memory), "-nographic", "-no-reboot", "-nic", "none",
        "-kernel", str(WORK / "kernel"), "-initrd", str(WORK / f"initrd-{folder}"),
        "-drive", f"file={WORK / f'disk-{folder}'},if=virtio,format=raw",
        # panic=-1 and -no-reboot: the machine ends when the kernel gives up.
        "-append", f"console=ttyS0 loglevel=4 panic=-1 root=/dev/mapper/testdisk {options}",
    ]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("folder", choices=["starter", "solution"])
    parser.add_argument("--memory", type=int, default=512, help="in MB, at most 1024")
    arguments = parser.parse_args()
    if not (WORK / f"initrd-{arguments.folder}").exists():
        sys.exit(f"Build it first: tools/build.sh {arguments.folder}")
    words = command(arguments.folder, min(arguments.memory, 1024))
    os.execvp(words[0], words)

"""Lab 06: everything around the menu's brain. You don't need to change this file.

It plays the caller, the voice, the clock and the note of wrong tries, so that
no telephone rings:

    python3 phone.py starter right          one call, with your menu.py
    python3 phone.py solution --list        the calls you can choose from
    python3 phone.py solution --attack      one day of guessing, in a moment

All people, numbers, PINs and limits are invented.
"""
from __future__ import annotations

import hashlib
import hmac
import importlib
import pathlib
import sys

HERE = pathlib.Path(__file__).resolve().parent

SILENCE_SECONDS = 8         # no key for so long after the voice ended: "silence"
CALL_SECONDS = 120          # no call may last longer: "time_up"
KEY_SECONDS = 0.5           # the simulated caller presses two keys a second
HASH_ROUNDS = 1_000         # far too few for real life; it keeps the lab quick

TEXTS = {
    "greeting": "Hello, this is the house. Please type your PIN and finish with the hash key.",
    "stranger": "Sorry, I don't know this phone.",
    "closed": "This menu is closed for you at the moment.",
    "wrong": "That wasn't right. Once more, please.",
    "wrong_last": "That wasn't right either.",
    "report": "The main line works. The spare line works too.",
    "choices": "One: the house report. Two: restart the internet box. Zero: finish.",
    "not_yours": "You can't do that from this phone.",
    "warning": "This cuts the internet and this phone line for some minutes. "
               "If you're sure, type your PIN again, and hash. To go back, press the star key.",
    "back": "All right, nothing was done.",
    "nothing_done": "That wasn't right. I haven't restarted anything.",
    "accepted": "All right. I'll restart the box after this call.",
    "goodbye": "Goodbye.",
}


class Person:
    """One person who may use the menu. The PIN itself is never kept."""

    def __init__(self, name, phone, pin, trusted=False):
        self.name, self.phone = name, phone
        self.trusted = trusted      # may restart the box
        self.compared = 0           # how often a PIN was compared (for the tests)
        self._salt = name.encode()  # simplified: a real salt is random
        self._hash = self._scramble(pin)

    def _scramble(self, pin):
        return hashlib.pbkdf2_hmac("sha256", pin.encode(), self._salt, HASH_ROUNDS)

    def pin_is(self, pin):
        self.compared += 1
        return hmac.compare_digest(self._scramble(pin), self._hash)


class Notes:
    """The note of wrong tries: name -> (wrong tries in a row, locked until).

    It stands for a small file. It can be full or damaged, and then both
    functions raise OSError, just like a real file would.
    """

    def __init__(self, places=12, damaged=False):
        self.places, self.damaged, self._notes = places, damaged, {}

    def read(self, name):
        if self.damaged:
            raise OSError("the note can't be read")
        return self._notes.get(name, (0, 0))

    def write(self, name, wrong, locked_until):
        if self.damaged:
            raise OSError("the note can't be written")
        if name not in self._notes and len(self._notes) >= self.places:
            raise OSError("no place left in the note")
        self._notes[name] = (wrong, locked_until)


def make_people():
    return [
        Person("Alex", "+1-555-0101", "48213", trusted=True),
        Person("Sam", "+1-555-0102", "90576"),
        Person("Kim", "", "27419", trusted=True),       # no phone written down yet
    ]


class Call:
    """One simulated call. The menu's brain decides, this class carries it out."""

    def __init__(self, menu, people, book, number, now=0.0):
        self.menu, self.book, self.now, self.began = menu, book, now, now
        self.lines, self.said, self.after_call = [], [], []
        self.over = False
        self.person = menu.find_person(people, number)
        self.note(f"rings   {number or 'number hidden'}")
        locked = self.person is not None and book.locked(self.person.name, now)
        self.state, actions = menu.start(self.person, locked)
        self.carry_out(actions)

    def note(self, text):
        self.lines.append(f"{self.now - self.began:6.1f} s  {text}")

    def carry_out(self, actions):
        for what, *more in actions:
            if what == "say":
                self.said.append(more[0])
                self.note(f"says    {TEXTS[more[0]]}")
                self.now += len(TEXTS[more[0]]) / 15        # about 15 letters a second
            elif what == "check":
                result = self.book.check(self.person, more[0], self.now)
                self.send(("checked", result))
            elif what == "after_call":
                self.after_call.append(more[0])
            elif what == "hang_up":
                self.over = True
                self.note("hangs up")

    def send(self, event):
        self.note("event   " + self.menu.log_line(event))
        self.state, actions = self.menu.step(self.state, event)
        self.carry_out(actions)

    def play(self, script):
        """Words: keys to press ("48213#"), "wait" (say nothing), "hangup"."""
        for word in script.split() + ["wait"] * 3:      # in the end the caller falls silent
            for event in [("key", k) for k in word] if word not in ("wait", "hangup") else [word]:
                if self.over:
                    break
                if event == "hangup":
                    self.note("the caller hangs up")
                    self.state, _ = self.menu.step(self.state, ("hangup",))
                    self.over = True
                    break
                self.now += SILENCE_SECONDS if event == "wait" else KEY_SECONDS
                if self.now - self.began >= CALL_SECONDS:
                    self.send(("time_up",))
                else:
                    self.send(("silence",) if event == "wait" else event)
        for action in self.after_call:
            self.note(f"after the call: {action}")
        return self


CALLS = {
    "right": ("+1-555-0101", "48213# 1 0"),
    "restart": ("+1-555-0101", "48213# 2 48213#"),
    "second-thoughts": ("+1-555-0101", "48213# 2 * 0"),
    "hangs-up-early": ("+1-555-0101", "48213# 2 482 hangup"),
    "typo": ("+1-555-0101", "499* 48213# 0"),
    "wrong": ("+1-555-0101", "11223# 33445#"),
    "sams-pin-on-alexs-phone": ("+1-555-0101", "90576# hangup"),
    "not-allowed": ("+1-555-0102", "90576# 2 0"),
    "falls-asleep": ("+1-555-0101", "482 wait wait"),
    "hidden": (None, "27419#"),
    "stranger": ("+1-555-0199", "48213#"),
}


class NoLock:
    """What happens without a lock: every guess is compared."""

    def locked(self, name, now):
        return False

    def check(self, person, pin, now):
        return "ok" if person.pin_is(pin) else "wrong"


def attack(menu, book, seconds=24 * 3600):
    """Somebody fakes Alex's number and guesses all day. How many guesses count?"""
    people = make_people()
    alex, now, guess = people[0], 0.0, 0
    while now < seconds:
        call = Call(menu, people, book, alex.phone, now)
        for _ in range(menu.TRIES_PER_CALL):
            if not call.over:
                for key in f"{guess % 40000:05d}#":     # never reaches the right PIN
                    call.now += KEY_SECONDS
                    call.send(("key", key))
                guess += 1
        now = call.now + 5                              # five seconds to dial again
    return alex.compared


def main(args):
    if not args or args[0] not in ("starter", "solution"):
        print(__doc__)
        return 1
    sys.path.insert(0, str(HERE / args[0]))
    menu = importlib.import_module("menu")
    what = args[1] if len(args) > 1 else "right"
    if what == "--list":
        for name, (number, script) in CALLS.items():
            print(f"{name:25} {number or 'number hidden':15} {script}")
    elif what == "--attack":
        for text, book in (("no lock at all", NoLock()),
                           ("your lock", menu.LockBook(Notes())),
                           ("your lock, note full", menu.LockBook(Notes(places=0)))):
            count = attack(menu, book)
            print(f"{text:22}{count:6,} guesses compared in one day = "
                  f"{count / 100_000:.2%} of all 100,000 PINs")
    elif what in CALLS:
        number, script = CALLS[what]
        call = Call(menu, make_people(), menu.LockBook(Notes()), number)
        print("\n".join(call.play(script).lines))
    else:
        print(f"no call named {what}; try --list")
        return 1
    return 0


if __name__ == "__main__":
    sys.dont_write_bytecode = True
    sys.exit(main(sys.argv[1:]))

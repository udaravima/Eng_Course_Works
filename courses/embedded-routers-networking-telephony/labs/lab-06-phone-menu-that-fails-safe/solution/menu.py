"""Lab 06 Solution: the brain of a phone menu that fails safe.

Nothing in here rings, speaks, sleeps or looks at a clock. An event goes in, and
a new state and a list of actions come out. phone.py carries the actions out.
"""
from __future__ import annotations

from dataclasses import dataclass, field, replace

TRIES_PER_CALL = 2          # wrong PINs before the call ends
LOCK_AFTER = 4              # wrong PINs in a row for one person, over all calls
LOCK_SECONDS = 30 * 60
MAX_TYPED = 12              # what we keep of a much too long entry

PIN, MENU, CONFIRM, OVER = "PIN", "MENU", "CONFIRM", "OVER"


@dataclass(frozen=True)     # frozen: nobody can change a state by accident
class State:
    where: str = PIN
    trusted: bool = False       # may this person restart the box?
    typed: str = field(default="", repr=False)      # repr=False: print() must not show a PIN
    checking: bool = False      # a PIN is being checked, the answer isn't here yet
    wrong: int = 0              # wrong PINs in this call
    reminded: bool = False      # the caller was silent once already


# ---- Step 1: who is calling? -------------------------------------------------

def plain(number):
    """'+1 555-0101' -> '+15550101'. A hidden number (None, '', 'Anonymous') -> ''."""
    return "".join(c for c in number or "" if c in "+0123456789")


def find_person(people, number):
    wanted = plain(number)
    if not wanted:                      # hidden: must not match an empty phone field
        return None
    for person in people:
        if plain(person.phone) == wanted:
            return person
    return None


# ---- Step 2: typing ----------------------------------------------------------

def log_line(event):
    what, *more = event
    if what == "key":
        return "key ?"                  # every key looks the same, * and # too
    return " ".join([what, *more])


def on_typing(state, key):
    if state.checking:
        return state, []
    if key == "#":
        if not state.typed:
            return state, []
        return replace(state, typed="", checking=True), [("check", state.typed)]
    if key == "*":
        if state.typed or state.where == PIN:
            return replace(state, typed=""), []
        return replace(state, where=MENU), [("say", "back"), ("say", "choices")]
    # Too many digits are cut at MAX_TYPED, which is longer than any PIN. So the
    # entry stays wrong. Cut at five, and 48213999 would pass as 48213.
    return replace(state, typed=(state.typed + key)[:MAX_TYPED]), []


# ---- Step 3: the lock --------------------------------------------------------

class LockBook:
    """Counts wrong PINs for each person, over all calls."""

    def __init__(self, notes):
        self.notes = notes

    def locked(self, name, now):
        try:
            _, until = self.notes.read(name)
        except OSError:
            return True                 # can't count means can't let anybody try
        return now < until

    def check(self, person, pin, now):
        if self.locked(person.name, now):
            return "locked"             # also for the right PIN
        try:
            wrong, until = self.notes.read(person.name)
            wrong = 1 if until else wrong + 1       # an old lock is over: count anew
            until = now + LOCK_SECONDS if wrong >= LOCK_AFTER else 0
            # First write the try down, then compare. If writing fails, nobody
            # has learned whether the PIN was right.
            self.notes.write(person.name, wrong, until)
            if person.pin_is(pin):
                self.notes.write(person.name, 0, 0)
                return "ok"
        except OSError:
            return "locked"
        return "locked" if until else "wrong"


# ---- Step 4: the menu, and the PIN again before the risky action ---------------

def on_menu_key(state, key):
    if key == "1":
        return state, [("say", "report"), ("say", "choices")]
    if key == "2" and state.trusted:
        return replace(state, where=CONFIRM), [("say", "warning")]
    if key == "2":
        return state, [("say", "not_yours"), ("say", "choices")]
    if key == "0":
        return goodbye(state)
    return state, [("say", "choices")]


def on_checked(state, result):
    if not state.checking:              # nobody asked: a late or stray answer
        return state, []
    state = replace(state, checking=False)
    if result == "ok" and state.where == PIN:
        return replace(state, where=MENU), [("say", "choices")]
    if result == "ok":
        return goodbye(state, "accepted", ("after_call", "restart"))
    if result != "wrong":               # "locked", or an answer we don't know
        return goodbye(state, "closed")
    state = replace(state, wrong=state.wrong + 1)
    if state.wrong >= TRIES_PER_CALL:
        return goodbye(state, "wrong_last")
    if state.where == PIN:
        return state, [("say", "wrong")]
    return replace(state, where=MENU), [("say", "nothing_done"), ("say", "choices")]


# ---- Step 5: silence -----------------------------------------------------------

def on_silence(state):
    if state.reminded:
        return goodbye(state)
    prompt = {PIN: "greeting", MENU: "choices", CONFIRM: "warning"}[state.where]
    # The caller hears "type your PIN" again and starts again, so we do, too.
    return replace(state, reminded=True, typed=""), [("say", prompt)]


# ---- Given: the way in, the way out, and who handles which event ----------------

def start(person, locked):
    """The first state and the first actions of a call."""
    if person is None:
        return goodbye(State(), "stranger")
    if locked:
        return goodbye(State(), "closed")
    return State(trusted=person.trusted), [("say", "greeting")]


def goodbye(state, say=None, *extra):
    """The only way out. Every call ends here."""
    first = [("say", say)] if say else []
    ended = replace(state, where=OVER, typed="", checking=False)
    return ended, [*extra, *first, ("say", "goodbye"), ("hang_up",)]


def step(state, event):
    """One event in, a new state and a list of actions out."""
    if state.where == OVER:              # after the end nothing happens any more
        return state, []
    what, *more = event
    if what == "key":
        state = replace(state, reminded=False)
        if state.where == MENU:
            return on_menu_key(state, more[0])
        return on_typing(state, more[0])
    if what == "checked":
        return on_checked(state, more[0])
    if what == "silence":
        return on_silence(state)
    if what == "time_up":
        return goodbye(state)
    if what == "hangup":
        return replace(state, where=OVER, typed="", checking=False), []
    raise ValueError(f"unknown event {what}")

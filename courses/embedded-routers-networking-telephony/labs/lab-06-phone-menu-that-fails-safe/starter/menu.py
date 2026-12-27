"""Lab 06 Starter: the brain of a phone menu that fails safe.

Nothing in here rings, speaks, sleeps or looks at a clock. An event goes in, and
a new state and a list of actions come out. phone.py carries the actions out.

Write the functions marked TODO, step by step. After each step, run its tests.
Start by reading start(), goodbye() and step() at the end. They are finished,
and they show the style: `replace(state, typed="")` makes a new state that is
like the old one, with `typed` changed. Nothing is ever changed in place.

The events:   ("key", "5")  ("checked", "ok")  ("silence",)  ("time_up",)  ("hangup",)
The actions:  ("say", name of a text)      the texts are in phone.py
              ("check", "48213")           compare this PIN; a "checked" event follows
              ("after_call", "restart")    do this once the call is over
              ("hang_up",)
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
    """Return the person whose phone this is, or None.

    Compare plain(number) with plain(person.phone). The whole number must fit.
    Trap: a hidden number is '', and so is the phone of somebody who has none.
    """
    raise NotImplementedError("TODO step 1")


# ---- Step 2: typing ----------------------------------------------------------

def log_line(event):
    """One line for the log: "silence", "checked wrong", and "key ?" for EVERY key."""
    raise NotImplementedError("TODO step 2")


def on_typing(state, key):
    """A key while the caller types a PIN (state.where is PIN or CONFIRM).

    Return (new state, list of actions).
    - While state.checking is True: ignore every key.
    - "#": nothing typed: ignore it. Otherwise ask for ("check", what was typed),
      set checking, and wipe typed.
    - "*": forget what was typed. If nothing was typed and we are in CONFIRM:
      go to MENU, say "back" and "choices".
    - A digit: add it to typed. Keep at most MAX_TYPED digits. (Why not five?)
    """
    raise NotImplementedError("TODO step 2")


# ---- Step 3: the lock --------------------------------------------------------

class LockBook:
    """Counts wrong PINs for each person, over all calls."""

    def __init__(self, notes):
        self.notes = notes

    def locked(self, name, now):
        """True while this person is locked out. `now` is a running time in seconds.

        self.notes.read(name) gives (wrong tries in a row, locked until). It
        raises OSError if the note is damaged. Then the answer is True.
        """
        raise NotImplementedError("TODO step 3")

    def check(self, person, pin, now):
        """Return "ok", "wrong" or "locked".

        1. Locked? Then "locked", without comparing anything.
        2. Read the count. If there is an old lock that is over, count anew.
        3. Add one wrong try and WRITE IT DOWN with self.notes.write(name, wrong,
           locked until). From LOCK_AFTER on, locked until = now + LOCK_SECONDS.
           Otherwise it's 0.
        4. Only now compare: person.pin_is(pin). If it's right, write (0, 0).
        5. An OSError anywhere means "locked". So does the try that sets the lock.
        """
        raise NotImplementedError("TODO step 3")


# ---- Step 4: the menu, and the PIN again before the risky action ---------------

def on_menu_key(state, key):
    """A key in the MENU. Return (new state, list of actions).

    "1": say "report", then "choices".
    "2": if state.trusted: go to CONFIRM and say "warning".
         Otherwise say "not_yours", then "choices".
    "0": goodbye(state).      Any other key: say "choices".
    """
    raise NotImplementedError("TODO step 4")


def on_checked(state, result):
    """The answer to a "check": "ok", "wrong" or "locked".

    - Nobody asked (state.checking is False): change nothing, do nothing.
    - "ok" in PIN: go to MENU, say "choices".
    - "ok" in CONFIRM: goodbye(state, "accepted", ("after_call", "restart")).
    - "wrong": count it in state.wrong. At TRIES_PER_CALL: goodbye(state,
      "wrong_last"). Before that: in PIN say "wrong"; in CONFIRM go back to
      MENU, say "nothing_done" and "choices".
    - "locked", and any answer you don't know: goodbye(state, "closed").
    Set checking back to False.
    """
    raise NotImplementedError("TODO step 4")


# ---- Step 5: silence -----------------------------------------------------------

def on_silence(state):
    """The caller has pressed nothing for a while.

    The first time: set reminded, wipe typed, and say the prompt of the place
    we're in again (PIN "greeting", MENU "choices", CONFIRM "warning").
    The second time in a row: goodbye(state). step() sets reminded back at
    every key.
    """
    raise NotImplementedError("TODO step 5")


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

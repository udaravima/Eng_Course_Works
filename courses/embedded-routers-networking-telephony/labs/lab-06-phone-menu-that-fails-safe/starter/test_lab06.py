"""Automated checkpoint tests for Lab 06. No telephone rings.

All steps:   python3 test_lab06.py
One step:    python3 test_lab06.py TestStep1Caller
"""
import pathlib
import random
import sys
import unittest

HERE = pathlib.Path(__file__).resolve().parent
sys.dont_write_bytecode = True
sys.path.insert(0, str(HERE.parent))    # for phone.py

import menu
import phone
from menu import OVER, CONFIRM, MENU, PIN, State

KNOWN_NUMBER = "+1-555-0101"
CHECKING = State(checking=True, trusted=True)


def said(actions):
    return [more[0] for what, *more in actions if what == "say"]


def kinds(actions):
    return [action[0] for action in actions]


def type_keys(state, keys):
    """Presses the keys one after the other. Returns the state and all actions."""
    actions = []
    for key in keys:
        state, more = menu.on_typing(state, key)
        actions += more
    return state, actions


class TestStep1Caller(unittest.TestCase):
    def setUp(self):
        self.people = phone.make_people()

    def test_finds_a_person_by_number(self):
        self.assertEqual(menu.find_person(self.people, KNOWN_NUMBER).name, "Alex")

    def test_the_way_a_number_is_written_does_not_matter(self):
        self.assertEqual(menu.find_person(self.people, "+1 (555) 0102").name, "Sam")

    def test_stranger(self):
        self.assertIsNone(menu.find_person(self.people, "+1-555-0199"))

    def test_the_whole_number_must_fit(self):
        self.assertIsNone(menu.find_person(self.people, "0101"))
        self.assertIsNone(menu.find_person(self.people, "+1-555-01010"))

    def test_a_hidden_number_is_nobody(self):
        # Kim has no phone written down. A hidden caller must not become Kim.
        for hidden in (None, "", "Anonymous"):
            self.assertIsNone(menu.find_person(self.people, hidden), repr(hidden))


class TestStep2Typing(unittest.TestCase):
    def test_five_digits_and_hash_ask_for_a_check(self):
        state, actions = type_keys(State(), "48213#")
        self.assertEqual(actions, [("check", "48213")])
        self.assertTrue(state.checking)
        self.assertEqual(state.typed, "", "wipe the PIN once it's handed over")

    def test_star_starts_again(self):
        _, actions = type_keys(State(), "499*48213#")
        self.assertEqual(actions, [("check", "48213")])

    def test_hash_alone_is_not_a_try(self):
        state, actions = type_keys(State(), "#")
        self.assertEqual((state, actions), (State(), []))

    def test_too_many_digits_stay_wrong(self):
        _, actions = type_keys(State(), "48213" + "9" * 40 + "#")
        self.assertEqual(kinds(actions), ["check"])
        self.assertNotEqual(actions[0][1], "48213")
        self.assertLessEqual(len(actions[0][1]), menu.MAX_TYPED)

    def test_keys_during_a_check_are_ignored(self):
        state, actions = type_keys(State(), "48213#99#*")
        self.assertEqual(actions, [("check", "48213")])
        self.assertTrue(state.checking)

    def test_star_with_nothing_typed_leads_back_from_the_warning(self):
        state, actions = type_keys(State(where=CONFIRM), "48**")
        self.assertEqual(state.where, MENU)
        self.assertEqual(said(actions), ["back", "choices"])

    def test_no_key_can_be_read_in_the_log(self):
        self.assertEqual({menu.log_line(("key", k)) for k in "0123456789*#"}, {"key ?"})
        self.assertEqual(menu.log_line(("checked", "wrong")), "checked wrong")
        self.assertEqual(menu.log_line(("silence",)), "silence")


class TestStep3Lock(unittest.TestCase):
    def setUp(self):
        self.alex, self.sam, _ = phone.make_people()
        self.notes = phone.Notes()
        self.book = menu.LockBook(self.notes)

    def guess(self, times, now=1000.0):
        return [self.book.check(self.alex, "00000", now) for _ in range(times)]

    def test_right_and_wrong(self):
        self.assertEqual(self.book.check(self.alex, "48213", 1000.0), "ok")
        self.assertEqual(self.book.check(self.alex, "48214", 1000.0), "wrong")

    def test_the_fourth_wrong_pin_in_a_row_locks(self):
        self.assertEqual(self.guess(4), ["wrong", "wrong", "wrong", "locked"])
        self.assertTrue(self.book.locked("Alex", 1001.0))
        self.assertFalse(self.book.locked("Sam", 1001.0))

    def test_the_right_pin_does_not_open_a_lock(self):
        self.guess(4)
        compared = self.alex.compared
        self.assertEqual(self.book.check(self.alex, "48213", 1010.0), "locked")
        self.assertEqual(self.alex.compared, compared, "don't even compare while it's locked")

    def test_a_right_pin_sets_the_count_back(self):
        self.guess(3)
        self.assertEqual(self.book.check(self.alex, "48213", 1000.0), "ok")
        self.assertEqual(self.guess(3), ["wrong"] * 3)

    def test_the_lock_ends_and_the_count_starts_anew(self):
        self.guess(4)
        later = 1000.0 + menu.LOCK_SECONDS
        self.assertTrue(self.book.locked("Alex", later - 1))
        self.assertFalse(self.book.locked("Alex", later))
        self.assertEqual(self.guess(4, later), ["wrong", "wrong", "wrong", "locked"])

    def test_two_calls_at_once_share_one_count(self):
        # The second call began while everything was still open.
        one = phone.Call(menu, [self.alex], self.book, KNOWN_NUMBER, 1000.0)
        two = phone.Call(menu, [self.alex], self.book, KNOWN_NUMBER, 1000.0)
        for call, pin in ((one, "00000#"), (two, "00001#"), (one, "00002#")):
            for key in pin:
                call.send(("key", key))
        three = phone.Call(menu, [self.alex], self.book, KNOWN_NUMBER, 1000.0)
        for key in "00003#":
            three.send(("key", key))
        for key in "48213#":
            two.send(("key", key))
        self.assertTrue(two.over)
        self.assertEqual(two.said[-2:], ["closed", "goodbye"])

    def test_a_damaged_note_lets_nobody_in(self):
        book = menu.LockBook(phone.Notes(damaged=True))
        self.assertTrue(book.locked("Alex", 1000.0))
        self.assertEqual(book.check(self.alex, "48213", 1000.0), "locked")

    def test_a_full_note_lets_nobody_in(self):
        # Alex isn't in the note yet, and there's no place left to count Alex's tries.
        full = phone.Notes(places=1)
        full.write("Sam", 1, 0)
        book = menu.LockBook(full)
        self.assertEqual(book.check(self.alex, "00000", 1000.0), "locked")
        self.assertEqual(book.check(self.alex, "48213", 1000.0), "locked")
        self.assertEqual(self.alex.compared, 0, "count first, then compare")


class TestStep4Menu(unittest.TestCase):
    def test_the_right_pin_opens_the_menu(self):
        state, actions = menu.on_checked(CHECKING, "ok")
        self.assertEqual((state.where, state.checking), (MENU, False))
        self.assertEqual(actions, [("say", "choices")])

    def test_the_second_wrong_pin_ends_the_call(self):
        state, actions = menu.on_checked(CHECKING, "wrong")
        self.assertEqual((state.where, said(actions)), (PIN, ["wrong"]))
        state, _ = type_keys(state, "00000#")
        state, actions = menu.on_checked(state, "wrong")
        self.assertEqual(state.where, OVER)
        self.assertEqual(actions, [("say", "wrong_last"), ("say", "goodbye"), ("hang_up",)])

    def test_locked_or_unknown_answers_end_the_call(self):
        for answer in ("locked", "", None, "OK", "maybe"):
            for where in (PIN, CONFIRM):
                state, actions = menu.on_checked(State(where=where, checking=True), answer)
                self.assertEqual(state.where, OVER, repr(answer))
                self.assertEqual(said(actions), ["closed", "goodbye"])

    def test_an_answer_nobody_asked_for_does_nothing(self):
        for where in (PIN, MENU, CONFIRM):
            state = State(where=where, trusted=True)
            self.assertEqual(menu.on_checked(state, "ok"), (state, []))

    def test_menu_keys(self):
        state = State(where=MENU)
        self.assertEqual(menu.on_menu_key(state, "1"), (state, [("say", "report"), ("say", "choices")]))
        self.assertEqual(menu.on_menu_key(state, "7"), (state, [("say", "choices")]))
        ended, actions = menu.on_menu_key(state, "0")
        self.assertEqual((ended.where, actions), (OVER, [("say", "goodbye"), ("hang_up",)]))

    def test_restart_needs_permission(self):
        state, actions = menu.on_menu_key(State(where=MENU), "2")
        self.assertEqual((state.where, said(actions)), (MENU, ["not_yours", "choices"]))
        state, actions = menu.on_menu_key(State(where=MENU, trusted=True), "2")
        self.assertEqual((state.where, said(actions)), (CONFIRM, ["warning"]))

    def test_restart_needs_the_pin_again_and_waits_for_the_end(self):
        state = State(where=CONFIRM, trusted=True, checking=True)
        ended, actions = menu.on_checked(state, "ok")
        self.assertEqual(ended.where, OVER)
        self.assertEqual(actions, [("after_call", "restart"), ("say", "accepted"),
                                   ("say", "goodbye"), ("hang_up",)])

    def test_a_wrong_pin_at_the_warning_does_nothing_else(self):
        state = State(where=CONFIRM, trusted=True, checking=True)
        state, actions = menu.on_checked(state, "wrong")
        self.assertEqual(state.where, MENU)
        self.assertEqual(actions, [("say", "nothing_done"), ("say", "choices")])

    def test_wrong_pins_are_counted_for_the_whole_call(self):
        state, _ = menu.on_checked(CHECKING, "wrong")
        state, _ = menu.on_checked(type_keys(state, "48213#")[0], "ok")
        state, _ = menu.on_menu_key(state, "2")
        state, actions = menu.on_checked(type_keys(state, "00000#")[0], "wrong")
        self.assertEqual((state.where, said(actions)), (OVER, ["wrong_last", "goodbye"]))


class TestStep5Silence(unittest.TestCase):
    def test_reminds_once_then_ends(self):
        for where, prompt in ((PIN, "greeting"), (MENU, "choices"), (CONFIRM, "warning")):
            state, actions = menu.on_silence(State(where=where))
            self.assertEqual((state.where, actions), (where, [("say", prompt)]))
            state, actions = menu.on_silence(state)
            self.assertEqual((state.where, said(actions)), (OVER, ["goodbye"]))

    def test_half_a_pin_is_forgotten(self):
        state, _ = type_keys(State(), "482")
        state, _ = menu.on_silence(state)
        _, actions = type_keys(state, "48213#")
        self.assertEqual(actions, [("check", "48213")])

    def test_a_key_starts_the_waiting_anew(self):
        state, _ = menu.step(State(where=MENU), ("silence",))
        state, _ = menu.step(state, ("key", "1"))
        state, _ = menu.step(state, ("silence",))
        self.assertEqual(state.where, MENU)


class TestStep6WholeCalls(unittest.TestCase):
    def play(self, name):
        number, script = phone.CALLS[name]
        return phone.Call(menu, phone.make_people(), menu.LockBook(phone.Notes()), number).play(script)

    def test_who_gets_a_restart(self):
        for name in phone.CALLS:
            want = ["restart"] if name == "restart" else []
            self.assertEqual(self.play(name).after_call, want, name)

    def test_every_call_ends(self):
        for name in phone.CALLS:
            self.assertTrue(self.play(name).over, name)

    def test_hanging_up_does_not_reset_the_lock(self):
        people, book, now = phone.make_people(), menu.LockBook(phone.Notes()), 0.0
        for _ in range(4):              # one wrong PIN in each call, then hang up
            now = phone.Call(menu, people, book, KNOWN_NUMBER, now).play("00000# hangup").now
        call = phone.Call(menu, people, book, KNOWN_NUMBER, now).play("48213#")
        self.assertEqual(call.said, ["closed", "goodbye"])


class TestStep7AnyOrder(unittest.TestCase):
    """5,000 calls with events in a random order, also orders nobody would think of."""

    EVENTS = ([("key", k) for k in "0123456789*#2#2#"] + [("silence",)] * 2
              + [("checked", r) for r in ("ok", "ok", "ok", "wrong", "locked")])

    def one_call(self, dice):
        trusted = dice.random() < 0.8
        person = phone.Person("Alex", KNOWN_NUMBER, "48213", trusted)
        state, actions = menu.start(person, False)
        asked, good, silent, history = False, 0, 0, []
        for _ in range(60):
            event = dice.choice(self.EVENTS)
            history.append(event)
            before = state
            state, actions = menu.step(state, event)
            where = f"after {history}"
            if before.where == OVER:
                self.assertEqual((state, actions), (before, []), "something happened after the end " + where)
                continue
            # This test keeps its own count of right PINs and doesn't trust the menu's.
            if event == ("checked", "ok") and asked:
                good += 1
            if event[0] == "checked":
                asked = False
            if "check" in kinds(actions):
                asked = True
            if ("after_call", "restart") in actions:
                self.assertTrue(trusted, where)
                self.assertEqual((event, good), (("checked", "ok"), 2), "a restart without two right PINs " + where)
            self.assertEqual(state.where == OVER, ("hang_up",) in actions, where)
            silent = silent + 1 if event == ("silence",) else 0 if event[0] == "key" else silent
            if silent >= 2:
                self.assertEqual(state.where, OVER, "two silences must end the call " + where)
            self.assertLessEqual(len(state.typed), menu.MAX_TYPED, where)
            self.assertNotRegex(repr(state), "typed", "print() must not show what was typed")
        return good == 2

    def test_five_thousand_calls(self):
        restarts = sum(self.one_call(random.Random(seed)) for seed in range(5000))
        self.assertGreater(restarts, 100, "the dice never reached the risky action, so this proves nothing")


if __name__ == "__main__":
    unittest.main()

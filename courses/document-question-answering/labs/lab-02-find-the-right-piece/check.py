"""Check your three functions, then the whole search.

    python3 check.py starter

Exit status 0 means everything passed, 1 means something is not done yet.
"""
import sys

sys.dont_write_bytecode = True
import run

EXPECTED_MISS = "What is in the tray by the window?"


def check_clue(s):
    sent = {3: "The lamp is", 5: "Cup 9 is blue."}
    yield "a clue on the right page counts", s.clue_arrives(sent, 5, "is blue"), True
    yield "a clue that was cut off doesn't count", s.clue_arrives(sent, 3, "lamp is red"), False
    yield "a clue on another page doesn't count", s.clue_arrives(sent, 3, "is blue"), False
    yield "a page that wasn't sent doesn't count", s.clue_arrives(sent, 8, "is blue"), False


def check_cut(s):
    text = "One fox ran. Two owls sat. Six hens hid. Ten bees flew off."
    yield "a short text stays in one piece", s.cut_page("One fox ran.", 40, 20), ["One fox ran."]
    yield "pieces hold whole sentences up to the limit", s.cut_page(text, 28, 0), [
        "One fox ran. Two owls sat.", "Six hens hid.", "Ten bees flew off."]


def check_overlap(s):
    text = "One fox ran. Two owls sat. Six hens hid. Ten bees flew off."
    yield "the last sentence is repeated", s.cut_page(text, 28, 13), [
        "One fox ran. Two owls sat.", "Two owls sat. Six hens hid.", "Ten bees flew off."]
    yield "a sentence longer than the overlap isn't repeated", s.cut_page(text, 28, 5), [
        "One fox ran. Two owls sat.", "Six hens hid.", "Ten bees flew off."]


def check_combine(s):
    yield "a piece both lists like comes first", s.combine([[7, 4, 9], [4, 2]]), [4, 7, 2, 9]
    yield "an empty list changes nothing", s.combine([[], [5, 3]]), [5, 3]
    yield "equal points: the lower number first", s.combine([[8], [6]]), [6, 8]


def check_whole(s):
    hits = run.measure(s)["with overlap", "both"]
    asked = [q["ask"] for q in run.t.load_questions()]
    missed = [ask for ask, hit in zip(asked, hits) if not hit]
    yield "9 of 10 clues arrive, only the two-step question fails", missed, [EXPECTED_MISS]


PARTS = [("1  clue_arrives", check_clue), ("2a cut_page", check_cut),
         ("2b cut_page with overlap", check_overlap), ("3  combine", check_combine),
         ("4  the whole search", check_whole)]


def main():
    if len(sys.argv) != 2 or sys.argv[1] not in ("starter", "solution"):
        print("Use: python3 check.py starter")
        return 2
    student = run.load(sys.argv[1])
    failed = 0
    for title, part in PARTS:
        print(title)
        try:
            for name, got, want in part(student):
                good = got == want
                failed += not good
                print(f"   {'ok     ' if good else 'NOT YET'} {name}")
                if not good:
                    print(f"           wanted {want}\n           got    {got}")
        except Exception as error:
            failed += 1
            print(f"   NOT YET stopped with {type(error).__name__}: {error}")
    print("\nAll checks passed." if not failed else f"\n{failed} not done yet.")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())

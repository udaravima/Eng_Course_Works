"""Run every question through every setting and show where the clue arrived.

    python3 run.py starter
    python3 run.py solution
    python3 run.py starter --ask "What is in tray B-7?"
    python3 run.py starter --piece-limit 250     (also --overlap-limit, --meaning-limit, --send-limit)
"""
import argparse
import importlib
import sys

sys.dont_write_bytecode = True
import toolbox as t

SEARCHES = ["words", "meaning", "both"]


def cuts():
    """The three ways to cut: (name, longest piece, longest overlap)."""
    return [
        ("whole pages", None, 0),
        ("small pieces", t.PIECE_LIMIT, 0),
        ("with overlap", t.PIECE_LIMIT, t.OVERLAP_LIMIT),
    ]


def load(folder):
    sys.path.insert(0, str(t.HERE / folder))
    return importlib.import_module("pieces")


def orders(student, question, pieces):
    """The three rankings for one question."""
    texts = [text for _, text in pieces]
    by_words = t.ranking(t.word_scores(question, texts))
    by_meaning = t.ranking(t.meaning_scores(question, texts))
    return {"words": by_words, "meaning": by_meaning,
            "both": student.combine([by_words, by_meaning])}


def measure(student):
    """Return {(cut name, search name): [True or False for every question]}."""
    notebook, questions = t.load_notebook(), t.load_questions()
    hits = {}
    for name, limit, overlap in cuts():
        pieces = t.make_pieces(notebook, student.cut_page, limit, overlap)
        for q in questions:
            for search, order in orders(student, q["ask"], pieces).items():
                sent = t.send(pieces, order)
                hit = bool(student.clue_arrives(sent, q["page"], q["clue"]))
                hits.setdefault((name, search), []).append(hit)
    return hits


def count_unread(student, limit, overlap):
    """How many characters lie behind the point where meaning search stops reading?"""
    pieces = t.make_pieces(t.load_notebook(), student.cut_page, limit, overlap)
    return sum(max(0, len(text) - t.MEANING_LIMIT) for _, text in pieces)


def show_table(student):
    hits = measure(student)
    print((" " * 36 + "".join(f"{name:<15}" for name, _, _ in cuts())).rstrip())
    print((" " * 36 + "word mean both " * len(cuts())).rstrip())
    for row, q in enumerate(t.load_questions()):
        cells = ""
        for name, _, _ in cuts():
            for search in SEARCHES:
                cells += "yes  " if hits[name, search][row] else "-    "
        print(f"{q['ask']:<36}{cells}".rstrip())
    totals = ""
    for name, _, _ in cuts():
        for search in SEARCHES:
            totals += f"{sum(hits[name, search]):<5}"
    print(f"{'clue arrived, of ' + str(len(t.load_questions())):<36}{totals}".rstrip())
    unread = "".join(f"{count_unread(student, limit, overlap):<15}" for _, limit, overlap in cuts())
    print(f"{'characters meaning search skipped':<36}{unread}".rstrip())


def show_question(student, question):
    name, limit, overlap = cuts()[-1]
    pieces = t.make_pieces(t.load_notebook(), student.cut_page, limit, overlap)
    texts = [text for _, text in pieces]
    scores = {"words": t.word_scores(question, texts),
              "meaning": t.meaning_scores(question, texts)}
    found = orders(student, question, pieces)
    for search, order in found.items():
        print(f"\n{search}:")
        if not order:
            print("  nothing found")
        for place, number in enumerate(order[:5], start=1):
            page, text = pieces[number]
            score = f"{scores[search][number]:.2f}  " if search in scores else ""
            print(f"  {place}. {score}page {page}: {text}")
    print("\nsent, using the list 'both':")
    for page, text in t.send(pieces, found["both"]).items():
        end = text[-45:].replace("\n", " ")
        print(f"  page {page}: {len(text)} characters, ending with: {end}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("folder", choices=["starter", "solution"])
    parser.add_argument("--ask", help="show the best five pieces for one question")
    parser.add_argument("--piece-limit", type=int, default=t.PIECE_LIMIT)
    parser.add_argument("--overlap-limit", type=int, default=t.OVERLAP_LIMIT)
    parser.add_argument("--meaning-limit", type=int, default=t.MEANING_LIMIT)
    parser.add_argument("--send-limit", type=int, default=t.SEND_LIMIT)
    args = parser.parse_args()
    t.PIECE_LIMIT = args.piece_limit
    t.OVERLAP_LIMIT = args.overlap_limit
    t.MEANING_LIMIT = args.meaning_limit
    t.SEND_LIMIT = args.send_limit
    student = load(args.folder)
    if args.ask:
        show_question(student, args.ask)
    else:
        show_table(student)

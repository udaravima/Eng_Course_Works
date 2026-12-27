"""Ready-made parts for Lab 02. Read this file, but you don't need to change it.

Everything here uses only the Python standard library.
All lengths are counted in characters.
"""
import json
import math
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent

PIECE_LIMIT = 120    # the longest piece we want
OVERLAP_LIMIT = 50   # how much of a piece may be repeated in the next one
MEANING_LIMIT = 180  # meaning search reads this much of a piece, then stops
SEND_LIMIT = 300     # this much text may go to the answer program
LIST_LIMIT = 5       # each search hands over its best five pieces

# Words so common that they say nothing about the topic.
COMMON = set(
    "a an and are at be before by did do does for from had how in is it its "
    "many much not of on one or our so that the their them there they this to "
    "up us was we were what when where which who will with you your".split()
)

# SIMPLIFICATION. Meaning written by hand: a word, its topic and a strength.
# A real system uses an embedding model, a program that has learned such
# numbers from a very large amount of text.
TOPICS = {
    "plant": "bean:2 mint:2 basil:2 parsley:2 chives:2 radish:2 lettuce:2 "
             "salad:2 tomato:2 tomatoes:2 pumpkins:2 roses:2 herbs:2 seed:2 "
             "seeds:2 leaf:1 leaves:1 stem:1 stems:1 plants:1 grow:1 "
             "sprouted:1 fruit:1",
    "cold": "freezing:3 frost:3 ice:3 winter:2 cold:3",
    "time": "october:1 september:1 friday:1 morning:1 weeks:1 today:1 "
            "date:1 early:1 autumn:1",
    "wet": "water:2 watering:2 drinks:2 cups:1 rain:2 river:2 dry:1 barrel:1",
    "animal": "slugs:3 rats:3 creatures:3 animal:3 insect:3",
    "eat": "chewing:3 ate:3 eat:3 food:2 soup:2 holes:1 kitchen:1",
    "size": "size:3 centimetres:3 tall:3 measured:2 measuring:2 measures:2 "
            "ruler:2 wide:2",
    "container": "tray:2 trays:2 pots:2 barrel:1",
    "tool": "tools:2 spade:2 spades:2 rakes:2 lamp:1 lock:2 key:2 opens:1 "
            "open:1 gate:1 shed:1",
    "people": "team:2 everybody:1 people:2 group:1",
}
TOPIC_NAMES = list(TOPICS)


def _word_vectors():
    vectors = {}
    for column, name in enumerate(TOPIC_NAMES):
        for entry in TOPICS[name].split():
            word, strength = entry.split(":")
            vectors.setdefault(word, [0] * len(TOPIC_NAMES))[column] = int(strength)
    return vectors


WORD_VECTORS = _word_vectors()


def load_notebook():
    """Return {page number: text}."""
    raw = (HERE / "notebook.txt").read_text(encoding="utf-8")
    parts = re.split(r"=== page (\d+) ===\n", raw)[1:]
    return {int(parts[i]): parts[i + 1].strip() for i in range(0, len(parts), 2)}


def load_questions():
    return json.loads((HERE / "questions.json").read_text(encoding="utf-8"))


def sentences(text):
    """Split a text after each full stop, question mark or exclamation mark."""
    return [s for s in re.split(r"(?<=[.!?])\s+", text.strip()) if s]


def words(text):
    """Lower-case words without the common ones. 'B-7' stays one word: 'b-7'."""
    found = re.findall(r"[a-z0-9]+(?:-[a-z0-9]+)*", text.lower())
    return [w for w in found if w not in COMMON]


# ---------------------------------------------------------------- word search

def word_scores(question, texts):
    """Add up the value of every question word that a text contains.

    A word is worth more when fewer texts contain it: log(texts / texts with it).
    """
    sets = [set(words(t)) for t in texts]
    scores = [0.0] * len(texts)
    for word in sorted(set(words(question))):
        holders = [i for i, s in enumerate(sets) if word in s]
        for i in holders:
            scores[i] += math.log(len(texts) / len(holders))
    return scores


# ------------------------------------------------------------- meaning search

def vector(text):
    """Add up the topic numbers of all words, reading only MEANING_LIMIT characters."""
    total = [0] * len(TOPIC_NAMES)
    for word in words(text[:MEANING_LIMIT]):
        for column, strength in enumerate(WORD_VECTORS.get(word, ())):
            total[column] += strength
    return total


def closeness(a, b):
    """Cosine similarity: 1.0 = same mix of topics, 0.0 = no topic in common."""
    dot = sum(x * y for x, y in zip(a, b))
    size = math.sqrt(sum(x * x for x in a)) * math.sqrt(sum(y * y for y in b))
    return dot / size if size else 0.0


def meaning_scores(question, texts):
    wanted = vector(question)
    return [closeness(wanted, vector(t)) for t in texts]


# ------------------------------------------------------- from scores to a hit

def ranking(scores):
    """Numbers of the best texts, best first. A score of 0 is not a find."""
    found = [i for i, score in enumerate(scores) if score > 1e-9]
    found.sort(key=lambda i: (-round(scores[i], 9), i))
    return found[:LIST_LIMIT]


def make_pieces(notebook, cut_page, limit, overlap):
    """Return a list of (page number, text). limit=None keeps whole pages."""
    pieces = []
    for page, text in notebook.items():
        parts = [text] if limit is None else cut_page(text, limit, overlap)
        pieces += [(page, part) for part in parts]
    return pieces


def send(pieces, order):
    """Fill the input with the best pieces until SEND_LIMIT. Return {page: text}."""
    sent, room = {}, SEND_LIMIT
    for number in order:
        if room <= 0:
            break
        page, text = pieces[number]
        text = text[:room]
        room -= len(text)
        sent[page] = (sent[page] + "\n" + text) if page in sent else text
    return sent

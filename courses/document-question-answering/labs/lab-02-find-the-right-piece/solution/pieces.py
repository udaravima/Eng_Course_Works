"""Lab 02 solution: an honest hit test, small pieces, and two searches combined."""
from toolbox import sentences


def clue_arrives(sent, page, clue):
    # The right page is not enough: the cut may have removed the clue.
    return clue in sent.get(page, "")


def cut_page(text, limit, overlap):
    parts, current = [], []
    for sentence in sentences(text):
        if current and len(" ".join(current + [sentence])) > limit:
            parts.append(" ".join(current))
            # Keep the last sentences that fit into the overlap ...
            while current and len(" ".join(current)) > overlap:
                current.pop(0)
            # ... and that still leave room for the new sentence.
            while current and len(" ".join(current + [sentence])) > limit:
                current.pop(0)
        current.append(sentence)
    if current:
        parts.append(" ".join(current))
    return parts


def combine(rankings):
    points = {}
    for order in rankings:
        for place, number in enumerate(order, start=1):
            # 60 keeps first place from winning alone; agreement counts more.
            points[number] = points.get(number, 0) + 1 / (60 + place)
    return sorted(points, key=lambda number: (-points[number], number))

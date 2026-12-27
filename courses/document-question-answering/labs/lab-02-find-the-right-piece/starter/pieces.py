"""Lab 02 starter: three small functions decide what the answer program sees."""
from toolbox import sentences


def clue_arrives(sent, page, clue):
    """Did the clue reach the input? sent is {page number: text that was sent}."""
    # TODO 1  This only checks that the page was sent. Look for the clue itself.
    return page in sent


def cut_page(text, limit, overlap):
    """Cut a page into pieces of whole sentences, each at most limit characters."""
    # TODO 2a  Collect sentences(text) until the next one would not fit.
    # TODO 2b  Start the next piece with the last sentences of the piece before,
    #          as many as fit into overlap characters.
    return [text]


def combine(rankings):
    """Make one ranking from several. A ranking is a list of piece numbers, best first."""
    # TODO 3  Give every piece 1 / (60 + place) points per list and add them up.
    return list(rankings[0])

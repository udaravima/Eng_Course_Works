# Finding the right piece

> **Before this:** [Module 01](../01-fundamentals/lesson.md) and [setup](../../setup/README.md)
> **Paired lab:** [Lab 02](../../labs/lab-02-find-the-right-piece/README.md)

In Module 01 the search had already chosen page 6. We only checked what arrived.
Now we look at the choice itself. The school garden notebook has grown to eight pages.
A student asks "When was it freezing?" Page 4 says "On 12 October there was ice on the barrel."
The search sends page 8, a list of tools. Nothing crashed. Why did it miss page 4?

The system has two searches, and each one failed for its own reason.
The word "freezing" is nowhere in the notebook, so a search for words finds nothing.
A second search compares meanings, but it never read the end of page 4.

## The whole path

                                 ┌→ word search ────→ list 1 ─┐
    notebook → cut into pieces ──┤                            ├→ one list
                                 └→ meaning search ─→ list 2 ─┘      │
                                                                     ↓
         answer ← answer program ← text up to the limit ← best pieces first

A *piece* is a part of a page that the search handles as one unit. Other books call it a chunk.
A *ranking* is a list of pieces, best first.
The limit exists because an answer program can read only so much text at once, and reading more costs time.
In the lab the limit is 300 characters.

All numbers below come from [Lab 02](../../labs/lab-02-find-the-right-piece/README.md).
We made up the notebook and picked ten questions that each show one problem.
The numbers explain causes. They don't say how good a real search is.

## Word search counts shared words

Word search gives a piece points for every question word it contains.
A rare word is worth more than a word that is everywhere, because it narrows the choice more.

Take "What is in tray B-7?" With overlap, which we explain below, the lab has 30 pieces. "B-7" is in 1 of them, "tray" is in 7.

    value of a word = log(all pieces / pieces with the word)     (natural logarithm)
    b-7:  log(30 / 1) = 3.40
    tray: log(30 / 7) = 1.46
    piece with both:    4.86

The right piece gets 4.86 and the other tray pieces get 1.46. Word search is strong with names, labels and numbers.

It is blind to other words for the same thing. "Which creatures ate our salad?" shares no useful word with
"Slugs were chewing the lettuce." The score is 0, so the piece is not found at all.

## Meaning search compares topics

Meaning search turns a text into a list of numbers, called a *vector*. Texts about similar things get similar numbers.
A program that makes such numbers is an *embedding model*. It has learned them from a very large amount of text.

**Our simplification:** the lab has no model. We typed a table by hand. It says that "ice" and "freezing" belong
to the topic *cold* with strength 3, that "barrel" belongs a little to *wet* and to *container*, and so on.
Our ten topics have names. The numbers of a real model don't, and there are often several hundred.

The comparison is called *cosine similarity*. It is 1.0 for the same mix of topics and 0.0 for no common topic.

    question "When was it freezing?"             cold 3
    piece "The straw came from a farm near the
    river. On 12 October there was ice on        cold 3, wet 3, time 1, container 1
    the barrel."
    similarity = (3 × 3) / (3 × √(9 + 9 + 1 + 1)) = 0.67

So meaning search finds the ice without the word "freezing".

Its weak side is the label. Our table doesn't know "B-7", so it can't tell one tray from another.
A real model does give a label some numbers, but they are often too weak to separate B-7 from B-1.

## Why a page is cut into pieces

Whole pages cause three problems.

1. **The end is never read.** Meaning search in the lab reads 180 characters and stops, without an error.
   Page 4 has 368 characters. The ice begins at character 308. Over the notebook, 831 of 2,271 characters are skipped.
   Word search in the lab does read everything. That is why it still finds the compost on page 7.
2. **Topics thin each other out.** Let the search read all of page 4, and the similarity is only 0.25.
   The same fact in a small piece reaches 0.67. Tomatoes, soup and roses pull the page in other directions.
3. **Big pieces fill the input.** One page can use up all 300 characters. The second-best page gets no room.

Pieces that are too small have their own problem. A cut separates sentences that need each other:

    ... Old leaves and egg shells go on the compost heap. | Never put cooked food there ...

The second piece says "there". Alone, it no longer says where.
The remedy is *overlap*: the next piece repeats the end of the piece before, here whole sentences of up to 50 characters.
This isn't free. The stored text in the lab grows from 2,254 to 2,800 characters,
and repeated sentences use up room in the input.

Cut at the end of a sentence, not in the middle. Keep the page number with every piece, or the citation is lost.

## Two lists become one

Word search and meaning search fail on different questions. So use both.
But 4.86 points and a similarity of 0.56 are different kinds of numbers. Adding them is like adding metres to degrees.

Use the *place* in each list instead. A piece gets 1 / (60 + place) points from every list that contains it.
This is called *reciprocal rank fusion*. "Reciprocal" means one divided by a number.

For "What is in tray B-7?":

| Piece | Place by words | Place by meaning | Points |
| :--- | :--- | :--- | :--- |
| Tray B-7 holds mint (page 3) | 1 | 3 | 1/61 + 1/63 = 0.0323 |
| Tray A-4 holds basil (page 2) | 4 | 1 | 1/64 + 1/61 = 0.0320 |

The right piece wins by very little. The 60 makes the first places almost equal, so agreement between the lists counts more
than one first place. In our table that wins questions. It can also push a clear label match down, as the lab shows.
A piece with a score of 0 must not be in the list at all. Otherwise it earns points for nothing.

## Did it get better? Ask a list of questions

Trying one question after a change tells you about one question. A fixed list tells you what you won and what you lost.
Each entry has a question, a page and a clue. A question counts when its clue is in the text that was sent.
Counting pages is not enough: in the lab that says 7 of 10, and the honest count is 6.

| Clue arrived, of 10 | Word search | Meaning search | Both |
| :--- | :--- | :--- | :--- |
| Whole pages | 6 | 6 | 7 |
| Small pieces (up to 120 characters) | 6 | 6 | 8 |
| Small pieces with overlap (up to 50) | 7 | 8 | 9 |

Look at the first two rows. Cutting seems to change nothing for either single search.
In truth word search won the bean size and lost the compost. Meaning search won the freezing night and lost tray B-7.
**Equal totals can hide different failures. Read the rows.**

Combining isn't always a gain either. With whole pages, meaning search alone finds the bean size. Combined, it is lost.
And one question more or less can be luck. With overlap, meaning search gets tray B-7 back,
but only because the cuts moved and the right tray now comes third, which still fits.

One question fails in every setting: "What is in the tray by the window?" Page 1 says that C-2 stands there.
Page 5 says that C-2 holds chives. The second search needs a label that only the first search can give you.

## Traps

| Trap | What it looks like | What really happens | What to do |
| :--- | :--- | :--- | :--- |
| A silent reading limit | Some facts are "not in the document" | The end of long pieces was never read | Count skipped characters. Keep pieces below the limit |
| Two limits in a row | You fix one, no total moves | The second limit cuts the same fact | Follow one fact through every step |
| Trusting a high score | 3.40 points for a question about a price | The notebook has no price. A right piece elsewhere has 2.71 | Read the piece before believing it |
| Unequal comparison | You send "the best three", and whole pages look as good as pieces | Three pages are far more text than three pieces | Give every setting the same number of characters |
| Tuning on your own list | All questions pass | You fitted the search to these questions | Write new questions before looking |

The first two traps come from a real program. See [the bottom half of the page](../../case-studies/cs-02-the-bottom-half-of-the-page.md).

> **[Hardware / Hobbyist Track]** You can search your own notes with the lab on any laptop. The exact settings and the commands for every experiment are in the [reproduction steps](../../reference/reproduction-cookbook.md). Keep private notes in a private copy.

> **[Grad / Honors Extension]** Our word value is the *inverse document frequency*. The usual next step is BM25, which also limits the effect of repeated words and corrects for length. Read Robertson and Zaragoza, "The Probabilistic Relevance Framework: BM25 and Beyond" (2009), and Cormack, Clarke and Büttcher, "Reciprocal Rank Fusion outperforms Condorcet and Individual Rank Learning Methods" (2009).
>
> Then judge our table. Compare two settings question by question and count only the questions where they differ. If both were equally good, each such question would be a coin toss. How many wins without a loss do you need before the chance of a result at least this one-sided, in either direction, is below 5 percent? Is a step from 8 to 9 of 10 enough?

## Next steps

1. Test yourself with [check yourself](./check-yourself.md).
2. Build it in [Lab 02](../../labs/lab-02-find-the-right-piece/README.md).

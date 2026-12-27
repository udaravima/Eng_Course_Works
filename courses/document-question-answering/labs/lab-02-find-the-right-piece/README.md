# Lab 02: Find the right piece

> **Goal:** Build a small search over a garden notebook and measure, question by question, whether each change helped.
> **Paired lesson:** [Module 02](../../modules/02-finding-the-right-piece/lesson.md)
> **You need:** Python 3.10 or newer and its standard library. No download, no account, no internet.

## What is here

| File | What it does | Do you change it? |
| :--- | :--- | :--- |
| `notebook.txt` | Eight pages about a school garden (invented) | No |
| `questions.json` | Ten questions, each with its page and its clue | No |
| `toolbox.py` | Word search, meaning search, sending text | Read it |
| `run.py` | Prints the big table | No |
| `check.py` | Tells you what is done and what is not | No |
| `starter/pieces.py` | Three short functions | **Yes, only this one** |

A *clue* is a few words that must reach the answer program, as in Lab 01.
At most 300 characters are sent for each question. Every setting gets the same 300, so the comparison is fair.

The meaning search uses a small table of words and topics that we typed by hand.
It stands in for an embedding model, a program that learns such numbers from a lot of text.
We also chose the questions to show one problem each.
So the numbers below explain how things work. They don't tell you how good a real search is.

## Step 1: Run the starter

Open a terminal in this folder.

```bash
python3 run.py starter
```

The table has three groups: whole pages, small pieces, and small pieces with overlap.
Each group has three columns: word search, meaning search, and both together.
The last two lines are:

```text
clue arrived, of 10                 7    7    7    7    7    7    7    7    7
characters meaning search skipped   831            831            831
```

**Checkpoint 1:** You see nine sevens. The three groups are equal because nothing is cut yet.
Word search and meaning search both reach 7, but with different questions.
The sevens are also wrong. The next step shows why.

## Step 2: Repair the ruler first

Look at `clue_arrives` in `starter/pieces.py`. It only asks whether the page was sent.
That is the mistake from Lab 01: a page can arrive without its fact.

`sent` is a dictionary from page number to the text that was sent.
Return `True` only when the clue is inside the text of its own page.
Use `sent.get(page, "")`, so a missing page counts as empty text.

```bash
python3 run.py starter
```

**Checkpoint 2:** Every total falls from 7 to 6. The search didn't get worse. The ruler became honest.
Find the row that changed in the first column. The page was sent, but the fact was cut off.

## Step 3: Cut the pages

Now write TODO 2a in `cut_page`. The helper `sentences(text)` gives you a list of sentences.

1. Collect sentences, joined by one space, as long as the piece stays within `limit` characters.
2. When the next sentence would not fit, store the piece and start a new one.
3. Don't forget the last piece.

A sentence that is longer than `limit` stays whole. That keeps the exercise small.

```bash
python3 run.py starter
```

**Checkpoint 3:** The last two lines are now:

```text
clue arrived, of 10                 6    6    6    6    6    6    6    6    6
characters meaning search skipped   831            0              0
```

The totals say that nothing happened. Look at the rows. Compare the first two columns under
*whole pages* with the first two under *small pieces*. Two questions were won and two were lost.
**A total can hide a change. Always read the rows.**

## Step 4: Let the pieces overlap

One lost question is "What must stay off the compost?" The notebook says:

> Old leaves and egg shells go on the compost heap. Never put cooked food there, because it brings rats.

The cut falls between the two sentences. The second piece says "there" and never says "compost".

Write TODO 2b. When you start a new piece:

1. Keep the last sentences of the piece before, as many as fit into `overlap` characters.
2. If the next sentence doesn't fit behind them, drop kept sentences from the front until it does.

```bash
python3 run.py starter
```

**Checkpoint 4:** The totals of the third group are `7 8 7`. Word search finds the compost question again.

## Step 5: Combine the two searches

At the moment `combine` returns only the first list, the word search.
Write TODO 3. For every list, a piece gets `1 / (60 + place)` points. The best piece has place 1.
Add the points from all lists. Most points come first. With equal points, the lower number comes first.

```bash
python3 run.py starter
python3 check.py starter
```

**Checkpoint 5:** The totals are:

```text
clue arrived, of 10                 6    6    7    6    6    8    7    8    9
```

The check ends with `All checks passed.` One row still has no `yes` at all. Step 7 looks at it.

## Step 6: Break it on purpose

The meaning search reads the first 180 characters of a piece and then stops. It gives no error.
Make the pieces larger than that, as if somebody had changed one setting and forgotten the other.

```bash
python3 run.py starter --piece-limit 400
```

"When was it freezing?" fails everywhere again, and 831 characters are skipped again.
Now let the meaning search read further:

```bash
python3 run.py starter --piece-limit 400 --meaning-limit 400
python3 run.py starter --piece-limit 400 --meaning-limit 400 --ask "When was it freezing?"
```

Nothing is skipped now, and page 4 is in first place. The question still fails. Read the last line:

```text
  page 4: 300 characters, ending with: from a farm near the river. On 12 October the
```

A second limit cuts the text on its way to the answer program, just before the ice.

**Checkpoint 6:** Go back to `python3 run.py starter` without options. The freezing question succeeds in the last two columns, because a small piece fits through both limits.

## Step 7: Ask what search can't do

```bash
python3 run.py starter --ask "What did the greenhouse cost?"
```

The notebook doesn't know the price. The word search still finds a piece, with 3.40 points.

```bash
python3 run.py starter --ask "What size was the bean?"
```

Here the right piece has only 2.71 points. So a high score doesn't mean "this is the answer".

Last, ask "What is in the tray by the window?" Page 1 says that tray C-2 stands there. Page 5 says what C-2 holds.
You would have to search twice, and the second search needs a word from the first result.

**Checkpoint 7:** You can say in one sentence why no setting in the table answers this question.

## Common errors

| What you see | Likely cause | What to check |
| :--- | :--- | :--- |
| `No module named 'toolbox'` | You started `pieces.py` itself | Start `run.py` or `check.py` from this folder |
| `can't open file` and `run.py` | The terminal is in another folder | `ls` must show `run.py` |
| The program doesn't stop | A loop in the overlap never removes a sentence | Press Ctrl+C. Does every round remove one? |
| Only the last sentences are missing | The last piece wasn't stored | Add it after the loop |
| `NOT YET equal points` | The order of a dictionary decided | Sort by points, then by number |

When you are done, compare with `python3 run.py solution` and read `solution/pieces.py`.

## Tinker & Explore

- Run the table with `--send-limit 120`. Tray B-7 is lost under *small pieces*, *both*, although word search has it in first place. Which piece pushed it out? Find the places of both pieces in each list and work out their points:

  ```bash
  python3 run.py starter --overlap-limit 0 --send-limit 120 --ask "What is in tray B-7?"
  ```

- Copy the whole lab folder. In the copy, write three new questions into `questions.json` **before** you look at any result. Keep them under 36 characters, so that the columns stay straight. Do the new ones do as well as ours? (`check.py` expects our ten questions, so use only `run.py` in the copy.)

> **[Hardware / Hobbyist Track]** Put your own English notes into `notebook.txt` in a private copy of this folder. Keep the `=== page 1 ===` lines and ask with `--ask`, because the table still asks about the garden. Word search works at once. Meaning search knows only the words in our table, so add your own words to `TOPICS`. How long until the work annoys you? That is the reason people use trained models.

> **[Grad / Honors Extension]** Replace the 60 in `combine` by 1 and by 1000, with `--send-limit 120`. Report rows, not only totals. Then explain with the formula what a very small and a very large number do to a piece that is first in one list and missing in the other.

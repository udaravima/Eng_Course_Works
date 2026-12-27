# Break & Fix — the bottom half of the page

This happened in an open-source reading app that answers questions about PDF files.
The bug is repaired and described in the project's public documents. The lengths under *Evidence* and *Repair* come from there. We didn't measure them.

## Symptom

A question about the upper part of a page works. A question about the lower part of the same page finds nothing useful,
or finds a different page. There is no error message on the screen.
(We worked this out from the cause. The public documents don't record a user's report.)

## A tempting explanation

"The search model isn't good enough. Let's try a better one."
It sounds right, because some questions do work. But a better model would have received the same shortened text.
(The public documents don't record any wrong guesses. This one is ours, because it is easy to make.)

## Evidence

An audit, a planned review of the whole path, compared three lengths:

| What | Length in characters |
| :--- | :--- |
| A typical PDF page | about 3,000 to 4,000 |
| Text the embedding model received | the first 2,000 |
| Text of a passage the answer program received | the first 1,500 |

One page was one piece. So the lower half of most pages could not be found.
Even when a page was found, its lower part was not sent.
The program did write a warning to its log each time it shortened a text for the model. The person asking the question never saw it.

## Root cause

Two limits sat behind each other, and nothing compared them with the size of a piece.
Each limit alone was sensible: a model can only read so much. Together with whole pages as pieces, they hid text.
Shortening a text is not an error for a computer, so nothing stopped.

## Repair

1. Pieces have at most about 1,200 characters. That is below both limits.
2. A cut comes after a sentence if possible, else at a space.
3. Neighbouring pieces share up to 200 characters.
4. Every piece keeps its page number, so a citation still opens the right page.
5. A test joins the pieces again and compares the result with the original page. Nothing may be missing.
6. A later repair made sure that no setting can make a piece longer than the model's limit.
7. Documents that were indexed before the repair were cut and indexed again.

The same release added word search next to meaning search, because labels such as "Table 4.2" were ranked too low by meaning alone.

## The lesson

**When a program shortens text, count what it drops, and show the number where somebody will look.**
And write down the rule that connects two settings: a piece must fit through every limit behind it.

## Try it

Lab 02 has the same bug in small. From `labs/lab-02-find-the-right-piece`:

```bash
python3 run.py solution --piece-limit 400
```

1. Find the line that counts the skipped characters. It says 831. Which question fails in every column, although the finished lab can answer it?
2. Repair only the first limit: add `--meaning-limit 400`. The skipped characters fall to 0. Does any total change?
3. Use `--ask "When was it freezing?"` with the same two options. Where does the text stop?
4. Now remove all options, so that small pieces fit through both limits. Which repair would you choose for a page of 4,000 characters, and why?

<details><summary>Suggested answers</summary>

1. "When was it freezing?" The question about the tray by the window also fails, but it fails in the finished lab too.
2. No. Page 4 now comes first, but the sending limit cuts it before the ice.
3. After "On 12 October the". The word "ice" never arrives.
4. Smaller pieces. Raising limits works only until the next long page. It also makes each page's topics thinner and fills the input with one page.
</details>

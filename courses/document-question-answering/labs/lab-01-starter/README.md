# Count two clues

From this folder run `python3 starter/trace.py`. Each line counts pages sent, then clues found.
The first line says `1 2`. One page cannot supply both page-specific clues.
If Python cannot open the file, check that this folder contains starter and solution.

1. Keep the links unchanged. Read the three inputs in order. Page 6 is missing, shortened, then complete.
2. Edit count in the starter. Loop over the expected page and word pairs.
   Use sent.get(page, "") to get an empty string for a missing page. Add one when the word appears.
3. Run again. Expect `1 1`, `2 1`, `2 2` on separate lines.
4. Compare with `python3 solution/trace.py`. Its sum counts each true match as one.

## Tinker & Explore

- Remove both links. Which count should change?
- Replace the last sentence with “Team Blue stayed home.” Explain the false match.

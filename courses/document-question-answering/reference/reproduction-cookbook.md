From the course folder run `python3 labs/lab-01-starter/solution/trace.py`. The second column should increase from one to two only on the final row.

## Lab 02: every experiment in one place

Run these from `labs/lab-02-find-the-right-piece`. They use the finished version, so you can compare your own numbers.
All lengths are in characters.

| Command | What it shows | What you should see |
| :--- | :--- | :--- |
| `python3 run.py starter` | A ruler that counts pages, no cutting (unchanged starter) | `7 7 7 7 7 7 7 7 7` |
| `python3 run.py solution` | Normal settings | `6 6 7 6 6 8 7 8 9` |
| `python3 run.py solution --piece-limit 400` | Pieces longer than meaning search reads | `6 6 7 6 6 7 6 6 7` |
| `python3 run.py solution --piece-limit 400 --meaning-limit 400` | First limit repaired, the second still cuts | `6 6 7 6 6 7 6 6 7` |
| `python3 run.py solution --piece-limit 400 --meaning-limit 400 --send-limit 400` | Both limits raised | `6 7 8 6 7 8 6 7 8` |
| `python3 run.py solution --send-limit 120` | Very little room in the input | `3 2 3 5 4 7 4 6 8` |
| `python3 check.py solution` | All checks, exit status 0 | `All checks passed.` |

The order of the nine numbers: whole pages, small pieces, with overlap; and in each group word search, meaning search, both.

Normal settings in `toolbox.py`:

| Name | Value | Meaning |
| :--- | :--- | :--- |
| `PIECE_LIMIT` | 120 | Longest piece |
| `OVERLAP_LIMIT` | 50 | Longest repeated part |
| `MEANING_LIMIT` | 180 | How far meaning search reads into a piece |
| `SEND_LIMIT` | 300 | Text sent to the answer program per question |
| `LIST_LIMIT` | 5 | Longest list from one search |

`PIECE_LIMIT` must not be larger than `MEANING_LIMIT` or `SEND_LIMIT`. Nothing in the program enforces this. That is on purpose, so you can break it.

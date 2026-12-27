# Real-World Case Studies

Each case study comes from a real debugging session. Private details have been removed.

| Case study | What was seen | Root cause | Take-away |
| :--- | :--- | :--- | :--- |
| [CS-01 — The Sixty Seconds That Lasted Ninety](./cs-01-the-sixty-seconds-that-lasted-ninety.md) | A command with a limit of 60 s went on for more than 90 s. Another tool hung for ever. Two dates were wrong | A background helper had inherited the output pipe; an old version ignored an unknown word; a date had no year; a period hadn't started yet | A limit on a program isn't a limit on its pipe, and an answer that looks fine must still be checked |

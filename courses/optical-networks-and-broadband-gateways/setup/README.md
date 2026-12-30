# Set up a laptop

Use Python 3. Tested with Python 3.14.4. No extra packages or network connection are needed. If you need help opening a terminal, see [Foundations](../../../foundations/README.md). On Windows you can use `py -3` in place of `python3`.

From the folder containing the course README, run this command.

```sh
python3 labs/lab-01-fundamentals/solution/test_lab.py
```

Expect `All examples passed`. If Python cannot find the file, check that the current folder contains `labs`. If the command itself is missing, install Python 3 first.

| Optional equipment | What to observe | Limit |
|---|---|---|
| Laptop with Wi-Fi | Signal reading in two rooms | Keep network names private |
| Your own gateway | Status lights | Leave cables and settings alone |

Use the simulated readings for all optical tests.

## How to edit your first short exercise

A function is a named set of steps. The lab calls a function named `check` once for each example. The names between the parentheses stand for the values you get. The word `return` sends your answer back. For example, this function checks if a room has space.

```python
def check(seats, people):
    if seats < people:
        return "full"
    return "space"
```

Try tracing `check(2, 3)` on paper. Two is less than three, so the answer is `"full"`. Keep the spaces at the start of each line. Python uses them to tell which steps belong together.

- Use `=` to save a value and `==` to check whether two values match.
- Use `>=` for “at least” and `<=` for “at most”.
- A list holds several values. For example, `sum([2, 3])` gives 5.
- Keep quotes around text. Copy the spelling of the expected answer exactly.
- If you get stuck, open the solution. Cover the last line and predict it.

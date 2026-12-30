"""Small teaching model. All observations are fictional."""
def check(confirmed, failures, limit):
    if confirmed:
        return "keep"
    return "old" if failures >= limit else "trial"


examples = [
    ((False, 2, 3), 'trial'),
    ((False, 3, 3), 'old'),
    ((True, 0, 3), 'keep'),
    ((False, 4, 3), 'old'),
]

if __name__ == "__main__":
    for inputs, expected in examples:
        result = check(*inputs)
        if result is None:
            print("Start here: edit check() and run again.")
            break
        if result != expected:
            raise AssertionError(f"Input {inputs} gave {result!r}. Expected {expected!r}.")
        print(inputs, "->", result)
    else:
        print("All examples passed")

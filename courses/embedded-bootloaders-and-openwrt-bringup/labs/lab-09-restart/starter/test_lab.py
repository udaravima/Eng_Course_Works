"""Small teaching model. All observations are fictional."""
def check(confirmed, failures, limit):
    # TODO: Return keep for a confirmed copy. Otherwise return old at or above the limit and trial below it.
    return None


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

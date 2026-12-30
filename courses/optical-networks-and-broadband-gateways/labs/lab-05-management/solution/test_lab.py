"""Small teaching model. All observations are fictional."""
def check(requested_at, wanted, read_at, observed):
    if read_at <= requested_at:
        return "read again"
    return "matches" if wanted == observed else "different"


examples = [
    ((5, 'Study', 4, 'Study'), 'read again'),
    ((5, 'Study', 7, 'Guest'), 'different'),
    ((5, 'Study', 7, 'Study'), 'matches'),
    ((5, 'Study', 5, 'Study'), 'read again'),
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

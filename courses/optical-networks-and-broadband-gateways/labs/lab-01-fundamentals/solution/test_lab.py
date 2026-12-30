"""Small teaching model. All observations are fictional."""
def check(source, losses, minimum):
    received = source - sum(losses)
    return received - minimum


examples = [
    ((2, [4, 10], -20), 8),
    ((2, [4, 10, 9], -20), -1),
    ((2, [22], -20), 0),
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

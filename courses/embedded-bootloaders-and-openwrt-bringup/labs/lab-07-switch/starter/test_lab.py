"""Small teaching model. All observations are fictional."""
def check(tag, default, allowed):
    # TODO: Choose the group. Return pass if it appears in allowed and drop otherwise.
    return None


examples = [
    ((None, 10, [10, 30]), 'pass'),
    ((None, 20, [10, 30]), 'drop'),
    ((30, 20, [10, 30]), 'pass'),
    ((20, 10, [10, 30]), 'drop'),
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

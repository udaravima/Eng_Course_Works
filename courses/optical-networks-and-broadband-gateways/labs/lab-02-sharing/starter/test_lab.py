"""Small teaching model. All observations are fictional."""
def check(a_start, a_length, b_start, b_length):
    # TODO: Return the overlap in microseconds. Use max for the larger value and min for the smaller one.
    return None


examples = [
    ((2, 5, 6, 4), 1),
    ((2, 5, 7, 4), 0),
    ((4, 2, 1, 9), 2),
    ((1, 2, 9, 1), 0),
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

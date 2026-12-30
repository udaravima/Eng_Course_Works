"""Small teaching model. All observations are fictional."""
def check(current, other, lead):
    # TODO: Return suggest when the other point leads by at least the required amount. Otherwise return stay.
    return None


examples = [
    ((-68, -65, 6), 'stay'),
    ((-68, -62, 6), 'suggest'),
    ((-60, -71, 6), 'stay'),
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

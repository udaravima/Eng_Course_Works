"""Small teaching model. All observations are fictional."""
def check(data, saved):
    # TODO: Return size for an empty reference or a length mismatch. Then check for erased, match or changed in that order.
    return None


examples = [
    (([255, 255, 255, 255], [2, 8, 4, 1]), 'erased'),
    (([2, 8, 4, 1], [2, 8, 4, 1]), 'match'),
    (([2], [2, 8]), 'size'),
    (([2, 255], [2, 8]), 'changed'),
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

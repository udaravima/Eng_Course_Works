"""Small teaching model. All observations are fictional."""
def check(history):
    # TODO: Return unknown for an empty list. Use history[-1] for the latest state. Return check service at O5 and check link otherwise.
    return None


examples = [
    ((['O3', 'O4', 'O5'],), 'check service'),
    ((['O5', 'O2'],), 'check link'),
    (([],), 'unknown'),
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

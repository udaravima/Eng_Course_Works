"""Small teaching model. All observations are fictional."""
def check(port, label):
    # TODO: Return internet or voice for the two pairs in the lesson. Return unmapped for all other pairs.
    return None


examples = [
    ((1, 20), 'internet'),
    ((2, 20), 'unmapped'),
    ((2, 30), 'voice'),
    ((1, 30), 'unmapped'),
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

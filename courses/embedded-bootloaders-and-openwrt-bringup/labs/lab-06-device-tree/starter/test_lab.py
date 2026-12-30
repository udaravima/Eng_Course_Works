"""Small teaching model. All observations are fictional."""
def check(enabled, matches, clock):
    # TODO: Return off for a disabled node, no driver for a failed match, then try or wait based on the clock.
    return None


examples = [
    ((True, True, False), 'wait'),
    ((True, True, True), 'try'),
    ((False, True, True), 'off'),
    ((True, False, True), 'no driver'),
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

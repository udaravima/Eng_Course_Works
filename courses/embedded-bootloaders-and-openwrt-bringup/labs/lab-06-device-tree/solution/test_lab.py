"""Small teaching model. All observations are fictional."""
def check(enabled, matches, clock):
    if not enabled:
        return "off"
    if not matches:
        return "no driver"
    return "try" if clock else "wait"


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

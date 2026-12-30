"""Small teaching model. All observations are fictional."""
def check(history):
    if not history:
        return "unknown"
    return "check service" if history[-1] == "O5" else "check link"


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

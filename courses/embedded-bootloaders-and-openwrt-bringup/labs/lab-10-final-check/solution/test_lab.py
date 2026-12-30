"""Small teaching model. All observations are fictional."""
def check(cold, version, wired, copied):
    if not cold:
        return "restart"
    if version != "B":
        return "version"
    if not wired:
        return "wire"
    return "checks passed" if copied else "radio data"


examples = [
    ((True, 'A', True, True), 'version'),
    ((True, 'B', False, True), 'wire'),
    ((False, 'B', True, True), 'restart'),
    ((True, 'B', True, False), 'radio data'),
    ((True, 'B', True, True), 'checks passed'),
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

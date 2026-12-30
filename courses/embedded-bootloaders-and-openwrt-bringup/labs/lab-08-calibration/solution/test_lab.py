"""Small teaching model. All observations are fictional."""
def check(data, saved):
    if not saved or len(data) != len(saved):
        return "size"
    if all(value == 255 for value in data):
        return "erased"
    return "match" if data == saved else "changed"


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

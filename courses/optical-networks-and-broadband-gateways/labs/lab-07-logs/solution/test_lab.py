"""Small teaching model. All observations are fictional."""
def check(rows, name):
    latest = -1
    state = "unknown"
    for second, service, event in rows:
        if service == name and second > latest:
            latest, state = second, event
    return state


examples = [
    (([(8, 'address', 'stop'), (2, 'address', 'start'), (9, 'radio', 'warn')], 'address'), 'stop'),
    (([], 'address'), 'unknown'),
    (([(3, 'address', 'start')], 'address'), 'start'),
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

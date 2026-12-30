"""Small teaching model. All observations are fictional."""
def check(rows, name):
    # TODO: Read each row as seconds, service name and event. Return the newest matching event or unknown. Times are unique within this run.
    return None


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

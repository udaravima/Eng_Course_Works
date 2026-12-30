"""Small teaching model. All observations are fictional."""
def check(home, outside, lookup):
    # TODO: Return the first area to check in order of home, outside, name and page.
    return None


examples = [
    ((True, True, False), 'name'),
    ((False, False, False), 'home'),
    ((True, False, False), 'outside'),
    ((True, True, True), 'page'),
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

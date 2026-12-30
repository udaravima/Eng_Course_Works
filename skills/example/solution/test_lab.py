def expired(elapsed, limit):
    # Return True as soon as the wait reaches the limit in seconds.
    return elapsed >= limit


if __name__ == "__main__":
    for seconds, expected in [(4, False), (5, True), (6, True)]:
        result = expired(seconds, 5)
        if result is None:
            print("Edit expired() and run again.")
            break
        if result != expected:
            raise AssertionError(f"At {seconds} seconds expected {expected}, got {result}")
    else:
        print("All examples passed")

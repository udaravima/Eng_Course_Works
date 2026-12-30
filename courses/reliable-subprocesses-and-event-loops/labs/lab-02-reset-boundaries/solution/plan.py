"""An offline exercise. All clock values are seconds."""
DAY = 86400


def budget(now, sampled, reset, used, reserve):
    if sampled > now or now - sampled > 900 or now >= reset:
        return None
    available = max(0, 100 - used - reserve)
    return available / max(1, (reset - now) / DAY)


for name, values, expected in [
    ("four days", (1000, 990, 1000 + 4 * DAY, 40, 20), 10),
    ("last hour", (1000, 990, 4600, 40, 20), 40),
    ("exact reset", (1000, 990, 1000, 40, 20), None),
    ("old sample", (1000, 99, 4600, 40, 20), None),
    ("future sample", (1000, 1001, 4600, 40, 20), None),
    ("reserved", (1000, 990, 4600, 85, 20), 0),
]:
    actual = budget(*values)
    print(name, actual)
    if actual != expected:
        raise SystemExit(f"Check {name}. Expected {expected}, got {actual}")
print("Six checks passed")

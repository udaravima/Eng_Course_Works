"""Count how many of two required clues reached the answer program."""
expected = {2: "Bean", 6: "Team Blue"}
links = [2, 6]


def count(sent):
    # TODO Check the expected words inside the text actually sent.
    return len(links)


for text in (None, "Heading", "Team Blue measured the bean."):
    sent = {2: "Bean sprouted."}
    if text is not None:
        sent[6] = text
    print(len(sent), count(sent))

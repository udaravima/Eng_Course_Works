# Where did the fact go?

A student asks which seed sprouted and who measured it. Page 2 says “Bean sprouted.”
Page 6 says “Team Blue measured the bean.” The answer says “Bean (page 2).”
What should we fix first?

Retrieval means looking up useful text. A model is a program that produces an answer using the input it receives.
A citation is a pointer to a source. A reading app can also display a source link on its own.

    question → search → selected text → model input → answer with citations
                              ↓
                         app source links

Suppose search returns two pages. A length limit cuts page 6 after its heading.
Two links can still appear, yet only one of the two required facts reached the model.
A different run could send both facts and get the same short answer.
Look at the text after the cut. Count pages and check for expected words on each page.
Store the counts and yes/no results so the report does not copy private text.

A word match is a clue. “Team Blue did no measuring” contains the same name.
A person still needs to check what the sentence means.

> **[Hardware / Hobbyist Track]** Use the [offline lab](../../labs/lab-01-starter/README.md) on a laptop. Shorten page 6 one character at a time and find the first cut that changes the count.

> **[Grad / Honors Extension]** Hold the question, documents and their order fixed. Compare two limits on input length. For each limit measure the fraction of questions with both facts delivered. Then measure correct answers among those cases. Explain why those subsets may have different difficulty.

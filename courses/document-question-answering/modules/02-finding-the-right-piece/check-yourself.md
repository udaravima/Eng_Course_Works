# Check yourself

1. Why does word search miss "Slugs were chewing the lettuce" for the question "Which creatures ate our salad?"
2. Your documents are full of part numbers such as K-3 and K-4. Which search do you need, and why?
3. A page has 368 characters. The meaning search reads 180. What will the user notice, and what will the program report?
4. You raise the reading limit, and the fact still doesn't reach the answer program. Where do you look next?
5. Why do we add 1 / (60 + place) and not the two scores?
6. The total was 6 of 10 before your change and is 6 of 10 after it. Did the change do nothing?
7. Search returns a piece with a high score. Is the answer in the document?

## Suggested answers

<details><summary>Answer 1</summary>
The question and the sentence share no useful word. "Creatures" and "slugs", "ate" and "chewing", "salad" and "lettuce" are different words. Word search doesn't know that they belong together.
</details>

<details><summary>Answer 2</summary>
Word search. A part number is an exact string, and word search tells K-3 from K-4. To meaning search the two look almost the same. Keep meaning search as well for questions in everyday words.
</details>

<details><summary>Answer 3</summary>
Questions about the end of the page fail or get a wrong page, unless word search finds the same words there. The program reports nothing, because cutting the text is not an error. You see it only if you count the skipped characters.
</details>

<details><summary>Answer 4</summary>
At the next limit. Follow the one fact through every step: the piece, the list, the text that was sent. In the lab the sending limit cuts the page just before the ice.
</details>

<details><summary>Answer 5</summary>
The scores have different scales. In the lab a word score can be 4.86, and a similarity is never above 1. The word score would nearly always decide. Places mean the same in both lists.
</details>

<details><summary>Answer 6</summary>
Not necessarily. It may have won some questions and lost as many others. Compare the rows.
</details>

<details><summary>Answer 7</summary>
You can't tell from the score. The search returns the best piece it has, even when nothing fits. Somebody or something has to read it.
</details>

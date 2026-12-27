# Check Yourself — Module 08

Answer each question in your own words before you open the answer. If one is hard, the section to reread is named in the answer.

---

### Question 1
All tests of a phone menu pass on the PC. On the real line, nobody can use it, because no key arrives. Why couldn't the tests find that?

<details>
<summary>Show answer</summary>

The tests hand the keys to the program themselves. So they take for granted the very thing that's broken. Only a real call can show it, and one call *before* the work begins is the cheapest. (Sections 1 and 8)

</details>

---

### Question 2
The menu says goodbye after 8 seconds without a key. The warning takes 10 seconds to say. When must the 8 seconds begin, and what goes wrong otherwise?

<details>
<summary>Show answer</summary>

At the end of the speech. If they began with it, the menu would lose patience before the caller has heard the whole question. (Section 2)

</details>

---

### Question 3
Why does a menu need a limit for the whole call, if it already has one for silence?

<details>
<summary>Show answer</summary>

Each key starts the silence limit anew. A bad line or a child that keeps pressing keys would hold the line for ever. (Section 2)

</details>

---

### Question 4
Your friend builds a menu: "If the number is known, the person needs only a PIN from their own phone. If the number is hidden, any PIN will do." What does an attacker do?

<details>
<summary>Show answer</summary>

They hide their number, every time. Then there's only one check to beat, and each guess can hit anybody's PIN. The side door that asks for less is the real door. (Section 4)

</details>

---

### Question 5
A guesser tries one PIN in each call and then hangs up. The menu ends a call after two wrong PINs, and has no other limit. How many guesses does the guesser get?

<details>
<summary>Show answer</summary>

As many as they like. The count belongs to the call, and it's forgotten when the call ends. A second count must belong to the person and last over all calls. (Section 5)

</details>

---

### Question 6
PINs have 4 digits. A person is locked for 20 minutes after 6 wrong tries in a row. How many guesses does somebody get in a day, and how long do they need for all PINs?

<details>
<summary>Show answer</summary>

A day has 72 times 20 minutes, and 6 × 72 = 432 guesses. There are 10,000 PINs, so 10,000 ÷ 432 ≈ 23 days for all, and about 12 on average. That's not much. A fifth digit makes it ten times longer. (Section 5)

</details>

---

### Question 7
For each fault, say what the menu should do: (a) the table of wrong tries can't be read, (b) the menu program is running but stuck, (c) the last check of the spare line is two days old.

<details>
<summary>Show answer</summary>

(a) Nobody gets in. It can't count, so nobody may try. (b) The ordinary phone rings. The program notices the freeze by the old heartbeat, not by "is it running?". (c) The voice leaves that fact out, or says that it's old. It doesn't guess. (Section 6)

</details>

---

### Question 8
The caller has asked for the restart and typed the right PIN again. Then the call breaks off, before the voice says anything. In another call, it breaks off one key *before* the end of the PIN. What happens in each case?

<details>
<summary>Show answer</summary>

In the first call, the restart happens: it was confirmed, and it was waiting for the end of the call anyway. In the second call, nothing happens. Until the second PIN is complete and right, every way out leads to "nothing was done". (Section 6)

</details>

---

### Question 9
"We played 5,000 random calls, and there was never a restart without two right PINs." What do you ask before you believe that this means something?

<details>
<summary>Show answer</summary>

"In how many of them was there a restart *at all*?" If the dice never got that far, the rule was never put to the test. And: does the test notice if you break the program on purpose? (Section 7)

</details>

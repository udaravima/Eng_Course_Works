# Module 08: A Phone Menu You Can Trust

> **Goal:** Build a voice menu that people can ring from outside, that lets the right people in, and that does nothing dangerous when something goes wrong.
>
> **Time:** two sittings of about 40 minutes. Stop after Section 5 if you like.
>
> **Before you start:** nothing. Every word is explained here. [Module 07](../07-voice-over-4g-and-reading-logs/lesson.md), Sections 1 to 4, is a good warm-up, because it shows how a pressed key travels.

---

## 1. The Call Before the Code

A house loses its internet while everybody is out. Now nobody can look what's wrong: the web page, the mails and the remote login all need the internet.

A phone call doesn't. So the plan was: **you ring the house, a voice asks for your PIN, and then it tells you how the house is doing.** If you're allowed to, you can also restart the internet box.

The design was written, and it looked complete. But it depended on one thing that nobody had shown yet: that the house *hears the keys you press*. The design said so itself. So its first step was not code. It was one phone call: ring the house, press every key on the keypad, and look at what our programs see.

They saw nothing. Not one key.

The phone line had moved from 2G to 4G shortly before, and on 4G a key isn't a beep in the sound any more. ([Module 07](../07-voice-over-4g-and-reading-logs/lesson.md) tells you where the keys had gone, and how they were found.)

Think about what would have happened without that call. We'd have written the menu. We'd have tested it on a PC, where the test *hands* the keys to the program. Every test would have passed. And then nobody could have used it.

> **Before you build, write down what your design takes for granted. Test the thing that would hurt most, with the cheapest test you can find.** Here that was a phone call.

### The house in this lesson

From here on we use a made-up house with made-up people: Alex, Sam and Kim. The ideas come from a real menu, but **all names, numbers, PINs and limits here are invented, and different from the real ones on purpose.** A public text shouldn't tell anybody how often they may guess.

| In our house | Value |
| :--- | :--- |
| PIN | 5 digits, one per person |
| Menu | `1` hear the report, `2` restart the internet box, `0` finish |
| Wrong PINs in one call | the 2nd ends the call |
| Wrong PINs in a row, over all calls | the 4th locks that person out for 30 minutes |
| Silence | after 8 s one reminder, after 8 s more goodbye |
| Longest call | 120 s |

---

## 2. A Call Is a State Machine

What does the key `2` mean? It depends. While you type your PIN, it's a digit. In the menu, it means "restart the box". So the program has to remember **where in the call we are**.

Three words, and you have the whole idea:

- **State:** what the program remembers. Here: which place we're in, what was typed, how many PINs were wrong.
- **Event:** something that happens. A key. Silence. The caller hangs up.
- **Action:** what the program does about it. Say something. Check a PIN. Hang up.

A **state machine** is a program that is written as one rule: *in this state, when this event comes, do these actions and go to that state.*

```mermaid
stateDiagram-v2
    [*] --> PIN: known phone, not locked
    [*] --> OVER: unknown phone, or locked
    PIN --> MENU: right PIN
    PIN --> PIN: 1st wrong PIN
    PIN --> OVER: 2nd wrong PIN
    MENU --> MENU: 1 (report)
    MENU --> CONFIRM: 2 (restart), if allowed
    MENU --> OVER: 0
    CONFIRM --> MENU: star, or 1st wrong PIN
    CONFIRM --> OVER: 2nd wrong PIN
    CONFIRM --> OVER: right PIN again
```

(To keep the picture readable, it leaves out silence, the time limit and a lock that begins during the call. They can end the call, too.)

Here is one call, step by step. Alex types a PIN, asks for the restart, and changes their mind:

| Event | State before | Actions | State after |
| :--- | :--- | :--- | :--- |
| `4` `8` `2` `1` `3` | PIN | none, the digits are kept | PIN |
| `#` | PIN | check this PIN | PIN, waiting for the answer |
| answer: right | PIN, waiting | say the choices | MENU |
| `2` | MENU | say the warning | CONFIRM |
| `*` | CONFIRM | say "nothing was done", say the choices | MENU |

### The events that people forget

Keys are easy. These are the ones that beginners leave out:

- **Nothing happens.** The caller has put the phone in a pocket. Without a rule for silence, the line stays busy for ever.
- **The call never stops.** A bad line, or a child, presses keys without end. There is never any silence. So you need a second limit for the whole call.
- **The caller hangs up** in the middle of anything.
- **An answer comes late.** Checking a PIN takes a moment. If the call has ended meanwhile, the answer "right" must do nothing.

A good habit: draw a table with one row for each state and one column for each event. **Every box needs an answer.** "Nothing happens" is a fine answer. An empty box is a bug that waits for its day.

### When does the silence begin?

"8 seconds without a key" sounds clear. It isn't. Our warning before the restart takes about 10 seconds to say. If the 8 seconds began when the voice *starts*, the program would lose patience before the caller has heard the question.

So **count from the end of the speech.** And let people press keys while the voice is talking. Someone who rings every week knows the text by heart.

### What to forget

Suppose you've typed `4` `8` `2`, then somebody rang at the door. After 8 seconds the voice says again: "Please type your PIN." So you type `48213#`.

If the program still remembers the `482`, it now has `48248213`. Wrong PIN, and you did nothing wrong. **When you ask the question again, forget the half answer.** And don't count it as a wrong try.

---

## 3. Wrong Isn't Always Guilty

A wrong PIN can come from a thief, or from a thumb. Be strict where it matters and kind everywhere else:

| What happened | What the menu does |
| :--- | :--- |
| A wrong digit, noticed in time | `*` starts the PIN again. It isn't a try. |
| `#` with nothing typed | Nothing. It isn't a try. |
| Too many digits, `48213999#` | It's a wrong PIN. |
| One wrong PIN | One more chance |

The third row has a trap. A lazy program keeps the first five digits and throws the rest away. Then `48213999` turns into `48213`, and a wrong PIN has become the right one. So keep a few more digits than a PIN has, and compare *all* that you kept.

Why not end the call at the first wrong PIN? Because on a real line, keys sometimes go wrong without anybody's fault. On our 4G line, a key that was held down for long could be counted more than once ([CS-06](../../case-studies/cs-06-keys-through-another-door.md)).

**People also type ahead.** They don't wait until the phone system has connected them. While the real menu was being planned, a look at the old code showed that keys pressed in that short moment were simply dropped, so the first digits of a PIN would have been lost. Now they're kept and handed over as soon as the menu is there. (That repair has been tested on a PC.)

### Your words are part of the program

A menu on a screen shows its buttons. A menu on the phone has only its words. The real one was going to ask people to press "**star**". A speech recogniser (a program that writes down what it hears) checked the recordings. It wrote "**start**", for all five computer voices that we tried. If a program mishears it, a person on a bad line can, too. The sentence got other words around the "star".

---

## 4. Who Are You? Two Weak Checks

You need to know who's calling before you let them restart anything. The phone gives you two hints.

### The number alone is not proof

Your phone shows the caller's number. It looks like a fact. It's only a **claim**: the other side's network says so, and it can be made to say something else. That's called *spoofing* (faking). RFC 7340, a public document about exactly this problem, says that internet telephony gave attackers "new and inexpensive tools to impersonate or obscure calling party numbers". It names "hacking voicemail boxes" as one use.

So a menu that trusts the number opens for everybody who knows Alex's number. Many people know it.

### A PIN alone is weak, too

A PIN of 5 digits has 100,000 possibilities. That sounds like many. A program can dial all day. And with a PIN *alone*, anybody can try, from any phone. It gets worse with more people: if ten people have a PIN, each guess has ten chances to hit one.

### Both together

Give each person a PIN of their own, **and let it count only from that person's phone.** The number says *whose* PIN we expect. The PIN is the lock.

| Who's calling? | Number only | PIN only | Both together |
| :--- | :--- | :--- | :--- |
| A stranger who dials around | out | may guess everybody's PIN | out |
| Somebody who fakes Alex's number | **in** | may guess everybody's PIN | may guess Alex's PIN only, and gets locked out |
| Somebody who has seen Sam type the PIN | out | **in** | out, unless they also have Sam's phone or fake its number |
| Somebody with Alex's phone *and* PIN | in | in | in |

The last row is honest: nothing here stops that person. Two weak checks don't make a perfect one. They make the attacker need two different things.

There's a price. From a borrowed phone, your own PIN doesn't work.

### What if the number is hidden?

Callers can hide their number. In mobile networks this is an official service. It lets the caller "prevent presentation of its line identity to the called party" (3GPP TS 22.081, Section 2.1). Sometimes there's no number for technical reasons.

It's tempting to be nice: "No number? Then we'll ask for the PIN only." Think like an attacker for a moment. They'd hide their number *every time*, because that way they have only one check to beat. **A side door that asks for less than the front door is the real door.**

So a hidden number is treated like an unknown phone: no menu.

And here's a trap that's easy to build, although it looks silly once you see it. Kim is on the list, but nobody has written down Kim's number yet. The field is empty. A hidden caller has an empty number, too. Now the program compares: `"" == ""`. True! The unknown caller has become Kim. **Before you compare two things, make sure that both are there.**

### The PIN again

Before the restart, the menu asks for the same PIN a second time. What's that good for?

- It stops a slip of the finger. Nobody types five digits by accident.
- It stops somebody who grabs the phone after you've typed the first PIN.
- It does **not** stop somebody who knows the PIN. Don't tell yourself that it does.

---

## 5. Counting the Wrong Tries

Now the arithmetic. How long does it take to guess Alex's PIN, if someone fakes Alex's number?

**Without a lock.** Two guesses in each call, then dial again. [Lab 06](../../labs/lab-06-phone-menu-that-fails-safe/README.md) plays this for one simulated day and gets 8,336 guesses. 100,000 ÷ 8,336 = **12 days** for all PINs.

**With our lock.** 4 guesses, then 30 minutes of nothing. A day has 48 half hours: 4 × 48 = 192 guesses. 100,000 ÷ 192 = 521 days for all PINs, or about 260 days on average. One more digit makes both ten times longer. And a good house sends a message at every lock, so nobody guesses for 260 days in secret. (The lab leaves the message out.)

Two more things to do:

- **Refuse PINs that people try first**, such as `11111` or `12345`. A guesser doesn't start at a random place.
- **Don't store the PIN itself.** Store a *salted hash*: a number computed from the PIN and some random characters (the *salt*), which can't be computed backwards. But don't trust it too much. Whoever gets that file can try all 100,000 PINs at home, with no lock to stop them. At a tenth of a second each, that's 10,000 s, less than three hours. **For a short PIN, the real protection is that nobody else can read the file.**

### Where does the count live?

There are two counts, and beginners often have only the first:

| Count | Belongs to | Forgotten when |
| :--- | :--- | :--- |
| wrong PINs in this call | the call | the call ends |
| wrong PINs in a row | the *person* | a right PIN comes, or the lock is over |

If you only count per call, hanging up is a free reset button. The guesser takes one or two tries, hangs up, and dials again.

It also has to hold when **two calls run at once**. Suppose the program looks at the lock only when a call begins. A guesser opens two calls. The first one gets Alex locked. The second one began before that, so it may go on. The cure: **look at the lock again right before each check.**

### Count first, compare second

Here are two ways to write the check. They look the same:

```text
A:  compare the PIN  ->  if it's wrong, write down the try
B:  write down the try  ->  compare the PIN  ->  if it's right, set the count to 0
```

They differ when something breaks in the middle. In A, if the try can't be written down, the guesser has already had an answer, and the count stays where it was. In B, no note means no comparison, so there's nothing to learn. **B is the safe order.**

> **Halfway.** Good place for a break. Can you say in one sentence why the count must belong to the person and not to the call?

---

## 6. When It Breaks, Which Way Does It Fall?

Everything breaks one day. You can't choose *if*. You can choose *what it does then*. A lift that loses power stays where it is, with the brakes on. Somebody thought about that beforehand.

For our menu, "safe" has three different meanings. Don't mix them up:

| Question | If it isn't clear … | Because |
| :--- | :--- | :--- |
| **May this person in?** | … nobody gets in. | A closed menu is a nuisance. An open one is a danger. |
| **Can the menu answer at all?** | … the ordinary phone rings, as if there were no menu. | It's still a phone. A caller must never hang in silence. |
| **Is this fact true?** | … the voice leaves it out. | A wrong "all is well" is worse than no answer. |

Engineers call the first kind *fail closed*. The second one is called *falling back*.

### Two holes that only showed when somebody asked "what if?"

Both are real. Reviewers found them by reading the code, before the menu was ever switched on. No test had failed.

**The full note.** The wrong tries of each person are kept in a small table with a fixed number of places. What if it's full, and a new person types a wrong PIN? There's no place to count it. The first version looked, found no entry for this person, and concluded: "no wrong tries, not locked". So that person could have gone on guessing, call after call. The lock was gone, and nothing would have looked wrong, because everybody with the right PIN still got in. Now a full table counts as **locked**.

It's a pattern worth remembering: *"I found nothing" is not the same as "there is nothing".*

**The frozen program.** Before the phone system hands a call to the menu, it checks if the menu program is running. If it isn't, the ordinary phone rings. Good. But a program can be running *and* stuck, waiting for something that never comes. The check said "it's there", and the caller would have listened to silence without end.

The cure is a **heartbeat**: while it works, the program writes the time into a small file every few seconds. The check now asks "how old is the last heartbeat?", not "is there a process?". With invented numbers: it beats every 5 s, and after 20 s without one the ordinary phone rings. And because a program can also freeze in the *middle* of a call, the phone system has a time limit of its own.

> **A process that exists is not a program that works.** Ask for a sign of life.

### The dangerous step

The restart cuts the internet *and the phone line*, so it saws off the branch you're sitting on. In the worst case the box doesn't come back, and somebody has to go home. The menu handles it like this:

1. **Say what will happen**, before the question: what gets cut, and for how long.
2. **Ask for the PIN again.**
3. **Until then, nothing happens.** Hang up, stay silent, or type something wrong: no restart.
4. **Do it after the call.** Otherwise the caller hears a dead line and doesn't know if it worked.
5. **Only one at a time.** If a restart is waiting already, a second one is refused, and the voice says so.

Look at number 3 again. Every way out, planned or not, ends in "nothing was done". That's what a **safe state** is: the place where the system may stay for as long as you like, and no harm comes of it.

### Say only what you know

The menu reads out facts: "the main line works". Where a fact comes from an old file, or a check hasn't run lately, the voice leaves it out.

Even true sentences get old. After a restart, one recording was going to say that a connection "**didn't come back**". The program knew this from one look, right after the restart. The sentence would have been said for a whole day. By then the connection might have been back for hours. The new words are "**wasn't back right after it**". That stays true for ever.

---

## 7. How to Test It Without Ringing Anybody

You could test with a phone. One call takes half a minute, and you'd need hundreds: every wrong key in every place. You'd stop after ten.

The trick is to cut the program in two ([Module 04](../04-event-loops-and-pure-state-machines/lesson.md) shows the same cut in C):

```text
 +--- the shell: telephone, voice, clock, files ------------------------+
 |                                                                      |
 |   events                   +------------------+    actions           |
 |   key, silence, hang-up -> |    the brain     | -> say, check a PIN, |
 |   the answer to a check    |  (only decides)  |    hang up           |
 |                            +------------------+                      |
 +----------------------------------------------------------------------+
```

The **brain** is one *pure function*. That means: the same input always gives the same output, and it touches nothing else. No telephone, no clock, no file.

```python
new_state, actions = step(state, event)
```

A test can now play a whole call as a list:

```python
state, actions = step(State(where=CONFIRM), ("key", "*"))
assert state.where == MENU
assert actions == [("say", "back"), ("say", "choices")]
```

The time is only a number that you pass in. So "30 minutes later" costs nothing: you add 1800.

### Three kinds of tests

1. **The calls you think of.** Right PIN, wrong PIN, silence. Write them by hand.
2. **The calls nobody thinks of.** Let the computer throw dice: 5,000 calls with events in any order. You can't write down the right answer for each. But you can check rules that must *always* hold: "never a restart without two right PINs", "after the goodbye nothing happens", "two silences end the call". Such a rule is called an **invariant**.
3. **The tests of the tests.** Break the program on purpose, and see if a test notices. When we wrote Lab 06 we did this with 24 mistakes. The tests caught 23, so we had to add one. Some, such as *a key after the goodbye still does something*, were caught by the dice alone.

And check that the dice really got there. If none of the 5,000 random calls ever reached the restart, "no wrong restart in 5,000 calls" means nothing. So the test also counts how many got one.

---

## 8. What Only a Real Call Can Show

A PC test hands your program the events that *you* believe in. It can't tell you that the world sends other ones. Compare:

| Question | PC test | Real call |
| :--- | :---: | :---: |
| Does the 4th wrong PIN lock? | yes | slow |
| Is there any order of events that gives a restart without a PIN? | yes, thousands of orders | no |
| Do the keys arrive at all? | **no** | yes |
| Is a long press one key or several? | **no** | yes |
| Can you understand the voice on a mobile phone? | **no** | yes |
| Do *ordinary* calls to the house still work with the menu on? | partly | yes |

The big surprises of this project came from real calls that were made *early*: the keys that weren't in the sound, and the long press that counted many times. Both were found and worked on before the menu was built on top of them. (The long press isn't fully settled yet. [CS-06](../../case-studies/cs-06-keys-through-another-door.md) says where it stands.)

So the first calls to the finished menu were almost boring. The caller was known by the number. A wrong PIN was refused, the right one was let in, and the count went back to zero. The voice was clear. And one of the first calls went to the *ordinary* phone, to see that nothing old had been broken. **Boring is what you want on the first day.** The surprises should be behind you.

### Write down what you haven't tried

"It works" is too big a sentence. After those calls, the notes had two columns: *shown in a real call* and *not shown yet*. Some paths had only been tested on a PC, and the instructions for the people who use it say so, too.

That isn't modesty. The next person decides what to rely on by reading your notes. "Not tried yet" helps them. A silent gap hurts them.

---

## 9. Your Checklist for Any Menu

1. **What do I take for granted?** Test the most dangerous guess first, for real.
2. **Draw states and events as a table.** Is any box empty?
3. **Two limits:** one for silence, one for the whole call.
4. **Who may in?** What if the number is hidden, empty or faked?
5. **Where does the count live?** Try hanging up. Try two calls at once.
6. **What if it breaks here?** Ask it at every line that reads or writes something.
7. **Where's the safe state?** Does every way out lead there?
8. **Cut out the brain** and throw dice at it.
9. **Ring it for real.** Then write down what you haven't tried.

> **[Hardware / Hobbyist Track]**
> Keys take different paths to the menu. A desk phone in the house sends them as packets to the phone system. On a 4G line, they have to be fetched from the radio chip first ([Module 07](../07-voice-over-4g-and-reading-logs/lesson.md)). But in the end the menu program gets one small message for each key. With Asterisk's AudioSocket that's a frame of kind `0x03` ([Hardware Blueprint, Section 6.2](../../reference/hardware-blueprint.md#62-audiosocket-binary-tlv-frame-format)). The brain of the menu doesn't know or care where the key came from. So one menu can serve both.
> **Logs:** a pressed key may be part of a PIN. Hide it inside the one function that writes the log, not at each place that calls it. Then nobody can forget it.
> **Safety:** a menu on a real line must never be able to dial out ([Module 03](../03-embedded-security-and-trust-boundaries/lesson.md), Section 3). And try the restart only while somebody is at home.

> **[Grad / Honors Extension]**
> 1. **Signed numbers.** RFC 8224 adds a signature to a call in internet telephony (SIP). It assures the other side that some authority lets this caller use this number. What does it *not* tell you, even if every network used it? (Who is holding the phone?)
> 2. **How strict is strict?** NIST SP 800-63B-4, Section 3.2.2, allows no more than 100 wrong tries in a row on one account, and then the way in must be *disabled*. Our lock is much faster, but it opens again after 30 minutes, for ever. Does our house meet that rule? Design one that does, and say what it costs Alex.
> 3. **The lock as a weapon.** Whoever fakes Alex's number and types nonsense locks *Alex* out. OWASP's Authentication Cheat Sheet warns about this for every kind of account lock. Compare: a lock for a fixed time, a delay that doubles with each wrong try, and a second way in that the attacker can't reach. Can you have both, few guesses and no lock-out?
> 4. **One step or two?** Two callers confirm a restart in the same second. Between "is one waiting already?" and "remember that one is waiting", the other call could slip in, and both would hear "I'll restart it". With one thread and both parts done in one step this can't happen. Name what you pay for it if the PIN check inside that step takes 0.1 s and the sound needs a new frame every 20 ms.

---

## Next Step

1. Answer [check-yourself.md](./check-yourself.md) in your own words.
2. Do [Lab 06: A Phone Menu That Fails Safe](../../labs/lab-06-phone-menu-that-fails-safe/README.md). You'll write the brain of this menu and attack it for a whole simulated day.
3. Read [CS-07: The Rule That Ate the Last Digit](../../case-studies/cs-07-the-rule-that-ate-the-last-digit.md). It's a fault that turned up when somebody asked "how do I try this menu from inside the house?".

### Sources

- [RFC 7340](https://www.rfc-editor.org/rfc/rfc7340.html), abstract and Section 2 (faked caller numbers) and [RFC 8224](https://www.rfc-editor.org/rfc/rfc8224.html) (signed caller identity in SIP)
- [3GPP TS 22.081, version 19.0.0](https://www.etsi.org/deliver/etsi_ts/122000_122099/122081/19.00.00_60/ts_122081v190000p.pdf), Section 2.1 (hiding the number)
- [NIST SP 800-63B-4](https://pages.nist.gov/800-63-4/sp800-63b.html), Section 3.2.2 (limiting wrong tries)
- [OWASP Authentication Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/Authentication_Cheat_Sheet.html), account lockout

*All outside links were opened and checked on 2026-12-27.*

# CE14: Merge the claims

A coding exercise of the course, for the Udemy coding exercise tool. It follows the lecture "In Practice: Merging Claims and Keeping Their Sources". Language: Python 3.10. Standard library only. No model is called, and no API key is needed.

| File | What it is in Udemy |
| --- | --- |
| `exercise.py` | The file that the student gets |
| `solution.py` | The solution file. In Udemy it has the name `exercise.py` too |
| `evaluate.py` | The evaluation file: eleven unit tests, each with a message for the student |

## The texts for Udemy

**Title:** Merge the claims

**Learning objective:** Bring the claims of several subagents together so that every value keeps its sources, and a conflict stays visible.

**Instructions:**

The EShopClaude shop looks for a supplier of docking stations. One subagent has read the documents of the suppliers, and another one has read web pages. Both report claims, and some claims are about the same thing. For example, Harbor Dock promises a delivery in 10 days, and a survey of shops says 17.

Complete the function `merge_claims(claims)`. It returns a dict with one entry for every topic of every supplier. The file shows the form of an entry.

What the team wants:

- A reader asks for every number in the report: who says so, and when?
- The report shows where the sources do not agree. Which number we believe is a decision of the coordinator, and not of this function.
- When two subagents have read the same document, it is one source and not two.

This text does not say what to do with two different numbers: decide it yourself. Before you write code, answer one question. The survey is newer than the promise of the supplier. Does that settle it?

How this exercise differs from the code of the lecture: here an entry is only contested or not. The code of the lecture also knows a change over time, when one publisher gives a new value later. The dates are kept here too, so a reader can see it.

**Hints:**

1. `entries.setdefault(key, {...})` gives you the entry of a key, and makes a new one when there is none.
2. Look first if the entry has the value of the claim already. Then only a source comes in.
3. An entry is contested when it has more than one value.

**Solution explanation:**

The solution goes through the claims one time. The key puts the claims about one topic of one supplier together, so a price never meets a delivery time. A value that is there already gets one more source. A new value gets a place of its own, and from then on the entry is contested.

The function never picks a value. The newest number, the number of the majority and the average all look like a good answer, and each of them hides the conflict. The supplier can promise 10 days, and the shops can wait 17: both are true sentences about two different things. The coordinator, or a person, needs both numbers with their sources to see this.

The sources and their dates are a part of the result. A report that only says "10 to 17 days" has lost them, and nobody can check it any more.

## Check your own answer here

Write your answer into `exercise.py` in this folder. Then run the evaluation file:

```text
cd exercises/ce14_merge_the_claims
python -m unittest evaluate
```

You should see `Ran 11 tests` and `OK`. A test that fails shows one sentence or more that say what to change. To go back to the root of the repository: `cd ../..`.

The tests of the repository check something else: that our solution passes, and that the unsolved file fails. So `python -m pytest tests/exercises -q` fails after you have solved the exercise in this folder. That is no fault of your answer.

## What the tests of the repository prove

`tests/exercises/test_ce14.py` runs the evaluation file against the solution, which must pass. It runs it against the file of the student, which must fail, and against eleven wrong solutions, which must fail too. Among them are the newest value, the first value, the value of the majority, the average, a second source that gets lost, and a source without its date: each one gets the message that explains its fault. Two other right ways to write the function pass.

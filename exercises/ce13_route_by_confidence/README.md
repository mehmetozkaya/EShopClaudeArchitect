# CE13: Route by confidence

A coding exercise of the course, for the Udemy coding exercise tool. It follows the lecture "In Practice: Routing Extractions by Confidence". Language: Python 3.10. Standard library only. No model is called, and no API key is needed.

| File | What it is in Udemy |
| --- | --- |
| `exercise.py` | The file that the student gets |
| `solution.py` | The solution file. In Udemy it has the name `exercise.py` too |
| `evaluate.py` | The evaluation file: fourteen unit tests, each with a message for the student |

## The texts for Udemy

**Title:** Route by confidence

**Learning objective:** Decide which extracted values a person checks, with limits that come from labeled data.

**Instructions:**

A model reads the supplier invoices of the EShopClaude shop, and it gives a confidence from 0.0 to 1.0 for every value. The finance team has two people who can check values. So your code decides which values they see.

The team has measured first. It compared 20 documents of each kind with the paper, and it wrote down the lowest confidence that is safe: one for each kind of document and each field. This is the table `LIMITS`.

Complete the function `for_a_person(document, limits)`. It returns a list with the names of the fields that a person checks. All other fields go to the accounting system by themselves.

What the team knows:

- In one place of the table stands `None`. There the wrong values were as sure as the right ones.
- Sometimes a document contradicts itself. Then nobody can say which of its values is wrong.
- The loop with the retries has a gap. In one run the first answer had an order number, the retry came back with nothing, and no check saw it.
- Many invoices print no due date. A missing value is often right.

This text does not tell you what follows from these four points: decide it yourself. Before you write code, answer one question. Next week a kind of document comes in that is not in the table: who checks it?

How this exercise differs from the code of the lecture: here one function decides for a whole document, and it returns names and no reasons.

**Hints:**

1. The key of the table has two parts: `(document["kind"], name)`.
2. `limits.get(key)` returns `None` when the table has no such key.
3. A value is lost when `first` holds something and `value` is `None`.

**Solution explanation:**

The solution looks at the document first: when it contradicts itself, a person checks every field. Then it decides field by field. The limit comes from the table, for this kind of document and this field. `limits.get` gives `None` in two cases: the team found no safe limit, or nobody has checked this kind of document yet. Both mean the same for the router, so a person checks the value.

A value that a retry lost goes to a person at every confidence. A `None` that was there from the start is another case: the model says that the paper prints no such value, and the confidence tells how sure it is.

One limit for all fields would be shorter, and it would be wrong in two ways. It sends good values of a PDF to a person, and it lets wrong order numbers of a scan pass. A confidence becomes useful only after somebody has compared it with the truth.

## Check your own answer here

Write your answer into `exercise.py` in this folder. Then run the evaluation file:

```text
cd exercises/ce13_route_by_confidence
python -m unittest evaluate
```

You should see `Ran 14 tests` and `OK`. A test that fails shows one sentence or more that say what to change. To go back to the root of the repository: `cd ../..`.

The tests of the repository check something else: that our solution passes, and that the unsolved file fails. So `python -m pytest tests/exercises -q` fails after you have solved the exercise in this folder. That is no fault of your answer.

## What the tests of the repository prove

`tests/exercises/test_ce13.py` runs the evaluation file against the solution, which must pass. It runs it against the file of the student, which must fail, and against fourteen wrong solutions, which must fail too. Among them are one limit for all fields, the average of a document, a limit of zero for a new kind of document, every `None` to a person, no `None` to a person, and a router that trusts a sure `None`: each one gets the message that explains its fault. Two other right ways to write the function pass.

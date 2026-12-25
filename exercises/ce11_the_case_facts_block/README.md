# CE11: The case facts block

A coding exercise of the course, for the Udemy coding exercise tool. It follows the lecture "In Practice: The Case Facts Block and Trimmed Tool Results". Language: Python 3.10. Standard library only. No model is called, and no API key is needed.

| File | What it is in Udemy |
| --- | --- |
| `exercise.py` | The file that the student gets |
| `solution.py` | The solution file. In Udemy it has the name `exercise.py` too |
| `evaluate.py` | The evaluation file: ten unit tests, each with a message for the student |

## The texts for Udemy

**Title:** The case facts block

**Learning objective:** Take the exact values of a support case from the tool results, with one entry for each order, so that no summary can lose them.

**Instructions:**

A customer of the EShopClaude shop writes for two days, about several orders. The older messages become a summary. A model writes this summary again and again, and it can lose an amount or a date. So the shop keeps the exact values in a block of case facts, and this block stands in every request.

Complete the function `case_facts(results)`. It gets the tool results of the conversation, the oldest one first, and it returns the facts.

- A result of `lookup_order` tells about an order: `"status"`, `"ordered"`, `"paid"`, and two more fields, `"carrier"` and `"campaign"`.
- A result of `process_refund` tells about a refund: `"status"`, `"amount"` and `"back_by"`.
- Both have `"tool"` and `"order_id"`.

Return a dict. Its keys are the order numbers. Each value has four fields: `"status"`, `"ordered"`, `"paid"` and `"refunds"`, a list with the `"amount"` and the `"back_by"` of each refund that brings money back.

This text does not give you every rule: decide them yourself. Before you write code, answer three questions. An order can be looked up two times: which status is true? Both kinds of result have a field `"status"`: do they mean the same? And which refund would be a wrong promise in the block?

How this exercise differs from the code of the lecture: the lecture writes the block as text for the model. Here your function returns the values, and the tests compare them.

**Hints:**

1. `facts.setdefault(number, {"refunds": []})` gives the entry of an order, and it makes one when there is none.
2. Take the fields one by one. `update(result)` would also bring in the fields that nobody needs.
3. Look at `result["tool"]` first: then you know what `"status"` means.

**Solution explanation:**

The solution goes through the results one time. A lookup writes three values into the entry of its order. When the order is looked up again, the newer status takes the place of the old one, and the list of refunds stays as it is.

A refund goes into the list of its order, with its amount and its day. Only an approved refund counts: a denied one brings no money back, and in the block it would read like a promise. The status of the refund never touches the status of the order.

The code changes no value. It does not round, and it does not add two refunds together, because the customer can ask for each of them. The carrier and the campaign stay out: the block stands in every request, so each field costs tokens every time.

## Check your own answer here

Write your answer into `exercise.py` in this folder. Then run the evaluation file:

```text
cd exercises/ce11_the_case_facts_block
python -m unittest evaluate
```

You should see `Ran 10 tests` and `OK`. A test that fails shows one sentence or more that say what to change. To go back to the root of the repository: `cd ../..`.

The tests of the repository check something else: that our solution passes, and that the unsolved file fails. So `python -m pytest tests/exercises -q` fails after you have solved the exercise in this folder. That is no fault of your answer.

## What the tests of the repository prove

`tests/exercises/test_ce11.py` runs the evaluation file against the solution, which must pass. It runs it against the file of the student, which must fail, and against thirteen wrong solutions, which must fail too. Among them are a function that copies every field of every result, one that takes the status of a refund for the status of the order, one that loses the refund at the next lookup, one that keeps a denied refund, and one that takes the refund off the price: each one gets the message that explains its fault. Three other right ways to write the function pass.

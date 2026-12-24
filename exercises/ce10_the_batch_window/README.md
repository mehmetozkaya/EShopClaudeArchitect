# CE10: The batch window

A coding exercise of the course, for the Udemy coding exercise tool. It follows the lecture "In Practice: The Batch Plan with custom_id". Language: Python 3.10. Standard library only. No batch is sent, and no API key is needed.

| File | What it is in Udemy |
| --- | --- |
| `exercise.py` | The file that the student gets |
| `solution.py` | The solution file. In Udemy it has the name `exercise.py` too |
| `evaluate.py` | The evaluation file: ten unit tests, each with a message for the student |

## The texts for Udemy

**Title:** The batch window

**Learning objective:** After a batch, find the failed documents by their custom_id, and decide for each one if another batch still keeps the promise.

**Instructions:**

The EShopClaude shop sends the invoices of its suppliers to the Message Batches API. A batch costs half the price of the synchronous API, and it can take up to 24 hours. The shop promises accounting a record at most 30 hours after an invoice arrives.

A batch has ended. Most documents have their record, and some failed. Decide what goes out again.

Complete the function `next_round(documents, results)`.

- `documents` says for the `custom_id` of each document how many hours ago it arrived.
- `results` has one entry for each document, with its `"custom_id"` and its `"type"`: `succeeded`, `errored` or `expired`. The API gives the results back in any order.
- `PROMISE_HOURS` and `PROCESSING_HOURS` are given.

Return a dict with two lists of `custom_id`s, each one in the order of `documents`:

- `"batch"`: the documents for the next batch. It goes out right now, and it costs half the price.
- `"now"`: the documents for the synchronous API. It answers at once, and it costs the full price.

The shop takes the cheaper way whenever the promise is safe.

This text does not give you the formula: decide it yourself. Before you write code, answer two questions. Most batches end within one hour, so a document with an error can still be young: may the shop count on such a fast batch the next time? And how many hours of the promise must be left, so that another batch is in time?

How this exercise differs from the code of the lecture: the lecture also keeps two hours to spare, and it splits a document that was too long. Here every failed document goes out as it is, and you decide its way.

**Hints:**

1. `{one["custom_id"]: one["type"] for one in results}` finds the type of a document by its `custom_id`, in any order.
2. A document that arrived 5 hours ago has 30 - 5 = 25 hours of the promise left.
3. Go through `documents`, and not through `results`: then both lists have the right order.

**Solution explanation:**

The solution first puts the results into a dict with the `custom_id` as its key, because their order says nothing. Then it goes through the documents. A document that succeeded has its record, so it does not go out again.

For every failed document, the solution counts the hours that are left of the promise. Another batch can take 24 hours, so at least 24 hours must be left. Then the document waits for the next batch and costs half the price. With fewer hours, it goes to the synchronous API at once.

An expired document has waited at least 24 hours, so at most 6 of the 30 hours are left, and it always goes to the synchronous API. The solution needs no line of its own for this: the same calculation says it.

Most batches end much earlier. But the API gives no guarantee, so a promise cannot build on it. The same calculation says how often a shop sends its batches: 30 hours minus 24 hours leaves 6, so no document may wait longer than 6 hours for its batch. The example of the exam guide uses windows of 4 hours, which leaves some time to spare.

## Check your own answer here

Write your answer into `exercise.py` in this folder. Then run the evaluation file:

```text
cd exercises/ce10_the_batch_window
python -m unittest evaluate
```

You should see `Ran 10 tests` and `OK`. A test that fails shows one sentence or more that say what to change. To go back to the root of the repository: `cd ../..`.

The tests of the repository check something else: that our solution passes, and that the unsolved file fails. So `python -m pytest tests/exercises -q` fails after you have solved the exercise in this folder. That is no fault of your answer.

## What the tests of the repository prove

`tests/exercises/test_ce10.py` runs the evaluation file against the solution, which must pass. It runs it against the file of the student, which must fail, and against ten wrong solutions, which must fail too. Among them are a second batch for every failed document, no second batch at all, a plan that counts on one hour, results that are read in their order, and all documents once more: each one gets the message that explains its fault. Three other right ways to write the function pass.

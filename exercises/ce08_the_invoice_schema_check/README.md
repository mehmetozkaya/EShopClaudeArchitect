# CE08: The invoice schema check

A coding exercise of the course, for the Udemy coding exercise tool. It follows the lecture "In Practice: The Supplier Invoice Schema". Language: Python 3.10. Standard library only. No model is called, and no API key is needed.

| File | What it is in Udemy |
| --- | --- |
| `exercise.py` | The file that the student gets |
| `solution.py` | The solution file. In Udemy it has the name `exercise.py` too |
| `evaluate.py` | The evaluation file: thirteen unit tests, each with a message for the student |

## The texts for Udemy

**Title:** The invoice schema check

**Learning objective:** Decide which fields of an extracted record may be empty, when "other" needs a detail, and which error only a program can find.

**Instructions:**

The suppliers of the EShopClaude shop send invoices, credit notes, and now and then something else. A model reads each document and gives us one record. A program checks the record before accounting sees it.

What we know about the documents:

- Every document names its supplier. Every document has amounts and a total.
- Some invoices print no day of payment.
- Most documents are invoices or credit notes. For every other kind of document the model writes `"other"`, and names the kind in `kind_detail`.

What we know about a record:

- `None` means: the document does not say it.
- The model can leave a field out of the record.

Complete the function `wrong_fields(record)`. It returns the names of the fields that are wrong, as a list, in the order of `FIELDS`. When a sum is wrong, the wrong field is `total`. When the record has no amounts, there is no sum to check.

This text does not list the rules: decide them yourself. Before you write code, answer two questions. For which fields is `None` an honest answer, and for which one does it hide a mistake? And if a field is not in the record at all, is that the same as `None`?

How this exercise differs from the code of the lecture: there, a JSON schema describes the fields, and the API makes the model follow it. Here you write such a check yourself, and you add the one check that no schema can make.

**Hints:**

1. `name not in record` finds a field that was left out. `record.get(name)` reads a field without an error when it is not there.
2. Collect the wrong names first. In the end, `[name for name in FIELDS if name in wrong]` puts them in the right order.
3. Do not add up `None`. Check `amounts` and `total` before you calculate.
4. `round(value, 2)` compares cents, and not the small rest that Python keeps after `0.1 + 0.2`.

**Solution explanation:**

The solution first collects every field that is not in the record. Then it looks at the four fields that every document has: `None` is an error there, because the reading failed. `due_date` is not one of them. An invoice can lack this day, and `None` says so. If the check refused it, the model could only invent a date.

The kind must be one of the known words, because a program decides with it. `"other"` keeps this list short, and it is honest only together with `kind_detail`.

At last the solution adds up. The record of a wrong sum has the right form in every field, so a schema accepts it. Only a program that calculates finds this error. This is the difference between an error of the form and an error of the meaning.

## Check your own answer here

Write your answer into `exercise.py` in this folder. Then run the evaluation file:

```text
cd exercises/ce08_the_invoice_schema_check
python -m unittest evaluate
```

You should see `Ran 13 tests` and `OK`. A test that fails shows one sentence or more that say what to change. To go back to the root of the repository: `cd ../..`.

The tests of the repository check something else: that our solution passes, and that the unsolved file fails. So `python -m pytest tests/exercises -q` fails after you have solved the exercise in this folder. That is no fault of your answer.

## What the tests of the repository prove

`tests/exercises/test_ce08.py` runs the evaluation file against the solution, which must pass. It runs it against the file of the student, which must fail, and against twelve wrong solutions, which must fail too. Among them are a check that refuses every `None`, one that allows every `None`, a missing field that counts as `None`, "other" without its detail, and a check without the sum: each one gets the message that explains its fault. Two other right ways to write the function pass.

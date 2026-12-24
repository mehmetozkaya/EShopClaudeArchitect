# CE09: The validation and retry loop

A coding exercise of the course, for the Udemy coding exercise tool. It follows the lecture "In Practice: The Validation and Retry Loop with Pydantic". Language: Python 3.10. Standard library only. No model is called, and no API key is needed.

| File | What it is in Udemy |
| --- | --- |
| `exercise.py` | The file that the student gets |
| `solution.py` | The solution file. In Udemy it has the name `exercise.py` too |
| `evaluate.py` | The evaluation file: nine unit tests, each with a message for the student |

## The texts for Udemy

**Title:** The validation and retry loop

**Learning objective:** Decide which errors of an extraction go back to the model, what the next request needs, and when a person takes over.

**Instructions:**

A model reads the invoices that the suppliers of the EShopClaude shop send, and gives us one record for each invoice. The schema of the record is always right, but some values are not. Accounting pays from these records, so a wrong one must never pass.

Complete the function `read_invoice(ask_model, document)`.

- `ask_model(message)` sends one message to the model and returns a new record. The model remembers nothing from the message before.
- `first_message(document)` is given. The first request is written already.
- `find_errors(record)` is given. It returns a list with every error, each one with its `"field"` and its `"message"`. The list is empty for a right record.
- `MAX_RETRIES` is given too: after the first reading, the model gets at most this many more tries.

`find_errors` knows three errors:

- `total`: the amounts do not add up to the total of the record.
- `due_date`: the day of the payment is before the date of the invoice.
- `supplier_number`: the value is `None`. This is the number that our shop gave the supplier. Some suppliers do not print it on their invoices, and then the model writes `None`.

Return two values: `"accepted"` or `"person"`, and the last record.

This text does not tell you what to do with each error: decide it yourself. Before you write code, answer two questions. Which of the three errors can the model correct, when it reads the same document again? And what does a model without a memory need to know, so that its second try is better than its first one?

How this exercise differs from the code of the lecture: there, a value that is missing is no error of the validation, and the loop looks at it afterwards. Here, `find_errors` names it together with the other errors, and you tell them apart.

**Hints:**

1. `record[error["field"]]` is the value of the field that has an error.
2. A record is a dict. `json.dumps(record)` turns it into text for the message.
3. `for _ in range(1 + MAX_RETRIES):` runs one time for the first reading and one time for each retry.
4. The three parts of a good retry are the document, the record that failed, and the exact errors.

**Solution explanation:**

The loop asks the model, and looks for errors after every answer. Without an error, the record is accepted. When a field with an error is `None`, the document does not hold the value. Then the loop ends at once, because another try can only invent it: this number stands in the supplier list of the shop, and a person looks it up.

Every other error comes from the reading. The document holds the right value, so the model can find it on its next try. For this the solution writes a new message with three parts: the document, the record that failed, and the message of each error. After two retries a person takes over, because a loop needs an end, and a record with an error must never be accepted.

A record can have both kinds of errors. The solution sends it to a person at once. You can also let the model correct the other errors first: in the end a person needs to look at it in both cases.

## Check your own answer here

Write your answer into `exercise.py` in this folder. Then run the evaluation file:

```text
cd exercises/ce09_the_validation_and_retry_loop
python -m unittest evaluate
```

You should see `Ran 9 tests` and `OK`. A test that fails shows one sentence or more that say what to change. To go back to the root of the repository: `cd ../..`.

The tests of the repository check something else: that our solution passes, and that the unsolved file fails. So `python -m pytest tests/exercises -q` fails after you have solved the exercise in this folder. That is no fault of your answer.

## What the tests of the repository prove

`tests/exercises/test_ce09.py` runs the evaluation file against the solution, which must pass. It runs it against the file of the student, which must fail, and against eleven wrong solutions, which must fail too. Among them are a retry for the missing number, a retry without the document, without the failed record or without the errors, a loop without an end, and a record with an error that is accepted in the end: each one gets the message that explains its fault. Five other right ways to write the function pass. Two of them write the errors in another form: they are appended to the last message, or the whole message is JSON.

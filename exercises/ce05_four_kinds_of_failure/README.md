# CE05: Four kinds of failure

A coding exercise of the course, for the Udemy coding exercise tool. It follows the lecture "In Practice: Structured Error Results for the Ordering Tools". Language: Python 3.10. Standard library only. No model is called, and no API key is needed.

| File | What it is in Udemy |
| --- | --- |
| `exercise.py` | The file that the student gets |
| `solution.py` | The solution file. In Udemy it has the name `exercise.py` too |
| `evaluate.py` | The evaluation file: ten unit tests, each with a message for the student |

## The texts for Udemy

**Title:** Four kinds of failure

**Learning objective:** Return a structured error for each kind of tool failure, so that an agent can choose the right recovery, and keep a valid empty result apart from a failure.

**Instructions:**

A tool of the support agent asks a service of the shop for data, for example for the order numbers of one customer. Four things can go wrong, and each one needs another reaction of the agent:

| The failure | The category | Can the same call work later? | What the agent does |
| --- | --- | --- | --- |
| The service does not answer in time | `transient` | Yes | It calls the tool again |
| The input is not valid | `validation` | No | It corrects the input |
| A rule of the shop says no | `business` | No | It explains the rule to the customer |
| The account may not do it | `permission` | No | It does not try again |

If every failure says only "Operation failed", the agent cannot choose. It tries again what can never work, or it gives up on what a second try would solve.

One more case is not a failure at all: the service answers, and the customer has no orders. The answer is an empty list. "We could not ask" and "we asked, and there is nothing" are two different answers.

Complete the function `tool_result(work)`.

- `work` is a function without arguments. It returns data, or it raises one of the four exceptions of the file: `ServiceTimeout`, `InvalidInput`, `PolicyViolation` or `PermissionMissing`.
- The functions `ok_result(data)` and `error_result(category, retryable, message)` are given.

When the work returns data, return `ok_result(data)`. For each of the four exceptions, return `error_result`: the table gives you its category and its retry flag, and the message is the text of the exception, `str(error)`.

Before you write code, decide three things:

- What does the agent need to read when the list is empty?
- Who decides about a second try after a failure, this function or the agent?
- What should happen with an exception that is none of the four?

How this exercise differs from the code of the lecture: in the lecture the tools of the agent compose their messages themselves, a business error also carries a text for the customer, and a second timeout in a row is no longer retryable. Here the message is the text of the exception, and a timeout is always retryable, so that the exercise stays short.

**Hints:**

1. Use `try` with one `except` block for each of the four exceptions.
2. `except ServiceTimeout as error:` gives you the exception, and `str(error)` is its text.
3. Do not test the data with `if not data`. An empty list is a valid answer.
4. Only `"transient"` gets `True` as its second argument.
5. Do not call `work()` a second time when it fails. The agent decides about a retry.
6. Do not use `except Exception`. An error that you do not know has none of the four kinds.

**Solution explanation:**

The solution is one `try` block. It calls `work()` once and returns `ok_result(data)`, whatever the data is. Then it has four `except` blocks, one for each kind of failure. Each returns `error_result` with its category, its retry flag and the text of the exception.

The retry flag answers one question: can the same call work later? Only a timeout can. A bad input fails again until the agent corrects it. A rule of the shop and a missing permission do not change when the agent tries again.

The empty list is returned as data. If the function reported it as an error, the agent would tell the customer that something went wrong, although the service answered. And if the function turned a timeout into an empty list, the agent would tell the customer that they have no orders, although nobody could ask.

The exam guide names these fields `errorCategory` and `isRetryable`, and it names the flag of a failed tool call `isError`. A Python tool of the Claude Agent SDK writes this flag as `is_error`.

## Check your own answer here

Write your answer into `exercise.py` in this folder. Then run the evaluation file:

```text
cd exercises/ce05_four_kinds_of_failure
python -m unittest evaluate
```

You should see `Ran 10 tests` and `OK`. A test that fails shows one sentence that says what to change. To go back to the root of the repository: `cd ../..`.

The tests of the repository check something else: that our solution passes, and that the unsolved file fails. So `python -m pytest tests/exercises -q` fails after you have solved the exercise in this folder. That is no fault of your answer.

## What the tests of the repository prove

`tests/exercises/test_ce05.py` runs the evaluation file against the solution, which must pass. It runs it against the file of the student, which must fail, and against eight wrong solutions, which must fail too: an empty list reported as an error, one category for every failure, every error retryable, a timeout reported as an empty list, one text for every failure, every exception caught, the work tried twice, and a policy rule reported as a validation error.

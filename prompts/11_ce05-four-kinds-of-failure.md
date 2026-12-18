# Prompt 11: the coding exercise CE05, Four kinds of failure

This prompt adds the coding exercise CE05 of the course. It follows the lecture on structured error results, and it starts from the tag `s06-tool-errors`. It has the form of the exercises CE01, CE02 and CE03: one file for the student, the solution, an evaluation file with `unittest`, a README with the texts for Udemy, and one test of the repository.

In the exercise the student completes one function: it runs the work of a tool call, returns the data when there is data (an empty list too), and returns a structured error for each of four exceptions.

## Rules

1. Work only in this folder, the root of the repository. Change no file in `prompts/`, but the one row of step 4. Change no file of an earlier checkpoint, except the files that this prompt names.
2. Create exactly the files of this prompt. **Copy every block "exact content" as it is.** These files were tested before this prompt was written, on Python 3.10.
3. The three files of the exercise use the standard library only: Udemy runs them on Python 3.10, with no package.
4. The Python command is `python`. When a command fails, stop and tell me the error.
5. Do not push, and set no tag: an exercise has no checkpoint.

## Step 1: check the starting point

Run `git status`, `git tag` (the last tag is `s06-tool-errors`) and `python -m pytest -q` (`211 passed`). The only changes that `git status` shows are in `prompts/`: the two prompt files `11_ce05-four-kinds-of-failure.md` and `12_lab1-support-agent.md`. They are mine.

## Step 2: the exercise

Create the folder `exercises/ce05_four_kinds_of_failure/` with these four files.

### `exercises/ce05_four_kinds_of_failure/exercise.py` (exact content)

```python
"""Coding exercise: four kinds of failure.

Complete the function tool_result at the end of this file. It is the
last step of a tool of the support agent: it runs the work of the
tool, and it turns what happens into the result that the agent reads.
A failure gets a structured error, so that the agent can choose the
right recovery. No model is called: the tests call your function.
"""

import json


class ServiceTimeout(Exception):
    """A service did not answer in time. The same call can work later."""


class InvalidInput(Exception):
    """The input of the tool call is not valid."""


class PolicyViolation(Exception):
    """A rule of the shop says no."""


class PermissionMissing(Exception):
    """The account of the agent may not do this."""


def ok_result(data):
    """A result that is not an error: the data as one text block."""
    return {"content": [{"type": "text", "text": json.dumps(data)}]}


def error_result(category, retryable, message):
    """A failed tool call, with the three fields that the agent reads."""
    error = {
        "errorCategory": category,
        "isRetryable": retryable,
        "message": message,
    }
    return {
        "content": [{"type": "text", "text": json.dumps(error)}],
        "is_error": True,
    }


def tool_result(work):
    """Run the work of one tool call, and return the result for the agent.

    work is a function without arguments. It asks a service of the
    shop for data. It returns the data, for example a list of order
    numbers, and this list can be empty. Or it raises one of the four
    exceptions of this file.

    Return ok_result(data) when the work returns data. Return
    error_result(category, retryable, message) for each of the four
    exceptions, with the text of the exception as the message.
    """
    # TODO 1: call work() one time. When it returns data, return
    #         ok_result(data). An empty list is data too.
    # TODO 2: ServiceTimeout is the category "transient". It is the
    #         only kind that is retryable.
    # TODO 3: InvalidInput is the category "validation".
    # TODO 4: PolicyViolation is the category "business".
    # TODO 5: PermissionMissing is the category "permission".
    # TODO 6: catch no other exception: it has none of these kinds.
    return ok_result(work())
```

### `exercises/ce05_four_kinds_of_failure/solution.py` (exact content)

```python
"""Coding exercise: four kinds of failure.

Complete the function tool_result at the end of this file. It is the
last step of a tool of the support agent: it runs the work of the
tool, and it turns what happens into the result that the agent reads.
A failure gets a structured error, so that the agent can choose the
right recovery. No model is called: the tests call your function.
"""

import json


class ServiceTimeout(Exception):
    """A service did not answer in time. The same call can work later."""


class InvalidInput(Exception):
    """The input of the tool call is not valid."""


class PolicyViolation(Exception):
    """A rule of the shop says no."""


class PermissionMissing(Exception):
    """The account of the agent may not do this."""


def ok_result(data):
    """A result that is not an error: the data as one text block."""
    return {"content": [{"type": "text", "text": json.dumps(data)}]}


def error_result(category, retryable, message):
    """A failed tool call, with the three fields that the agent reads."""
    error = {
        "errorCategory": category,
        "isRetryable": retryable,
        "message": message,
    }
    return {
        "content": [{"type": "text", "text": json.dumps(error)}],
        "is_error": True,
    }


def tool_result(work):
    """Run the work of one tool call, and return the result for the agent.

    work is a function without arguments. It asks a service of the
    shop for data. It returns the data, for example a list of order
    numbers, and this list can be empty. Or it raises one of the four
    exceptions of this file.

    Return ok_result(data) when the work returns data. Return
    error_result(category, retryable, message) for each of the four
    exceptions, with the text of the exception as the message.
    """
    try:
        return ok_result(work())
    except ServiceTimeout as error:
        return error_result("transient", True, str(error))
    except InvalidInput as error:
        return error_result("validation", False, str(error))
    except PolicyViolation as error:
        return error_result("business", False, str(error))
    except PermissionMissing as error:
        return error_result("permission", False, str(error))
```

### `exercises/ce05_four_kinds_of_failure/evaluate.py` (exact content)

```python
import json
from unittest import TestCase

from exercise import (
    InvalidInput,
    PermissionMissing,
    PolicyViolation,
    ServiceTimeout,
    error_result,
    ok_result,
    tool_result,
)

TIMEOUT = "The order service did not answer in time."
BAD_INPUT = "order_id must be a whole number, for example 5004."
POLICY = "Order 5008 is not delivered yet. No refund before delivery."
NO_PERMISSION = "This account has no permission refunds:write."
FOUR_KINDS = [
    (ServiceTimeout, TIMEOUT, "transient", True),
    (InvalidInput, BAD_INPUT, "validation", False),
    (PolicyViolation, POLICY, "business", False),
    (PermissionMissing, NO_PERMISSION, "permission", False),
]


class Work:
    """The work of one tool call: it returns data, or it raises."""

    def __init__(self, data=None, error=None):
        self.data = data
        self.error = error
        self.calls = 0

    def __call__(self):
        self.calls += 1
        if self.error is not None:
            raise self.error
        return self.data


def fields(result):
    """The JSON of the text block of a result."""
    return json.loads(result["content"][0]["text"])


class Evaluate(TestCase):
    def run_tool(self, work):
        try:
            result = tool_result(work)
        except Exception as error:
            self.fail(
                "Your function raised " + type(error).__name__ + ": "
                + str(error) + ". A tool that fails still answers: "
                "catch each of the four exceptions of this file, and "
                "return error_result(category, retryable, message)."
            )
        self.assertIsInstance(
            result,
            dict,
            "Every path returns a result: ok_result(data), or "
            "error_result(category, retryable, message).",
        )
        return result

    def check_kind(self, kind, text, category, retryable):
        result = self.run_tool(Work(error=kind(text)))
        self.assertIs(
            result.get("is_error"),
            True,
            kind.__name__ + " is a failure: return error_result(...), "
            "so that the result carries the error flag. A failure "
            "that looks like a normal result hides the problem.",
        )
        self.assertEqual(
            (fields(result)["errorCategory"], fields(result)["isRetryable"]),
            (category, retryable),
            kind.__name__ + ' is the category "' + category + '", and '
            "isRetryable is " + str(retryable) + " for it. Only a "
            "transient error is retryable: the same call can work "
            "later. For the other three kinds the same call fails "
            "again.",
        )

    def test_data_comes_back_without_the_error_flag(self):
        self.assertEqual(
            self.run_tool(Work(data=[5003, 5004])),
            ok_result([5003, 5004]),
            "The work returned two order numbers: return "
            "ok_result(data).",
        )

    def test_an_empty_list_is_an_answer_and_not_an_error(self):
        self.assertEqual(
            self.run_tool(Work(data=[])),
            ok_result([]),
            "The service answered: this customer has no orders. That "
            "is a valid result, not a failure: return ok_result([]). "
            "Do not test the data with 'if not data'.",
        )

    def test_a_timeout_is_transient_and_retryable(self):
        self.check_kind(*FOUR_KINDS[0])

    def test_a_bad_input_is_a_validation_error(self):
        self.check_kind(*FOUR_KINDS[1])

    def test_a_policy_rule_is_a_business_error(self):
        self.check_kind(*FOUR_KINDS[2])

    def test_a_missing_permission_is_a_permission_error(self):
        self.check_kind(*FOUR_KINDS[3])

    def test_a_timeout_is_never_reported_as_an_empty_result(self):
        result = self.run_tool(Work(error=ServiceTimeout(TIMEOUT)))
        self.assertNotEqual(
            result,
            ok_result([]),
            "The service did not answer, so we do not know the orders "
            "of this customer. An empty list would tell the agent "
            "that there are none. Return the transient error.",
        )

    def test_each_error_keeps_its_own_message(self):
        for kind, text, category, retryable in FOUR_KINDS:
            result = self.run_tool(Work(error=kind(text)))
            self.assertEqual(
                result,
                error_result(category, retryable, text),
                "Use the text of the exception as the message: "
                "str(error). One text for every failure, such as "
                '"Operation failed", gives the agent nothing to '
                "choose a recovery from.",
            )

    def test_the_work_runs_exactly_once(self):
        for kind, text, _, _ in FOUR_KINDS:
            work = Work(error=kind(text))
            self.run_tool(work)
            self.assertEqual(
                work.calls,
                1,
                "Call work() one time, also when it fails. This "
                "function reports the failure, and the agent decides "
                "about a retry. A hidden second call could refund an "
                "order twice.",
            )

    def test_an_unknown_error_gets_no_category(self):
        work = Work(error=KeyError("customer"))
        try:
            result = tool_result(work)
        except KeyError:
            return
        except Exception as error:
            self.fail(
                "Your function turned a KeyError into "
                + type(error).__name__ + ". Catch only the four "
                "exceptions of this file."
            )
        self.fail(
            "A KeyError is a bug in the tool, and it has none of the "
            "four kinds. Your function returned " + str(result) + ". "
            "Catch only the four exceptions of this file, and no "
            "other: a bug that is reported as a transient error is "
            "tried again and again."
        )
```

### `exercises/ce05_four_kinds_of_failure/README.md` (exact content)

````markdown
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

The rules of the function:

1. Call `work()` one time. When it returns data, return `ok_result(data)`. An empty list is data too.
2. `ServiceTimeout` is the category `"transient"`. It is the only kind that is retryable.
3. `InvalidInput` is the category `"validation"`, `PolicyViolation` is `"business"`, and `PermissionMissing` is `"permission"`. None of them is retryable.
4. The message of an error is the text of its exception: `str(error)`.
5. Catch no other exception.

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

## Check it here

```text
python -m pytest tests/exercises/test_ce05.py -q
```

The test runs the evaluation file against the solution, which must pass. It runs it against the file of the student, which must fail, and against eight wrong solutions, which must fail too: an empty list reported as an error, one category for every failure, every error retryable, a timeout reported as an empty list, one text for every failure, every exception caught, the work tried twice, and a policy rule reported as a validation error.
````

## Step 3: the test of the repository

### `tests/exercises/test_ce05.py` (exact content)

```python
"""Prove the coding exercise CE05 with the test command of the repository.

The evaluation file runs against the solution, which must pass. It
runs against the file of the student and against eight wrong
solutions, which must fail.
"""

import importlib.util
import sys
import unittest
from pathlib import Path

FOLDER = (
    Path(__file__).resolve().parents[2]
    / "exercises"
    / "ce05_four_kinds_of_failure"
)
EVALUATE_MODULE = "ce05_evaluate"
TODO = "    # TODO 1:"
TRY = "    try:\n        return ok_result(work())\n"


def caught(kind, category, retryable, message="str(error)"):
    """One except block of a solution."""
    return (
        f"    except {kind} as error:\n"
        f'        return error_result("{category}", {retryable}, {message})\n'
    )


TIMEOUT = caught("ServiceTimeout", "transient", True)
INPUT = caught("InvalidInput", "validation", False)
POLICY = caught("PolicyViolation", "business", False)
PERMISSION = caught("PermissionMissing", "permission", False)
ALL_FOUR = TIMEOUT + INPUT + POLICY + PERMISSION
WRONG_SOLUTIONS = {
    "an_empty_list_is_an_error": (
        "    try:\n"
        "        data = work()\n"
        "        if not data:\n"
        '            return error_result("business", False, "Nothing.")\n'
        "        return ok_result(data)\n" + ALL_FOUR
    ),
    "one_category_for_every_failure": (
        TRY
        + "    except (ServiceTimeout, InvalidInput, PolicyViolation,\n"
        + "            PermissionMissing) as error:\n"
        + '        return error_result("transient", True, str(error))\n'
    ),
    "every_error_is_retryable": (
        TRY
        + TIMEOUT
        + caught("InvalidInput", "validation", True)
        + caught("PolicyViolation", "business", True)
        + caught("PermissionMissing", "permission", True)
    ),
    "a_timeout_becomes_an_empty_list": (
        TRY
        + "    except ServiceTimeout:\n"
        + "        return ok_result([])\n"
        + INPUT
        + POLICY
        + PERMISSION
    ),
    "one_text_for_every_failure": (
        TRY
        + caught("ServiceTimeout", "transient", True, '"Operation failed"')
        + caught("InvalidInput", "validation", False, '"Operation failed"')
        + caught("PolicyViolation", "business", False, '"Operation failed"')
        + caught(
            "PermissionMissing", "permission", False, '"Operation failed"'
        )
    ),
    "every_exception_is_caught": (
        TRY + ALL_FOUR + caught("Exception", "transient", True)
    ),
    "the_work_is_tried_twice": (
        "    try:\n"
        "        return ok_result(work())\n"
        "    except ServiceTimeout:\n"
        "        try:\n"
        "            return ok_result(work())\n"
        "        except ServiceTimeout as error:\n"
        '            return error_result("transient", True, str(error))\n'
        + INPUT
        + POLICY
        + PERMISSION
    ),
    "a_policy_rule_is_a_validation_error": (
        TRY
        + TIMEOUT
        + INPUT
        + caught("PolicyViolation", "validation", False)
        + PERMISSION
    ),
}


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def run_evaluation(path):
    """Run evaluate.py with the file at path loaded as exercise."""
    try:
        _load("exercise", path)
        evaluate = _load(EVALUATE_MODULE, FOLDER / "evaluate.py")
        suite = unittest.defaultTestLoader.loadTestsFromTestCase(
            evaluate.Evaluate
        )
        result = unittest.TestResult()
        suite.run(result)
        return result
    finally:
        sys.modules.pop("exercise", None)
        sys.modules.pop(EVALUATE_MODULE, None)


def test_ce05_evaluation_passes_on_the_solution():
    result = run_evaluation(FOLDER / "solution.py")
    assert result.wasSuccessful(), result.failures + result.errors
    assert result.testsRun == 10


def test_ce05_evaluation_fails_on_the_exercise_file():
    result = run_evaluation(FOLDER / "exercise.py")
    assert not result.wasSuccessful()
    assert len(result.failures) == 7
    assert not result.errors, "Every failure must carry its message."


def test_ce05_evaluation_fails_on_eight_wrong_solutions(tmp_path):
    given = (FOLDER / "exercise.py").read_text(encoding="utf-8")
    start = given.split(TODO)[0]
    assert len(WRONG_SOLUTIONS) == 8
    for name, body in WRONG_SOLUTIONS.items():
        path = tmp_path / f"{name}.py"
        path.write_text(start + body, encoding="utf-8")
        result = run_evaluation(path)
        assert not result.wasSuccessful(), name
        assert not result.errors, name
```

```text
python -m compileall -q src
python -m pytest -q
```

The second command must end with `214 passed`. **If a test fails, do not weaken it and do not change a block "exact content".** Stop, and tell me the name of the test and its error.

## Step 4: the README files

1. In `prompts/README.md`, add one row at the end of the table: the file `11_ce05-four-kinds-of-failure.md`, the checkpoint `none`, and the text `The coding exercise CE05, Four kinds of failure: the file of the student, the solution and the evaluation file`.

## Step 5: keep the output and commit

Create `test-runs/ce05.txt` with: the date and time, the output of `python --version`, and the command `python -m pytest tests/exercises/test_ce05.py -q` with its exit code and its full output.

The prompt file 12 belongs to the next commit:

```text
git add -A
git reset -q -- prompts/12_lab1-support-agent.md
git commit -m "CE05: the coding exercise Four kinds of failure, with its solution and its evaluation file"
```

Set no tag. Do not push.

## Step 6: report

Tell me, in a few lines: the last line of the test run, the output of `git log --oneline -2`, and anything that did not go as this prompt says.

# Prompt 09: the coding exercise CE03, "The refund gate"

This prompt builds the third coding exercise of the course. A student solves it in the browser, in a Udemy coding exercise, after the lecture on the refund gate and the hooks. It starts from the tag `s05-hooks`. It sets no tag.

A Udemy coding exercise for Python has three files: the file that the student gets (`exercise.py`), the solution, and an evaluation file with unit tests of the `unittest` framework. The evaluation file imports from `exercise`. Only the standard library is used, and nothing is read from a file or from the network.

## Rules

1. Work only in this folder, the root of the repository. Create exactly the files of this prompt. Change no other file, except the README row of step 4.
2. Copy the blocks "exact content" as they are. These files were tested before this prompt was written, on Python 3.10.
3. Standard library only. The three Python files of the exercise must run on Python 3.10.
4. Keep every line of Python at 79 characters or less.
5. The Python command is `python`. When a command fails, stop and tell me the error.
6. Do not push.

## Step 1: check the starting point

Run `git status`, `git tag` (it lists `s00-start`, `s03-loop`, `s03-sdk-agent`, `s04-coordinator`, `s04-context-passing` and `s05-hooks`) and `python -m pytest -q` (`134 passed`). The only change that `git status` shows is the prompt file `prompts/09_ce03-refund-gate.md`. It is mine: leave it as it is, and commit it with your work.

## Step 2: the files of the exercise

Create the folder `exercises/ce03_the_refund_gate/` with four files.

### `exercises/ce03_the_refund_gate/exercise.py` (exact content)

```python
"""Coding exercise: the refund gate.

Complete the function refund_gate at the end of this file. It holds
the logic of a hook: code that runs before a tool call of the
support agent. In the lecture a hook is an async function of the
SDK. Here it is a plain function, so that it needs only the
standard library. No model is called: the tests call your function.
"""

REFUND_TOOL = "mcp__ordering__process_refund"
REFUND_LIMIT_USD = 500.00
NOT_VERIFIED = (
    "No customer is verified in this session. Call get_customer "
    "first. Then try the refund again."
)
ABOVE_LIMIT = (
    "A refund above 500.00 USD is decided by a person. Do not try "
    "it again. Call escalate_to_human with a handoff summary."
)


def deny(reason):
    """The hook output that blocks a tool call. Claude reads the reason."""
    return {
        "hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": "deny",
            "permissionDecisionReason": reason,
        }
    }


def refund_gate(hook_input, verified_customers):
    """Decide one tool call of the support agent, before it runs.

    hook_input is a dictionary with the keys "session_id",
    "tool_name" and "tool_input". For the tool process_refund,
    tool_input has the keys "order_id", "amount" and "reason".

    verified_customers is a dictionary. Its keys are session ids.
    The value is the customer ID that get_customer returned in that
    session.

    Return deny(reason) to block the call. Return {} to make no
    decision: then the call goes on.
    """
    # TODO 1: this hook decides only calls of the tool REFUND_TOOL.
    #         For every other tool, return {}.
    # TODO 2: when the session of this call has no verified
    #         customer, block the call with the reason NOT_VERIFIED.
    # TODO 3: when the amount is above REFUND_LIMIT_USD, block the
    #         call with the reason ABOVE_LIMIT.
    # TODO 4: in every other case, return {}.
    return {}
```

### `exercises/ce03_the_refund_gate/solution.py` (exact content)

```python
"""Coding exercise: the refund gate.

Complete the function refund_gate at the end of this file. It holds
the logic of a hook: code that runs before a tool call of the
support agent. In the lecture a hook is an async function of the
SDK. Here it is a plain function, so that it needs only the
standard library. No model is called: the tests call your function.
"""

REFUND_TOOL = "mcp__ordering__process_refund"
REFUND_LIMIT_USD = 500.00
NOT_VERIFIED = (
    "No customer is verified in this session. Call get_customer "
    "first. Then try the refund again."
)
ABOVE_LIMIT = (
    "A refund above 500.00 USD is decided by a person. Do not try "
    "it again. Call escalate_to_human with a handoff summary."
)


def deny(reason):
    """The hook output that blocks a tool call. Claude reads the reason."""
    return {
        "hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": "deny",
            "permissionDecisionReason": reason,
        }
    }


def refund_gate(hook_input, verified_customers):
    """Decide one tool call of the support agent, before it runs.

    hook_input is a dictionary with the keys "session_id",
    "tool_name" and "tool_input". For the tool process_refund,
    tool_input has the keys "order_id", "amount" and "reason".

    verified_customers is a dictionary. Its keys are session ids.
    The value is the customer ID that get_customer returned in that
    session.

    Return deny(reason) to block the call. Return {} to make no
    decision: then the call goes on.
    """
    if hook_input["tool_name"] != REFUND_TOOL:
        return {}
    if hook_input["session_id"] not in verified_customers:
        return deny(NOT_VERIFIED)
    if hook_input["tool_input"]["amount"] > REFUND_LIMIT_USD:
        return deny(ABOVE_LIMIT)
    return {}
```

### `exercises/ce03_the_refund_gate/evaluate.py` (exact content)

```python
import copy
from unittest import TestCase

from exercise import ABOVE_LIMIT, NOT_VERIFIED, REFUND_TOOL, deny, refund_gate

VERIFIED = {"session-1": "buyer-1002"}
OTHER_TOOLS = [
    "mcp__ordering__get_customer",
    "mcp__ordering__lookup_order",
    "mcp__ordering__escalate_to_human",
]


def refund_call(amount, session_id="session-1"):
    """The input of the hook before one call of process_refund."""
    return {
        "session_id": session_id,
        "tool_name": REFUND_TOOL,
        "tool_input": {
            "order_id": 5004,
            "amount": amount,
            "reason": "Arrived damaged.",
        },
    }


class Evaluate(TestCase):
    def decide(self, hook_input, verified):
        try:
            output = refund_gate(
                copy.deepcopy(hook_input), copy.deepcopy(verified)
            )
        except Exception as error:
            self.fail(
                "Your function raised " + type(error).__name__ + ": "
                + str(error) + ". It must return a dictionary for "
                "every call. Only a call of process_refund has an "
                "amount: check the tool name first, and read the "
                "amount after that check."
            )
        self.assertIsInstance(
            output,
            dict,
            "Every path of the hook returns a dictionary: deny(reason) "
            "to block the call, or {} to make no decision. A hook that "
            "returns nothing counts as a hook that failed.",
        )
        return output

    def test_a_refund_without_a_verified_customer_is_blocked(self):
        self.assertEqual(
            self.decide(refund_call(78.90), {}),
            deny(NOT_VERIFIED),
            "No customer is verified in this session, so the refund "
            "must be blocked: return deny(NOT_VERIFIED). A rule in the "
            "prompt is not enough here: this code is the gate.",
        )

    def test_the_customer_of_another_session_does_not_count(self):
        verified = {"session-2": "buyer-1003"}
        self.assertEqual(
            self.decide(refund_call(78.90), verified),
            deny(NOT_VERIFIED),
            "Look for the session of this call: "
            'hook_input["session_id"]. A customer who was verified in '
            "another session does not open the gate for this one.",
        )

    def test_a_small_refund_passes_for_a_verified_customer(self):
        self.assertEqual(
            self.decide(refund_call(78.90), VERIFIED),
            {},
            "The customer is verified and 78.90 USD is under the "
            "limit: return {}. The hook only blocks. It does not "
            'approve a call, so do not return the decision "allow".',
        )

    def test_a_refund_above_the_limit_is_blocked(self):
        self.assertEqual(
            self.decide(refund_call(677.99), VERIFIED),
            deny(ABOVE_LIMIT),
            "677.99 USD is above the limit: return deny(ABOVE_LIMIT). "
            "The reason sends the agent to escalate_to_human, so a "
            "person decides.",
        )

    def test_exactly_500_dollars_still_pass(self):
        self.assertEqual(
            self.decide(refund_call(500.00), VERIFIED),
            {},
            "The agent can refund up to 500.00 USD. Block only an "
            "amount that is above the limit: use >, not >=.",
        )

    def test_one_cent_above_the_limit_is_blocked(self):
        self.assertEqual(
            self.decide(refund_call(500.01), VERIFIED),
            deny(ABOVE_LIMIT),
            "500.01 USD is above the limit. Compare the amount with "
            "REFUND_LIMIT_USD.",
        )

    def test_the_customer_is_checked_before_the_amount(self):
        self.assertEqual(
            self.decide(refund_call(677.99), {}),
            deny(NOT_VERIFIED),
            "Check the customer first. While nobody is verified, the "
            "reason is NOT_VERIFIED, whatever the amount is.",
        )

    def test_other_tools_are_never_blocked(self):
        for tool_name in OTHER_TOOLS:
            hook_input = {
                "session_id": "session-1",
                "tool_name": tool_name,
                "tool_input": {"email": "anna.keller@example.com"},
            }
            self.assertEqual(
                self.decide(hook_input, {}),
                {},
                "This hook decides only calls of process_refund. For "
                "every other tool it returns {}. A gate that blocks "
                "get_customer can never open: no customer could be "
                "verified.",
            )

    def test_the_input_of_the_hook_is_not_changed(self):
        hook_input = refund_call(78.90)
        verified = dict(VERIFIED)
        refund_gate(hook_input, verified)
        self.assertEqual(
            (hook_input, verified),
            (refund_call(78.90), VERIFIED),
            "Only read hook_input and verified_customers. Do not "
            "change them.",
        )
```

### `exercises/ce03_the_refund_gate/README.md` (exact content)

````markdown
# CE03: The refund gate

A coding exercise of the course, for the Udemy coding exercise tool. It follows the lecture "In Practice: The Refund Gate and the 500-Dollar Hook". Language: Python 3.10. Standard library only. No model is called, and no API key is needed.

| File | What it is in Udemy |
| --- | --- |
| `exercise.py` | The file that the student gets |
| `solution.py` | The solution file. In Udemy it has the name `exercise.py` too |
| `evaluate.py` | The evaluation file: nine unit tests, each with a message for the student |

## The texts for Udemy

**Title:** The refund gate

**Learning objective:** Enforce two business rules in code, with a hook that runs before a tool call: a prerequisite, and a limit that hands the case over to a person.

**Instructions:**

The support agent of the EShopClaude shop can refund money with the tool `process_refund`. Two rules must always hold:

1. No refund before the customer is verified. The tool `get_customer` verifies a customer.
2. The agent refunds up to 500.00 USD. A person of the support team decides a refund above that.

A rule in the system prompt is a request: the model follows it most of the time. Here "most of the time" is not enough, so the rules go into a hook. A hook is code that runs before a tool call, and the model cannot skip it.

Complete the function `refund_gate(hook_input, verified_customers)`.

- `hook_input` is a dictionary with the keys `session_id`, `tool_name` and `tool_input`. For the tool `process_refund`, `tool_input` has the keys `order_id`, `amount` and `reason`.
- `verified_customers` is a dictionary. Its keys are session ids. The value is the customer ID that `get_customer` returned in that session.

The function returns the answer of the hook:

- `deny(reason)` blocks the call. The function `deny` is given. The model reads the reason, so the reason says what to do next.
- `{}` makes no decision: the call goes on.

The rules of the function, in this order:

1. The hook decides only calls of the tool in `REFUND_TOOL`. For every other tool, return `{}`.
2. When the session of this call has no verified customer, block the call with the reason `NOT_VERIFIED`.
3. When the amount is above `REFUND_LIMIT_USD`, block the call with the reason `ABOVE_LIMIT`.
4. In every other case, return `{}`.

How this exercise differs from the code of the lecture: in the lecture a hook is an async function with three arguments, and a matcher chooses the tool for it. Here the hook is a plain function with two arguments, and the function itself tests the tool name, so that the exercise needs only the standard library. In the lecture the gate and the limit are two hooks. Here they are one function with a fixed order: the customer first, then the amount. And this function does not check whose order it is.

**Hints:**

1. `hook_input["session_id"] in verified_customers` is true when a customer was verified in the session of this call.
2. The amount is in `hook_input["tool_input"]["amount"]`.
3. The agent may refund exactly 500.00 USD. Block only an amount that is above the limit.
4. Do not block `get_customer`. If the gate blocks the tool that verifies a customer, the gate can never open.
5. Every path returns a dictionary. For a call that is fine, return `{}`: the hook blocks, and it does not approve.
6. Check the tool name first. Only a call of `process_refund` has an amount, so read the amount after that check.

**Solution explanation:**

The solution has four short steps. It lets every tool but `process_refund` pass. It blocks a refund while the session has no verified customer: this is a prerequisite gate. It blocks a refund above the limit, and its reason sends the agent to `escalate_to_human`: the hook stops the call and shows the other way. In every other case it returns an empty dictionary.

A prompt can state the same two rules. But a prompt gives no guarantee: in a few cases of a hundred the model can still skip a step. The hook runs every time, before the tool, so the rule holds also when the model is wrong.

The hook returns `{}` for a good call, and not the decision "allow". A hook that only blocks leaves every other check in place.

## Check it here

```text
python -m pytest tests/exercises/test_ce03.py -q
```

The test runs the evaluation file against the solution, which must pass. It runs it against the file of the student, which must fail, and against seven wrong solutions, which must fail too: a limit that blocks 500.00 USD, a gate that any session opens, a gate that blocks every tool, the amount checked before the customer, a hook that approves the call, a path that returns nothing, and an amount that is read before the check of the tool name.
````

## Step 3: prove the exercise with the test command

### `tests/exercises/test_ce03.py` (exact content)

```python
"""Prove the coding exercise CE03 with the test command of the repository.

The evaluation file runs against the solution, which must pass. It
runs against the file of the student and against seven wrong
solutions, which must fail.
"""

import importlib.util
import sys
import unittest
from pathlib import Path

FOLDER = (
    Path(__file__).resolve().parents[2] / "exercises" / "ce03_the_refund_gate"
)
EVALUATE_MODULE = "ce03_evaluate"
TODO = "    # TODO 1:"
ONLY_REFUNDS = (
    '    if hook_input["tool_name"] != REFUND_TOOL:\n'
    "        return {}\n"
)
GATE = (
    '    if hook_input["session_id"] not in verified_customers:\n'
    "        return deny(NOT_VERIFIED)\n"
)
LIMIT = (
    '    if hook_input["tool_input"]["amount"] > REFUND_LIMIT_USD:\n'
    "        return deny(ABOVE_LIMIT)\n"
)
WRONG_SOLUTIONS = {
    "the_limit_blocks_500_dollars": (
        ONLY_REFUNDS + GATE + LIMIT.replace(" > ", " >= ") + "    return {}\n"
    ),
    "any_session_opens_the_gate": (
        ONLY_REFUNDS
        + "    if not verified_customers:\n"
        + "        return deny(NOT_VERIFIED)\n"
        + LIMIT
        + "    return {}\n"
    ),
    "the_gate_blocks_every_tool": GATE + LIMIT + "    return {}\n",
    "the_amount_is_checked_first": (
        ONLY_REFUNDS + LIMIT + GATE + "    return {}\n"
    ),
    "the_hook_approves_the_call": (
        ONLY_REFUNDS
        + GATE
        + LIMIT
        + '    return {"hookSpecificOutput": {\n'
        + '        "hookEventName": "PreToolUse",\n'
        + '        "permissionDecision": "allow"}}\n'
    ),
    "a_path_returns_nothing": ONLY_REFUNDS + GATE + LIMIT,
    "the_amount_is_read_too_early": (
        '    amount = hook_input["tool_input"]["amount"]\n'
        + ONLY_REFUNDS
        + GATE
        + "    if amount > REFUND_LIMIT_USD:\n"
        + "        return deny(ABOVE_LIMIT)\n"
        + "    return {}\n"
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


def test_ce03_evaluation_passes_on_the_solution():
    result = run_evaluation(FOLDER / "solution.py")
    assert result.wasSuccessful(), result.failures + result.errors
    assert result.testsRun == 9


def test_ce03_evaluation_fails_on_the_exercise_file():
    result = run_evaluation(FOLDER / "exercise.py")
    assert not result.wasSuccessful()
    assert len(result.failures) == 5
    assert not result.errors, "Every failure must carry its message."


def test_ce03_evaluation_fails_on_seven_wrong_solutions(tmp_path):
    given = (FOLDER / "exercise.py").read_text(encoding="utf-8")
    start = given.split(TODO)[0]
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

It must end with `137 passed`.

## Step 4: the README row

In `prompts/README.md`, add this row at the end of the table:

```text
| `09_ce03-refund-gate.md` | none | The coding exercise CE03, The refund gate: the file of the student, the solution and the evaluation file |
```

## Step 5: keep the output and commit

Create `test-runs/ce03.txt` with: the date and time, the output of `python --version`, and the two commands of step 3 with their exit codes and their full output, as this computer printed it.

```text
git add -A
git commit -m "CE03: the coding exercise The refund gate, with its solution and its evaluation file"
```

Set no tag. Do not push.

## Step 6: report

Tell me, in a few lines: the last line of the test run, the output of `git log --oneline -4` and of `git status --short`, and anything that did not go as this prompt says.

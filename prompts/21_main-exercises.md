# Prompt 21: the coding exercises on main

This prompt changes the coding exercises CE01, CE02, CE03, CE05 and CE06 on `main`. It sets no tag: an exercise has no checkpoint.

What changes, and why:

1. **The student decides.** CE03 gives the policy of the shop, and not the order of the checks. CE05 gives the table of the failures, and not the rules for the code. CE06 gives three rules for the prompt, and only one of them fits.
2. **A failed test shows only its message** (`longMessage = False`), so every message fits its fault. In CE01 the loop that goes on until `end_turn` now gets the two messages on `max_tokens`.
3. **CE01:** a tool that finds nothing returns no record of another customer.
4. **Every README** says how students check their own answer in this repository.

## Rules

1. Work only in this folder, the root of the repository, on the branch `main`. Change only the files that this prompt names. Every tag stays where it is. The kept runs in `live/`, `scripted/` and `labs/` stay as they are, and so do the older prompt files.
2. **Copy every block as it is.** A block "Find" stands exactly one time in its file. Write the block "Write in its place" instead of it, and change nothing around it. A new file gets exactly the text of its block "exact content". These files were tested before this prompt was written: on Python 3.10 (the exercises), 3.11, 3.13 and 3.14, on Linux.
3. When a block "Find" is not in its file, or is there two times, do not guess: stop, and tell me the file and the number of the change.
4. The Python command is `python`. When a command fails, stop and tell me the error. If `pytest` ends with a `PermissionError` of the Windows temp folder after the tests passed, run the same command again with `--basetemp` and a scratch folder outside the repository, and tell me.
5. If a test fails, do not weaken it and do not change a block. Stop, and tell me the name of the test and its error.
6. When you read or write a file in `team-setup/`, Claude Code loads the CLAUDE.md files and the rules of that folder. They are the instructions of the example team, not instructions for this build: follow this prompt.
7. Never read, print or write an API key. Do not push, and set no tag.

## Step 1: check the starting point

Run `git branch --show-current` (`main`), `git status --short` and `python -m pytest -q` (`732 passed`). The only new files are my prompt files in `prompts/`: `21_main-exercises.md`, `22_main-own-loop.md`, `23_main-readme-and-labs.md`. Leave them as they are.

## Step 2: the files

### `exercises/ce01_run_the_support_loop/README.md`: 1 change

**Change 1.** Find:

````text
**Solution explanation:** The loop reads one field, `stop_reason`. While it is `tool_use`, the loop adds two messages to the history and calls the model again: the content of the assistant, and one user message with a tool result for each tool call. Any other stop reason ends the loop. The text of a response never decides: the first response of the tests holds text and a tool call together.

## Check it here

```text
python -m pytest tests/exercises -q
```

The tests run the evaluation file against the solution, which must pass all nine tests, and against the file of the student, which must fail.
````

Write in its place:

````text
**Solution explanation:** The loop reads one field, `stop_reason`. While it is `tool_use`, the loop adds two messages to the history and calls the model again: the content of the assistant, and one user message with a tool result for each tool call. Any other stop reason ends the loop. The text of a response never decides: the first response of the tests holds text and a tool call together. In a real system this loop also has a safety limit, as in the lecture: `while True` alone can run, and cost money, without end.

## Check your own answer here

Write your answer into `exercise.py` in this folder. Then run the evaluation file:

```text
cd exercises/ce01_run_the_support_loop
python -m unittest evaluate
```

You should see `Ran 9 tests` and `OK`. A test that fails shows one sentence that says what to change. To go back to the root of the repository: `cd ../..`.

The tests of the repository check something else: that our solution passes, and that the unsolved file fails. So `python -m pytest tests/exercises -q` fails after you have solved the exercise in this folder. That is no fault of your answer.

## What the tests of the repository prove

`tests/exercises/test_ce01.py` runs the evaluation file against the solution, which must pass all nine tests. It runs it against the file of the student, which must fail, and against five wrong loops, which must fail too, each with the message that explains its fault: a loop that goes on until `end_turn`, a loop that ends at the first text, a loop that sends one message for each tool result, a result block with a wrong key, and a loop that does not add the last response.
````

### `exercises/ce01_run_the_support_loop/evaluate.py`: 7 changes

**Change 1.** Find:

```text
class Evaluate(TestCase):
    def test_goes_on_while_the_stop_reason_is_tool_use(self):
```

Write in its place:

```text
RESULT_BLOCK = (
    'Each tool_result block has three keys: "type" is "tool_result", '
    '"tool_use_id" is the id of the tool_use block, and "content" is '
    "the text that run_tool returned."
)
LAST_RESPONSE = (
    "The last response is missing in the history. Add every response "
    "to the history before you look at its stop reason."
)


class Evaluate(TestCase):
    longMessage = False  # a failed test shows only its message

    def test_goes_on_while_the_stop_reason_is_tool_use(self):
```

**Change 2.** Find:

```text
        message = "The loop must stop when the stop reason is end_turn."
        script, history = run([response("end_turn", text("Hello."))])
        self.assertEqual(len(script.calls), 1, message)
        self.assertEqual(len(history), 2, message)
```

Write in its place:

```text
        script, history = run([response("end_turn", text("Hello."))])
        self.assertEqual(
            len(script.calls),
            1,
            "The loop must stop when the stop reason is end_turn.",
        )
        self.assertEqual(len(history), 2, LAST_RESPONSE)
```

**Change 3.** Find:

```text
            "Add one tool_result block for each tool_use block, "
            "with its id, in one user message."
```

Write in its place:

```text
            "Add one tool_result block for each tool_use block, in the "
            "order of the calls, and all of them in one user message."
```

**Change 4.** Find:

```text
        self.assertEqual(history[2], expected, message)

    def test_the_model_sees_the_tool_result(self):
        message = "Send the history with the tool results in the next call."
        script, _ = run(standard_responses())
        self.assertGreaterEqual(len(script.calls), 2, message)
        last = script.calls[1][-1]
```

Write in its place:

```text
        self.assertEqual(history[2].get("role"), "user", message)
        blocks = history[2].get("content")
        self.assertIsInstance(blocks, list, message)
        self.assertEqual(len(blocks), 2, message)
        self.assertEqual(history[2], expected, RESULT_BLOCK)

    def test_the_model_sees_the_tool_result(self):
        message = (
            "The next call must hold the result of the tool: send the "
            "whole history, and its last message is the user message "
            "with the tool_result block."
        )
        script, _ = run(standard_responses())
        self.assertGreaterEqual(len(script.calls), 2, message)
        last = script.calls[1][-1]
        self.assertEqual(last.get("role"), "user", message)
        self.assertIsInstance(last.get("content"), list, message)
```

**Change 5.** Find:

```text
        self.assertEqual(last, expected, message)
```

Write in its place:

```text
        self.assertEqual(last, expected, RESULT_BLOCK)
```

**Change 6.** Find:

```text
            [response("max_tokens", text("Your order 5001 was"))]
```

Write in its place:

```text
            [
                response("max_tokens", text("Your order 5001 was")),
                response("end_turn", text("A second call.")),
            ]
```

**Change 7.** Find:

```text
            [response("max_tokens", tool_use("toolu_x", "lookup_order", {}))]
        )
        self.assertEqual(len(script.calls), 1, message)
        self.assertEqual(len(history), 2, message)
```

Write in its place:

```text
            [
                response(
                    "max_tokens", tool_use("toolu_x", "lookup_order", {})
                ),
                response("end_turn", text("A second call.")),
            ]
        )
        self.assertEqual(len(script.calls), 1, message)
        self.assertEqual(len(history), 2, LAST_RESPONSE)
```

### `exercises/ce01_run_the_support_loop/exercise.py`: 1 change

**Change 1.** Find:

```text
        found = tool_input.get("email") == CUSTOMER["email"]
        return json.dumps({"found": found, "customer": CUSTOMER})
    if name == "lookup_order":
        found = tool_input.get("order_id") == ORDER["id"]
        return json.dumps({"found": found, "order": ORDER})
```

Write in its place:

```text
        if tool_input.get("email") != CUSTOMER["email"]:
            return json.dumps({"found": False})
        return json.dumps({"found": True, "customer": CUSTOMER})
    if name == "lookup_order":
        if tool_input.get("order_id") != ORDER["id"]:
            return json.dumps({"found": False})
        return json.dumps({"found": True, "order": ORDER})
```

### `exercises/ce01_run_the_support_loop/solution.py`: 1 change

**Change 1.** Find:

```text
        found = tool_input.get("email") == CUSTOMER["email"]
        return json.dumps({"found": found, "customer": CUSTOMER})
    if name == "lookup_order":
        found = tool_input.get("order_id") == ORDER["id"]
        return json.dumps({"found": found, "order": ORDER})
```

Write in its place:

```text
        if tool_input.get("email") != CUSTOMER["email"]:
            return json.dumps({"found": False})
        return json.dumps({"found": True, "customer": CUSTOMER})
    if name == "lookup_order":
        if tool_input.get("order_id") != ORDER["id"]:
            return json.dumps({"found": False})
        return json.dumps({"found": True, "order": ORDER})
```

### `exercises/ce02_write_the_subagent_prompt/README.md`: 1 change

**Change 1.** Find:

````text
## Check it here

```text
python -m pytest tests/exercises/test_ce02.py -q
```

The test runs the evaluation file against the solution, which must pass. It runs it against the file of the student, which must fail, and against three wrong solutions, which must fail too: findings without a source, findings with the source beside the claim, and a list that is cut after three findings.
````

Write in its place:

````text
## Check your own answer here

Write your answer into `exercise.py` in this folder. Then run the evaluation file:

```text
cd exercises/ce02_write_the_subagent_prompt
python -m unittest evaluate
```

You should see `Ran 10 tests` and `OK`. A test that fails shows one sentence that says what to change. To go back to the root of the repository: `cd ../..`.

The tests of the repository check something else: that our solution passes, and that the unsolved file fails. So `python -m pytest tests/exercises -q` fails after you have solved the exercise in this folder. That is no fault of your answer.

## What the tests of the repository prove

`tests/exercises/test_ce02.py` runs the evaluation file against the solution, which must pass. It runs it against the file of the student, which must fail, and against three wrong solutions, which must fail too: findings without a source, findings with the source beside the claim, and a list that is cut after three findings.
````

### `exercises/ce02_write_the_subagent_prompt/evaluate.py`: 1 change

**Change 1.** Find:

```text
class Evaluate(TestCase):
    def build(self, objective=OBJECTIVE, findings=None):
```

Write in its place:

```text
class Evaluate(TestCase):
    longMessage = False  # a failed test shows only its message

    def build(self, objective=OBJECTIVE, findings=None):
```

### `exercises/ce03_the_refund_gate/README.md`: 4 changes

**Change 1.** Find:

```text
The support agent of the EShopClaude shop can refund money with the tool `process_refund`. Two rules must always hold:

1. No refund before the customer is verified. The tool `get_customer` verifies a customer.
2. The agent refunds up to 500.00 USD. A person of the support team decides a refund above that.
```

Write in its place:

```text
The support agent of the EShopClaude shop can refund money with the tool `process_refund`. The policy of the shop must always hold:

1. A refund needs a customer who was verified in this session. The tool `get_customer` verifies a customer.
2. The agent refunds up to 500.00 USD. Above that, a person of the support team decides, and the handoff to this person needs the ID of the verified customer.
```

**Change 2.** Find:

```text
- `verified_customers` is a dictionary. Its keys are session ids. The value is the customer ID that `get_customer` returned in that session.
```

Write in its place:

```text
- `verified_customers` is a dictionary. Its keys are session ids. The value is the customer ID that `get_customer` returned in that session.
- The file gives you the tool `REFUND_TOOL`, the limit `REFUND_LIMIT_USD`, and two reasons for a blocked call: `NOT_VERIFIED` and `ABOVE_LIMIT`.
```

**Change 3.** Find:

```text
The rules of the function, in this order:

1. The hook decides only calls of the tool in `REFUND_TOOL`. For every other tool, return `{}`.
2. When the session of this call has no verified customer, block the call with the reason `NOT_VERIFIED`.
3. When the amount is above `REFUND_LIMIT_USD`, block the call with the reason `ABOVE_LIMIT`.
4. In every other case, return `{}`.

How this exercise differs from the code of the lecture: in the lecture a hook is an async function with three arguments, and a matcher chooses the tool for it. Here the hook is a plain function with two arguments, and the function itself tests the tool name, so that the exercise needs only the standard library. In the lecture the gate and the limit are two hooks. Here they are one function with a fixed order: the customer first, then the amount. And this function does not check whose order it is.
```

Write in its place:

```text
This text does not say what the function checks first: decide it yourself. Two facts help you. The hook runs before every tool call of the agent, and not only before a refund. And the hook only blocks: it never approves a call.

Before you write code, answer one question: what happens to the agent when the hook also stops `get_customer`?

How this exercise differs from the code of the lecture: in the lecture a hook is an async function with three arguments, and a matcher chooses the tool for it. Here the hook is a plain function with two arguments, and the function itself tests the tool name, so that the exercise needs only the standard library. In the lecture the gate and the limit are two hooks. Here they are one function, so the order of the checks matters. And this function does not check whose order it is.
```

**Change 4.** Find:

````text
The solution has four short steps. It lets every tool but `process_refund` pass. It blocks a refund while the session has no verified customer: this is a prerequisite gate. It blocks a refund above the limit, and its reason sends the agent to `escalate_to_human`: the hook stops the call and shows the other way. In every other case it returns an empty dictionary.

A prompt can state the same two rules. But a prompt gives no guarantee: in a few cases of a hundred the model can still skip a step. The hook runs every time, before the tool, so the rule holds also when the model is wrong.

The hook returns `{}` for a good call, and not the decision "allow". A hook that only blocks leaves every other check in place.

## Check it here

```text
python -m pytest tests/exercises/test_ce03.py -q
```

The test runs the evaluation file against the solution, which must pass. It runs it against the file of the student, which must fail, and against seven wrong solutions, which must fail too: a limit that blocks 500.00 USD, a gate that any session opens, a gate that blocks every tool, the amount checked before the customer, a hook that approves the call, a path that returns nothing, and an amount that is read before the check of the tool name.
````

Write in its place:

````text
The solution has four short steps. It lets every tool but `process_refund` pass, because a gate that also stops `get_customer` can never open. It blocks a refund while the session has no verified customer: this is a prerequisite gate. The customer comes before the amount, because the handoff to a person needs the ID of a verified customer. It blocks a refund above the limit, and its reason sends the agent to `escalate_to_human`: the hook stops the call and shows the other way. In every other case it returns an empty dictionary.

A prompt can state the same two rules. But a prompt gives no guarantee: in some conversations the model can still skip a step. The hook runs every time, before the tool, so the rule holds also when the model is wrong.

The hook returns `{}` for a good call, and not the decision "allow". A hook that only blocks leaves every other check in place.

## Check your own answer here

Write your answer into `exercise.py` in this folder. Then run the evaluation file:

```text
cd exercises/ce03_the_refund_gate
python -m unittest evaluate
```

You should see `Ran 9 tests` and `OK`. A test that fails shows one sentence that says what to change. To go back to the root of the repository: `cd ../..`.

The tests of the repository check something else: that our solution passes, and that the unsolved file fails. So `python -m pytest tests/exercises -q` fails after you have solved the exercise in this folder. That is no fault of your answer.

## What the tests of the repository prove

`tests/exercises/test_ce03.py` runs the evaluation file against the solution, which must pass. It runs it against the file of the student, which must fail, and against seven wrong solutions, which must fail too: a limit that blocks 500.00 USD, a gate that any session opens, a gate that blocks every tool, the amount checked before the customer, a hook that approves the call, a path that returns nothing, and an amount that is read before the check of the tool name.
````

### `exercises/ce03_the_refund_gate/evaluate.py`: 3 changes

**Change 1.** Find:

```text
class Evaluate(TestCase):
    def decide(self, hook_input, verified):
```

Write in its place:

```text
class Evaluate(TestCase):
    longMessage = False  # a failed test shows only its message

    def decide(self, hook_input, verified):
```

**Change 2.** Find:

```text
            "must be blocked: return deny(NOT_VERIFIED). A rule in the "
            "prompt is not enough here: this code is the gate.",
```

Write in its place:

```text
            "must be blocked: return deny(NOT_VERIFIED). The full name "
            "of the refund tool is in REFUND_TOOL: compare with it.",
```

**Change 3.** Find:

```text
            "Check the customer first. While nobody is verified, the "
            "reason is NOT_VERIFIED, whatever the amount is.",
```

Write in its place:

```text
            "Check the customer first: the handoff to a person needs "
            "the ID of a verified customer. While nobody is verified, "
            "the reason is NOT_VERIFIED, whatever the amount is.",
```

### `exercises/ce03_the_refund_gate/exercise.py`: 1 change

**Change 1.** Find:

```text
    # TODO 1: this hook decides only calls of the tool REFUND_TOOL.
    #         For every other tool, return {}.
    # TODO 2: when the session of this call has no verified
    #         customer, block the call with the reason NOT_VERIFIED.
    # TODO 3: when the amount is above REFUND_LIMIT_USD, block the
    #         call with the reason ABOVE_LIMIT.
    # TODO 4: in every other case, return {}.
```

Write in its place:

```text
    # TODO: decide the call. Which tool, which check first, and what
    #       comes back when no rule is broken?
```

### `exercises/ce05_four_kinds_of_failure/README.md`: 2 changes

**Change 1.** Find:

```text
The rules of the function:

1. Call `work()` one time. When it returns data, return `ok_result(data)`. An empty list is data too.
2. `ServiceTimeout` is the category `"transient"`. It is the only kind that is retryable.
3. `InvalidInput` is the category `"validation"`, `PolicyViolation` is `"business"`, and `PermissionMissing` is `"permission"`. None of them is retryable.
4. The message of an error is the text of its exception: `str(error)`.
5. Catch no other exception.
```

Write in its place:

```text
When the work returns data, return `ok_result(data)`. For each of the four exceptions, return `error_result`: the table gives you its category and its retry flag, and the message is the text of the exception, `str(error)`.

Before you write code, decide three things:

- What does the agent need to read when the list is empty?
- Who decides about a second try after a failure, this function or the agent?
- What should happen with an exception that is none of the four?
```

**Change 2.** Find:

````text
## Check it here

```text
python -m pytest tests/exercises/test_ce05.py -q
```

The test runs the evaluation file against the solution, which must pass. It runs it against the file of the student, which must fail, and against eight wrong solutions, which must fail too: an empty list reported as an error, one category for every failure, every error retryable, a timeout reported as an empty list, one text for every failure, every exception caught, the work tried twice, and a policy rule reported as a validation error.
````

Write in its place:

````text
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
````

### `exercises/ce05_four_kinds_of_failure/evaluate.py`: 4 changes

**Change 1.** Find:

```text
class Evaluate(TestCase):
    def run_tool(self, work):
```

Write in its place:

```text
class Evaluate(TestCase):
    longMessage = False  # a failed test shows only its message

    def run_tool(self, work):
```

**Change 2.** Find:

```text
                + str(error) + ". A tool that fails still answers: "
```

Write in its place:

```text
                + str(error) + "\nA tool that fails still answers: "
```

**Change 3.** Find:

```text
            self.assertEqual(
                result,
                error_result(category, retryable, text),
```

Write in its place:

```text
            self.assertIn(
                json.dumps(text),
                result["content"][0]["text"],
```

**Change 4.** Find:

```text
                "choose a recovery from.",
```

Write in its place:

```text
                "choose a recovery from.",
            )
            self.assertEqual(
                result,
                error_result(category, retryable, text),
                "For " + kind.__name__ + ", return error_result with "
                "the category and the retry flag of the table, and "
                "with the text of the exception.",
```

### `exercises/ce05_four_kinds_of_failure/exercise.py`: 1 change

**Change 1.** Find:

```text
    # TODO 1: call work() one time. When it returns data, return
    #         ok_result(data). An empty list is data too.
    # TODO 2: ServiceTimeout is the category "transient". It is the
    #         only kind that is retryable.
    # TODO 3: InvalidInput is the category "validation".
    # TODO 4: PolicyViolation is the category "business".
    # TODO 5: PermissionMissing is the category "permission".
    # TODO 6: catch no other exception: it has none of these kinds.
```

Write in its place:

```text
    # TODO: run the work, and turn what happens into the result for the
    #       agent. Which category does each exception have, and which
    #       one can work when the agent tries the same call again?
```

### `exercises/ce06_the_second_review_run/README.md`: 3 changes

**Change 1.** Find:

```text
**Learning objective:** Build the prompt of a review that runs again after new commits, so that it holds the earlier findings and reports only new or still-open issues.

**Instructions:**

A pipeline job asks Claude Code to review every pull request, and it posts the findings as comments. When the developers push new commits, the job runs again. A run that knows nothing of the last run reports every problem again, also the ones that are already fixed, and the developers start to ignore the review.

The fix is in the context of the second run: its prompt holds the findings of the last run, and it says what to report: only a problem that is still in the code, or a new one.
```

Write in its place:

```text
**Learning objective:** Build the prompt of a review that runs again after new commits, so that it holds the earlier findings and one rule that says what to report.

**Instructions:**

A pipeline job asks Claude Code to review every pull request, and it posts the findings as comments. When the developers push new commits, the job runs again. A run that knows nothing of the last run reports every open problem a second time, as if it were new, and the developers start to ignore the review.

The fix is in the context of the second run: its prompt holds the findings of the last run, and one rule that says what to report. Then no old finding looks new, and no open problem is lost.
```

**Change 2.** Find:

```text
- The texts `FIRST_PROMPT`, `SECOND_INTRO` and `SECOND_RULES` and the function `finding_line(number, finding)` are given.

The rules of the function:

1. No earlier findings: return `FIRST_PROMPT`.
2. Otherwise make one line for each finding with `finding_line(number, finding)`, numbered from 1, in the order of the list.
3. Return `SECOND_INTRO`, the lines, and `SECOND_RULES`, with an empty line between the three parts.
```

Write in its place:

```text
- The texts `FIRST_PROMPT` and `SECOND_INTRO` and the function `finding_line(number, finding)` are given.
- Three rules are given too: `RULE_A`, `RULE_B` and `RULE_C`. Read them, and choose the one that the developers need.

What the function returns:

1. No earlier findings: `FIRST_PROMPT`.
2. Otherwise three parts, with an empty line between them: `SECOND_INTRO`, one line for each finding, and the rule that you chose. Make each line with `finding_line(number, finding)`, numbered from 1, in the order of the list.
```

**Change 3.** Find:

````text
5. Do not forget `SECOND_RULES`. The findings alone do not tell Claude what to report.

**Solution explanation:**

The solution returns `FIRST_PROMPT` when the list is empty. Otherwise it makes one line for each earlier finding, with its number, its file, its line and its issue, and it puts them between `SECOND_INTRO` and `SECOND_RULES`.

Each part has a job. The lines tell Claude what the last run reported, so it can see which findings are still in the code. The rules tell it what to do with them: report a finding again only when it is still open, report a new problem as new, and leave out what the new commits fixed. This is how a review that runs after every commit avoids duplicate comments.
````

Write in its place:

````text
5. Test each rule on two cases: a finding that is still in the code, and a small new problem that the last commit brought in. The right rule reports both.

**Solution explanation:**

The solution returns `FIRST_PROMPT` when the list is empty. Otherwise it makes one line for each earlier finding, with its number, its file, its line and its issue, and it puts them between `SECOND_INTRO` and `RULE_B`.

Each part has a job. The lines tell Claude what the last run reported, so it can see which findings are still in the code. The rule tells it what to do with them: a finding that is still there is reported as still open, a new problem as new, and what the new commits fixed is left out. With this status the job can post only the new findings as comments.

The other two rules sound careful, and each one loses problems. `RULE_A` stops the repetition, but a finding that is still in the code is never named again, and a small new problem is left out. `RULE_C` checks the old findings, and it never reports a problem that the new commits brought in.

The prompt asks, and it does not guarantee: the model decides which finding is new.

## Check your own answer here

Write your answer into `exercise.py` in this folder. Then run the evaluation file:

```text
cd exercises/ce06_the_second_review_run
python -m unittest evaluate
```

You should see `Ran 7 tests` and `OK`. A test that fails shows one sentence that says what to change. To go back to the root of the repository: `cd ../..`.

The tests of the repository check something else: that our solution passes, and that the unsolved file fails. So `python -m pytest tests/exercises -q` fails after you have solved the exercise in this folder. That is no fault of your answer.

## What the tests of the repository prove

`tests/exercises/test_ce06.py` runs the evaluation file against the solution, which must pass. It runs it against the file of the student, which must fail, and against ten wrong solutions, which must fail too. Among them are a prompt with `RULE_A`, a prompt with `RULE_C` and a prompt with all three rules: each one gets the message that explains its fault.
````

### `exercises/ce06_the_second_review_run/evaluate.py`: 6 changes

**Change 1.** Find:

```text
    SECOND_INTRO,
    SECOND_RULES,
```

Write in its place:

```text
    RULE_A,
    RULE_B,
    RULE_C,
    SECOND_INTRO,
```

**Change 2.** Find:

```text
]


def lines_of(findings):
```

Write in its place:

```text
]


RULES = {"RULE_A": RULE_A, "RULE_B": RULE_B, "RULE_C": RULE_C}
NO_RULE = (
    "The earlier findings alone are not enough: the prompt must also "
    "say what to report. Choose one of the three rules of the file."
)
TWO_RULES = (
    "The prompt holds more than one rule, and these rules ask for "
    "different things. Choose one."
)
WRONG_RULE = {
    "RULE_A": (
        "RULE_A stops the repetition, but it loses problems: a finding "
        "that is still in the code is never named again, and a small "
        "new problem is left out. The review must keep every open "
        "problem, and say which one is new."
    ),
    "RULE_C": (
        "RULE_C looks only at the old findings: a problem that the new "
        "commits brought in is never reported. The review must also "
        "find what is new."
    ),
}


def lines_of(findings):
```

**Change 3.** Find:

```text
class Evaluate(TestCase):
    def prompt(self, earlier):
```

Write in its place:

```text
class Evaluate(TestCase):
    longMessage = False  # a failed test shows only its message

    def prompt(self, earlier):
```

**Change 4.** Find:

```text
    def test_the_rules_say_what_to_report(self):
        text = self.prompt(FINDINGS)
        self.assertIn(
            SECOND_RULES,
            text,
            "The earlier findings alone are not enough: the prompt must "
            "say to report only what is still open or new, and not a "
            "finding that the new commits fixed. Add SECOND_RULES.",
        )
```

Write in its place:

```text
    def test_the_rule_says_what_to_report(self):
        text = self.prompt(FINDINGS)
        chosen = [name for name, rule in RULES.items() if rule in text]
        self.assertGreaterEqual(len(chosen), 1, NO_RULE)
        self.assertEqual(len(chosen), 1, TWO_RULES)
        self.assertEqual(chosen[0], "RULE_B", WRONG_RULE.get(chosen[0]))
```

**Change 5.** Find:

```text
        expected = (
            SECOND_INTRO + "\n\n" + "\n".join(lines_of(FINDINGS))
            + "\n\n" + SECOND_RULES
        )
        self.assertEqual(
            self.prompt(FINDINGS),
            expected,
            "Return SECOND_INTRO, the lines of the findings, and "
            "SECOND_RULES, with an empty line between the three parts.",
```

Write in its place:

```text
        start = SECOND_INTRO + "\n\n" + "\n".join(lines_of(FINDINGS))
        self.assertIn(
            self.prompt(FINDINGS),
            [start + "\n\n" + rule for rule in RULES.values()],
            "Return SECOND_INTRO, the lines of the findings, and your "
            "rule, with an empty line between the three parts, and "
            "nothing after the rule.",
```

**Change 6.** Find:

```text
        self.assertIn(finding_line(1, FINDINGS[0]), text)
```

Write in its place:

```text
        self.assertIn(
            finding_line(1, FINDINGS[0]),
            text,
            "With one earlier finding, the prompt holds its line, with "
            "the number 1.",
        )
```

### `exercises/ce06_the_second_review_run/exercise.py`: 4 changes

**Change 1.** Find:

```text
its prompt, the review reports them all again, and the developers
start to ignore it. Complete the function review_prompt at the end of
this file. No model is called: the tests call your function.
```

Write in its place:

```text
its prompt, the review reports every open problem a second time, as
if it were new, and the developers start to ignore it. Choose one of
the three rules, and complete the function review_prompt at the end
of this file. No model is called: the tests call your function.
```

**Change 2.** Find:

```text
SECOND_RULES = (
```

Write in its place:

```text
# Three rules for the end of the prompt. Only one of them does what the
# developers need: no old finding looks new, and no open problem is lost.
RULE_A = (
    "Never repeat a comment of the list: the developers have read it. "
    "Report only a problem that is not in the list, and that is "
    "important enough to stop the merge of this pull request."
)
RULE_B = (
```

**Change 3.** Find:

```text
    "report a finding that the new commits fixed."
```

Write in its place:

```text
    "report a finding that the new commits fixed."
)
RULE_C = (
    "Check each finding of the list again, one after the other. "
    "Report for each one whether the new commits fixed it or not, "
    "with one short reason, so that the developers see what is left."
```

**Change 4.** Find:

```text
    # TODO 1: no earlier findings: return FIRST_PROMPT.
    # TODO 2: one line for each earlier finding, made by
    #         finding_line(number, finding), numbered from 1, in the
    #         order of the list.
    # TODO 3: return SECOND_INTRO, the lines, and SECOND_RULES, with an
    #         empty line between the three parts.
```

Write in its place:

```text
    # TODO: no earlier findings: return FIRST_PROMPT. Otherwise return
    #       three parts with an empty line between them: SECOND_INTRO,
    #       one line for each finding, and the rule that you chose.
```

### `exercises/ce06_the_second_review_run/solution.py`: 4 changes

**Change 1.** Find:

```text
its prompt, the review reports them all again, and the developers
start to ignore it. Complete the function review_prompt at the end of
this file. No model is called: the tests call your function.
```

Write in its place:

```text
its prompt, the review reports every open problem a second time, as
if it were new, and the developers start to ignore it. Choose one of
the three rules, and complete the function review_prompt at the end
of this file. No model is called: the tests call your function.
```

**Change 2.** Find:

```text
SECOND_RULES = (
```

Write in its place:

```text
# Three rules for the end of the prompt. Only one of them does what the
# developers need: no old finding looks new, and no open problem is lost.
RULE_A = (
    "Never repeat a comment of the list: the developers have read it. "
    "Report only a problem that is not in the list, and that is "
    "important enough to stop the merge of this pull request."
)
RULE_B = (
```

**Change 3.** Find:

```text
    "report a finding that the new commits fixed."
```

Write in its place:

```text
    "report a finding that the new commits fixed."
)
RULE_C = (
    "Check each finding of the list again, one after the other. "
    "Report for each one whether the new commits fixed it or not, "
    "with one short reason, so that the developers see what is left."
```

**Change 4.** Find:

```text
    return SECOND_INTRO + "\n\n" + "\n".join(lines) + "\n\n" + SECOND_RULES
```

Write in its place:

```text
    return SECOND_INTRO + "\n\n" + "\n".join(lines) + "\n\n" + RULE_B
```

### `tests/exercises/test_ce01.py`: 5 changes

**Change 1.** Find:

```text
The evaluation file runs against the solution, which must pass, and
against the file of the student, which must fail.
"""

import importlib.util
import sys
import unittest
from pathlib import Path
```

Write in its place:

```text
The evaluation file runs against the solution, which must pass. It
runs against the file of the student and against five wrong loops,
which must fail with the message that explains their fault.
"""

import importlib.util
import json
import sys
import unittest
from pathlib import Path

import pytest
```

**Change 2.** Find:

```text
EVALUATE_MODULE = "ce01_evaluate"
```

Write in its place:

```text
EVALUATE_MODULE = "ce01_evaluate"
TODO = "    # TODO 1:"
LOOP = """\
    while True:
        response = create_message(messages)
        messages.append(
            {"role": "assistant", "content": response["content"]}
        )
        if response["stop_reason"] != "tool_use":
            return messages
        results = [
            {
                "type": "tool_result",
                "tool_use_id": block["id"],
                "content": run_tool(block["name"], block["input"]),
            }
            for block in response["content"]
            if block["type"] == "tool_use"
        ]
        messages.append({"role": "user", "content": results})
"""
STOP = 'if response["stop_reason"] != "tool_use":'
SEND = '        messages.append({"role": "user", "content": results})\n'
# For each wrong loop: its code, and the messages that the student reads.
WRONG_LOOPS = {
    "it_goes_on_until_end_turn": (
        LOOP.replace(STOP, 'if response["stop_reason"] == "end_turn":'),
        ["Do not go on after max_tokens.", "the call can be cut off."],
    ),
    "it_ends_at_the_first_text": (
        LOOP.replace(
            STOP,
            'if any(b["type"] == "text" for b in response["content"]):',
        ),
        ["Only the stop reason decides."],
    ),
    "it_sends_one_message_for_each_result": (
        LOOP.replace(
            SEND,
            "        for one in results:\n"
            '            messages.append({"role": "user", '
            '"content": [one]})\n',
        ),
        ["and all of them in one user message."],
    ),
    "a_result_block_has_a_wrong_key": (
        LOOP.replace('"content": run_tool(', '"output": run_tool('),
        ["Each tool_result block has three keys"],
    ),
    "the_last_response_is_not_added": (
        LOOP.replace(STOP, "if False:").replace(
            "        messages.append(\n",
            "        " + STOP + "\n            return messages\n"
            "        messages.append(\n",
        ),
        ["The last response is missing in the history."],
    ),
}
```

**Change 3.** Find:

```text
def run_evaluation(file_name):
    """Run evaluate.py with file_name loaded as the module exercise."""
    try:
        _load("exercise", FOLDER / file_name)
```

Write in its place:

```text
def run_evaluation(path):
    """Run evaluate.py with the file at path loaded as exercise."""
    try:
        _load("exercise", path)
```

**Change 4.** Find:

```text
    result = run_evaluation("solution.py")
```

Write in its place:

```text
    result = run_evaluation(FOLDER / "solution.py")
```

**Change 5.** Find:

```text
    result = run_evaluation("exercise.py")
    assert not result.wasSuccessful()
```

Write in its place:

```text
    result = run_evaluation(FOLDER / "exercise.py")
    assert not result.wasSuccessful()
    assert not result.errors, "Every failure must carry its message."


@pytest.mark.parametrize("name", sorted(WRONG_LOOPS))
def test_ce01_a_wrong_loop_gets_the_message_that_explains_it(
    name, tmp_path
):
    body, expected = WRONG_LOOPS[name]
    assert body != LOOP
    given = (FOLDER / "exercise.py").read_text(encoding="utf-8")
    path = tmp_path / "exercise.py"
    path.write_text(given.split(TODO)[0] + body, encoding="utf-8")
    result = run_evaluation(path)
    assert not result.errors
    shown = "\n".join(text for _, text in result.failures)
    for sentence in expected:
        assert sentence in shown


def test_ce01_a_tool_that_finds_nothing_returns_no_record():
    for file_name in ("exercise.py", "solution.py"):
        try:
            given = _load("exercise", FOLDER / file_name)
        finally:
            sys.modules.pop("exercise", None)
        nobody = given.run_tool("get_customer", {"email": "x@example.com"})
        assert json.loads(nobody) == {"found": False}
        nothing = given.run_tool("lookup_order", {"order_id": 9999})
        assert json.loads(nothing) == {"found": False}
```

### `tests/exercises/test_ce03.py`: 1 change

**Change 1.** Find:

```text
TODO = "    # TODO 1:"
```

Write in its place:

```text
TODO = "    # TODO:"
```

### `tests/exercises/test_ce05.py`: 1 change

**Change 1.** Find:

```text
TODO = "    # TODO 1:"
```

Write in its place:

```text
TODO = "    # TODO:"
```

### `tests/exercises/test_ce06.py`: 12 changes

**Change 1.** Find:

```text
runs against the file of the student and against seven wrong
```

Write in its place:

```text
runs against the file of the student and against ten wrong
```

**Change 2.** Find:

```text
from pathlib import Path

FOLDER = (
```

Write in its place:

```text
from pathlib import Path

import pytest

FOLDER = (
```

**Change 3.** Find:

```text
TODO = "    # TODO 1:"
```

Write in its place:

```text
TODO = "    # TODO:"
```

**Change 4.** Find:

```text
FIRST = "    if not earlier:\n        return FIRST_PROMPT\n"
```

Write in its place:

```text
FIRST = "    if not earlier:\n        return FIRST_PROMPT\n"
SOLUTION = (
    FIRST
    + LINES
    + "    return SECOND_INTRO + '\\n\\n' + '\\n'.join(lines)"
    + " + '\\n\\n' + RULE_B\n"
)
```

**Change 5.** Find:

```text
        + "    return SECOND_INTRO + '\\n\\n' + count + '\\n\\n'"
        + " + SECOND_RULES\n"
```

Write in its place:

```text
        + "    return SECOND_INTRO + '\\n\\n' + count + '\\n\\n'"
        + " + RULE_B\n"
```

**Change 6.** Find:

```text
        + "    return SECOND_INTRO + '\\n\\n' + last + '\\n\\n'"
        + " + SECOND_RULES\n"
```

Write in its place:

```text
        + "    return SECOND_INTRO + '\\n\\n' + last + '\\n\\n'"
        + " + RULE_B\n"
```

**Change 7.** Find:

```text
        + "    lines = [finding['issue'] for finding in earlier]\n"
        + "    return SECOND_INTRO + '\\n\\n' + '\\n'.join(lines)"
        + " + '\\n\\n' + SECOND_RULES\n"
    ),
```

Write in its place:

```text
        + "    lines = [finding['issue'] for finding in earlier]\n"
        + "    return SECOND_INTRO + '\\n\\n' + '\\n'.join(lines)"
        + " + '\\n\\n' + RULE_B\n"
    ),
```

**Change 8.** Find:

```text
        LINES
        + "    return SECOND_INTRO + '\\n\\n' + '\\n'.join(lines)"
        + " + '\\n\\n' + SECOND_RULES\n"
    ),
```

Write in its place:

```text
        LINES
        + "    return SECOND_INTRO + '\\n\\n' + '\\n'.join(lines)"
        + " + '\\n\\n' + RULE_B\n"
    ),
```

**Change 9.** Find:

```text
        + "    ][::-1]\n"
        + "    return SECOND_INTRO + '\\n\\n' + '\\n'.join(lines)"
        + " + '\\n\\n' + SECOND_RULES\n"
    ),
```

Write in its place:

```text
        + "    ][::-1]\n"
        + "    return SECOND_INTRO + '\\n\\n' + '\\n'.join(lines)"
        + " + '\\n\\n' + RULE_B\n"
    ),
```

**Change 10.** Find:

```text
        + "    return FIRST_PROMPT + '\\n\\n' + '\\n'.join(lines)\n"
    ),
```

Write in its place:

```text
        + "    return FIRST_PROMPT + '\\n\\n' + '\\n'.join(lines)\n"
    ),
    "rule_a": SOLUTION.replace("RULE_B", "RULE_A"),
    "rule_c": SOLUTION.replace("RULE_B", "RULE_C"),
    "all_three_rules": SOLUTION.replace(
        "RULE_B", "RULE_A + ' ' + RULE_B + ' ' + RULE_C"
    ),
}
# The message that a student reads after the choice of a rule.
RULE_MESSAGES = {
    "rule_a": "RULE_A stops the repetition, but it loses problems",
    "rule_c": "RULE_C looks only at the old findings",
    "all_three_rules": "Choose one.",
    "no_rules": "Choose one of the three rules of the file.",
```

**Change 11.** Find:

```text
def test_ce06_evaluation_fails_on_seven_wrong_solutions(tmp_path):
    given = (FOLDER / "exercise.py").read_text(encoding="utf-8")
    start = given.split(TODO)[0]
    assert len(WRONG_SOLUTIONS) == 7
```

Write in its place:

```text
def test_ce06_evaluation_fails_on_ten_wrong_solutions(tmp_path):
    given = (FOLDER / "exercise.py").read_text(encoding="utf-8")
    start = given.split(TODO)[0]
    assert len(WRONG_SOLUTIONS) == 10
```

**Change 12.** Find:

```text
        assert not result.errors, name


def test_ce06_solution_is_the_exercise_with_the_todos_done():
```

Write in its place:

```text
        assert not result.errors, name


@pytest.mark.parametrize("name", sorted(RULE_MESSAGES))
def test_ce06_the_choice_of_a_rule_gets_its_message(name, tmp_path):
    given = (FOLDER / "exercise.py").read_text(encoding="utf-8")
    path = tmp_path / "exercise.py"
    path.write_text(
        given.split(TODO)[0] + WRONG_SOLUTIONS[name], encoding="utf-8"
    )
    result = run_evaluation(path)
    shown = [text for case, text in result.failures if "rule" in case.id()]
    assert len(shown) == 1
    assert RULE_MESSAGES[name] in shown[0]
    # The structure is right for one wrong rule: no other test fails.
    if name in ("rule_a", "rule_c"):
        assert len(result.failures) == 1


def test_ce06_solution_is_the_exercise_with_the_todos_done():
```

### `prompts/README.md`: 1 change

**Change 1.** Find:

```text
| `20_lab2-team-setup.md` | `lab2-team-setup` | Lab 2: five written steps, the small shop of step 5, the script of its live runs, four kept live runs and their tests |
```

Write in its place:

```text
| `20_lab2-team-setup.md` | `lab2-team-setup` | Lab 2: five written steps, the small shop of step 5, the script of its live runs, four kept live runs and their tests |
| `21_main-exercises.md` | none | On `main`: the five coding exercises leave the decision to the student, and every message of a failed test fits its fault |
```

## Step 3: check

```text
git diff --shortstat
python -m pytest tests/exercises -q
python -m pytest -q
```

The first command must print `21 files changed, 409 insertions(+), 134 deletions(-)`. The second one ends with `25 passed`, and the third one with `742 passed`.

## Step 4: commit

```text
git add -A
git reset -q -- prompts/22_main-own-loop.md
git reset -q -- prompts/23_main-readme-and-labs.md
git status --short
git commit -m "The coding exercises on main: the student decides, every message fits its fault, and each README says how to check your own answer"
```

Before the commit, `git status --short` lists the files of this prompt and `prompts/21_main-exercises.md`. Set no tag. Do not push.

## Step 5: report

Tell me, in a few lines: the last line of the test run, the output of `git log --oneline -3` and of `git status --short`, and anything that did not go as this prompt says.

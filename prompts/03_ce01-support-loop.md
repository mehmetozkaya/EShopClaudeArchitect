# Prompt 03: the coding exercise CE01, "Run the support loop"

This prompt builds the first coding exercise of the course. A student solves it in the browser, in a Udemy coding exercise, after the lecture on the support loop. It starts from the tag `s03-loop`. It sets no tag.

A Udemy coding exercise for Python has three files: the file that the student gets (`exercise.py`), the solution, and an evaluation file with unit tests of the `unittest` framework. The evaluation file imports from `exercise`. Only the standard library is used, and nothing is read from a file or from the network.

## Rules

1. Work only in this folder, the root of the repository. Create exactly the files of this prompt. Change no other file, except the README row of step 5.
2. Copy the blocks "exact content" as they are.
3. Standard library only. The three Python files must run on Python 3.10.
4. Keep every line at 79 characters or less.
5. The Python command is `python`. When a command fails, stop and tell me the error.
6. Do not push.

## Step 1: check the starting point

Run `git status`, `git tag` (it lists `s00-start` and `s03-loop`) and `python -m pytest -q` (`18 passed`). The only changes that `git status` shows are in `prompts/`: the prompt file of this step and its row in `prompts/README.md`. They are mine: leave them as they are, and commit them with your work.

## Step 2: the three files of the exercise

Create the folder `exercises/ce01_run_the_support_loop/`.

### `exercise.py` (exact content)

```python
"""Coding exercise: run the support loop.

Complete the function run_support_loop at the end of this file.
No model is called here: the tests feed prepared responses.
"""

import json

CUSTOMER = {
    "buyerId": "buyer-1001",
    "name": "Anna Keller",
    "email": "anna.keller@example.com",
}
ORDER = {
    "id": 5001,
    "buyerId": "buyer-1001",
    "status": "Shipped",
    "total": 108.90,
}


def run_tool(name, tool_input):
    """Given: run one tool of the support agent, return a string."""
    if name == "get_customer":
        found = tool_input.get("email") == CUSTOMER["email"]
        return json.dumps({"found": found, "customer": CUSTOMER})
    if name == "lookup_order":
        found = tool_input.get("order_id") == ORDER["id"]
        return json.dumps({"found": found, "order": ORDER})
    raise ValueError("Unknown tool: " + name)


def run_support_loop(create_message, user_message):
    """Run the loop until the model stops asking for tools.

    create_message(messages) stands in for the Claude API. It returns
    a response: a dictionary with "stop_reason" and "content".
    Read a dictionary with square brackets: response["stop_reason"].
    Return the full history: the list of messages.
    """
    messages = [{"role": "user", "content": user_message}]
    # TODO 1: call create_message(messages). Add the content of the
    #         response to the history, as an assistant message.
    # TODO 2: when the stop reason is "tool_use", add ONE user message
    #         with one tool_result block for each tool_use block.
    #         Then call the model again.
    # TODO 3: when the stop reason is anything else, stop.
    return messages
```

### `solution.py`

The same file as `exercise.py`, line for line, with one change: the body of `run_support_loop` after its docstring is this (exact content):

```python
    messages = [{"role": "user", "content": user_message}]
    while True:
        response = create_message(messages)
        messages.append(
            {"role": "assistant", "content": response["content"]}
        )
        if response["stop_reason"] != "tool_use":
            return messages
        results = []
        for block in response["content"]:
            if block["type"] == "tool_use":
                results.append(
                    {
                        "type": "tool_result",
                        "tool_use_id": block["id"],
                        "content": run_tool(block["name"], block["input"]),
                    }
                )
        messages.append({"role": "user", "content": results})
```

### `evaluate.py`

The evaluation file, as Udemy runs it. It starts with these lines (exact content):

```python
import copy
from unittest import TestCase

from exercise import run_support_loop, run_tool
```

Then:

- A small helper class `Script`: it is built from a list of prepared responses. Its method `create_message(messages)` stores a deep copy of `messages` in the list `calls`, and returns the next response. When no response is left, it fails with `AssertionError("The loop called the model again after the last response.")`.
- Three small helper functions that build a response as a dictionary: `text(...)` for a text block, `tool_use(id, name, tool_input)` for a tool use block, and `response(stop_reason, *blocks)`.
- The question of every test: `Where is my order 5001? My email is anna.keller@example.com.`
- The standard script of three responses: (1) `tool_use`, with a text block "I will verify your account first." and a tool use block `toolu_1` for `get_customer` with the email; (2) `tool_use`, with one tool use block `toolu_2` for `lookup_order` with the order 5001; (3) `end_turn`, with a text block "Your order 5001 was shipped."
- `class Evaluate(TestCase)` with these nine tests. Every assertion has a message for the student, as its last argument: one plain sentence that says what the loop must do. The messages below are exact.

| Test method | What it checks | Message for the student |
| --- | --- | --- |
| `test_goes_on_while_the_stop_reason_is_tool_use` | With the standard script, the model is called 3 times | `The loop must call the model again after every response with the stop reason tool_use.` |
| `test_stops_on_end_turn` | With a script of one response with `end_turn`, the model is called once, and the history has 2 messages | `The loop must stop when the stop reason is end_turn.` |
| `test_text_does_not_end_the_loop` | With the standard script, the history has more than 2 messages: the text of the first response did not end the loop | `A response can hold text and a tool call together. Only the stop reason decides.` |
| `test_adds_the_content_of_the_assistant_unchanged` | With the standard script, the second message of the history is `{"role": "assistant", "content": <the content of response 1>}` | `Add the content of every response to the history, unchanged, as an assistant message.` |
| `test_adds_one_tool_result_for_each_tool_use` | With a script whose first response holds two tool use blocks (`toolu_a` for `get_customer`, `toolu_b` for `lookup_order`) and whose second response is `end_turn`: the third message of the history is a user message with exactly two blocks, in the same order, each `{"type": "tool_result", "tool_use_id": ..., "content": <what run_tool returns>}` | `Add one tool_result block for each tool_use block, with its id, in one user message.` |
| `test_the_model_sees_the_tool_result` | With the standard script, the second call got a history whose last message holds the result of `get_customer` | `Send the history with the tool results in the next call.` |
| `test_returns_the_full_history` | With the standard script, the roles of the history are user, assistant, user, assistant, user, assistant | `Return the full history: every assistant message and every message with tool results.` |
| `test_another_stop_reason_ends_the_loop` | With a script of one response with the stop reason `max_tokens` and a text block, the model is called once | `Any stop reason other than tool_use ends the loop. Do not go on after max_tokens.` |
| `test_a_cut_off_tool_call_is_not_run` | With a script of one response with the stop reason `max_tokens` and one tool use block (`toolu_x` for `lookup_order`, with an empty input): the model is called once, and the history has exactly 2 messages | `When the stop reason is max_tokens, stop, also when the content holds a tool call: the call can be cut off.` |

### `README.md` (in the folder of the exercise, exact content)

````markdown
# CE01: Run the support loop

A coding exercise of the course, for the Udemy coding exercise tool. It follows the lecture "In Practice: The Support Loop in Python". Language: Python 3.10. Standard library only. No model is called, and no API key is needed.

| File | What it is in Udemy |
| --- | --- |
| `exercise.py` | The file that the student gets |
| `solution.py` | The solution file. In Udemy it has the name `exercise.py` too |
| `evaluate.py` | The evaluation file: nine unit tests, each with a message for the student |

## The texts for Udemy

**Title:** Run the support loop

**Learning objective:** Write an agentic loop that goes on while the stop reason is tool_use, and ends on any other stop reason.

**Instructions:**

The support agent of the EShopClaude shop gets the question "Where is my order?". The model needs two tools to answer it. Your job is the loop around the model.

Complete the function `run_support_loop(create_message, user_message)`.

- `create_message(messages)` stands in for the Claude API. It returns a response: a dictionary with `stop_reason` and `content`. The content is a list of blocks. A text block is `{"type": "text", "text": "..."}`. A tool use block is `{"type": "tool_use", "id": "...", "name": "...", "input": {...}}`.
- `run_tool(name, tool_input)` is given. It runs one tool and returns its result as a string.

A response and its blocks are dictionaries here. Read them with square brackets, for example `response["stop_reason"]` and `block["type"]`.

The loop does four things:

1. It calls `create_message` with the history.
2. It adds the content of the response to the history, unchanged, as an assistant message.
3. When the stop reason is `tool_use`: it adds one user message with one block for each tool use block of the response, `{"type": "tool_result", "tool_use_id": <the id of the tool use block>, "content": <the result of run_tool>}`. Then it calls the model again.
4. When the stop reason is anything else: it stops, and returns the history.

No model is called. The tests feed prepared responses.

**Hint 1:** `while True:` with a `return` inside is a good shape for this loop.

**Hint 2:** Do not look at the text of a response. A response can hold text and a tool call together. Only the stop reason decides.

**Hint 3:** All tool results of one response go into one user message, in the order of the tool calls.

**Hint 4:** Write `response["stop_reason"]`, not `response.stop_reason`. In this exercise a response is a plain dictionary.

**Solution explanation:** The loop reads one field, `stop_reason`. While it is `tool_use`, the loop adds two messages to the history and calls the model again: the content of the assistant, and one user message with a tool result for each tool call. Any other stop reason ends the loop. The text of a response never decides: the first response of the tests holds text and a tool call together.

## Check it here

```text
python -m pytest tests/exercises -q
```

The tests run the evaluation file against the solution, which must pass all nine tests, and against the file of the student, which must fail.
````

## Step 3: the test of the repository

Create `tests/exercises/test_ce01.py`. It proves the exercise with the test command of the repository. It has one helper and two tests.

- The helper loads a file of the exercise folder under the module name `exercise` (with `importlib.util`, and it puts the module into `sys.modules["exercise"]`), then loads `evaluate.py` fresh, runs its class `Evaluate` with `unittest`, and returns the result. After the run it removes `exercise` and the evaluation module from `sys.modules`.
- `test_ce01_evaluation_passes_on_the_solution`: with `solution.py`, the run was successful, and 9 tests ran.
- `test_ce01_evaluation_fails_on_the_exercise_file`: with `exercise.py`, the run was not successful.

## Step 4: check the three files as Udemy would

Run these two commands. The first must pass on all nine tests. The second must fail.

```text
python -c "import shutil,subprocess,sys,tempfile,pathlib; d=pathlib.Path(tempfile.mkdtemp()); s=pathlib.Path('exercises/ce01_run_the_support_loop'); shutil.copy(s/'solution.py', d/'exercise.py'); shutil.copy(s/'evaluate.py', d/'evaluate.py'); sys.exit(subprocess.call([sys.executable,'-m','unittest','-q','evaluate'], cwd=d))"
python -c "import shutil,subprocess,sys,tempfile,pathlib; d=pathlib.Path(tempfile.mkdtemp()); s=pathlib.Path('exercises/ce01_run_the_support_loop'); shutil.copy(s/'exercise.py', d/'exercise.py'); shutil.copy(s/'evaluate.py', d/'evaluate.py'); sys.exit(subprocess.call([sys.executable,'-m','unittest','-q','evaluate'], cwd=d))"
```

## Step 5: the README of the root

In `README.md`, add one row to the table "Folders", and remove `exercises/` from the sentence "More folders come with the later sections":

```text
| `exercises/` | The coding exercises of the course. Each folder holds the file of the student, the solution and the evaluation file |
```

## Step 6: build, test and keep the output

```text
python -m compileall -q src exercises
python -m pytest -q
```

The second command must end with `20 passed`. Create `test-runs/ce01.txt` with: the date and time, the output of `python --version`, the two commands of step 4 with their exit codes and their output, and the two commands of this step with their exit codes and their full output, as this computer printed it.

## Step 7: commit

```text
git add -A
git commit -m "CE01: the coding exercise Run the support loop, with its solution and its evaluation file"
```

No tag. Do not push.

## Step 8: report

Tell me, in a few lines: the files that you created, the last line of the test run, the result of the two commands of step 4, the output of `git log --oneline -3`, and anything that did not go as this prompt says.

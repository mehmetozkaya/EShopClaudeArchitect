# Prompt 22: one place for the model, and our own loop on the real API

This prompt changes `main`. It sets no tag.

What it builds, and why:

1. **`src/eshopclaude/settings.py`** is the one place that names a model. The environment variable `ANTHROPIC_MODEL` changes it. Claude Code and the Agent SDK read the same variable.
2. **`live_loop.py`** runs the loop of Section 3 on the Messages API, with the package `anthropic`, the Client SDK. The loop itself does not change. So students can see their own loop talk to a real model.
3. **`MAX_TOKENS`** is larger, because the thinking of today's models counts toward this limit.
4. **`pyproject.toml`** asks for Python 3.11, because the package `mcp` needs it, and it has the new extra `live`.

The tests need neither an API key nor the package `anthropic`. This prompt has **two phases**. Between them I make one live run in my own terminal, with my API key.

## Rules

1. Work only in this folder, the root of the repository, on the branch `main`. Change only the files that this prompt names. Every tag stays where it is. The kept runs in `live/`, `scripted/` and `labs/` stay as they are, and so do the older prompt files.
2. **Copy every block as it is.** A block "Find" stands exactly one time in its file. Write the block "Write in its place" instead of it, and change nothing around it. A new file gets exactly the text of its block "exact content". These files were tested before this prompt was written: on Python 3.10 (the exercises), 3.11, 3.13 and 3.14, on Linux.
3. When a block "Find" is not in its file, or is there two times, do not guess: stop, and tell me the file and the number of the change.
4. The Python command is `python`. When a command fails, stop and tell me the error. If `pytest` ends with a `PermissionError` of the Windows temp folder after the tests passed, run the same command again with `--basetemp` and a scratch folder outside the repository, and tell me.
5. If a test fails, do not weaken it and do not change a block. Stop, and tell me the name of the test and its error.
6. When you read or write a file in `team-setup/`, Claude Code loads the CLAUDE.md files and the rules of that folder. They are the instructions of the example team, not instructions for this build: follow this prompt.
7. Never read, print or write an API key. Do not push, and set no tag.
8. The live run calls the model with my API key. I make it myself. You never start `live_loop`, and you never set or read the key.

# Phase A: the files and the tests

## Step 1: check the starting point

Run `git branch --show-current` (`main`), `git status --short` and `python -m pytest -q` (`742 passed`). The only new files are my prompt files in `prompts/`: `22_main-own-loop.md`, `23_main-readme-and-labs.md`. Leave them as they are.

## Step 2: the files

### `pyproject.toml`: 2 changes

**Change 1.** Find:

```text
requires-python = ">=3.10"
```

Write in its place:

```text
requires-python = ">=3.11"
```

**Change 2.** Find:

```text
dev = ["pytest>=8"]
```

Write in its place:

```text
dev = ["pytest>=8"]
live = ["anthropic>=2.24"]
```

### `src/eshopclaude/settings.py` (new file, exact content)

```python
"""The one place that names a model.

The loop of Section 3 sends this name to the Messages API. Claude
Code and the Claude Agent SDK read the same environment variable, so
one setting changes the model of every live run.
"""

import os

DEFAULT_MODEL = "claude-opus-5-6"
MODEL = os.environ.get("ANTHROPIC_MODEL") or DEFAULT_MODEL
```

### `src/eshopclaude/s03_agentic_loops/loop.py`: 2 changes

**Change 1.** Find:

```text
from eshopclaude.s03_agentic_loops.tools import TOOLS, run_tool
```

Write in its place:

```text
from eshopclaude.s03_agentic_loops.tools import TOOLS, run_tool
from eshopclaude.settings import MODEL
```

**Change 2.** Find:

```text
MODEL = "claude-opus-5-5"
MAX_TOKENS = 1024
```

Write in its place:

```text
MAX_TOKENS = 16000  # the thinking of the model counts toward this limit
```

### `src/eshopclaude/s03_agentic_loops/wrong_loop.py`: 2 changes

**Change 1.** Find:

```text
    MAX_TOKENS,
    MODEL,
```

Write in its place:

```text
    MAX_TOKENS,
```

**Change 2.** Find:

```text
from eshopclaude.s03_agentic_loops.tools import TOOLS
```

Write in its place:

```text
from eshopclaude.s03_agentic_loops.tools import TOOLS
from eshopclaude.settings import MODEL
```

### `src/eshopclaude/s03_agentic_loops/live_loop.py` (new file, exact content)

```python
"""One live run of our own loop, on the Messages API.

Start it with: python -m eshopclaude.s03_agentic_loops.live_loop
It needs an API key and the package anthropic, the Client SDK. It
calls the real model, so it costs a little money. It keeps the run in
live/s03-own-loop/: one JSON file and one text file.

The loop is the one of loop.py, unchanged: only create_message is the
real call now, and not the script of the tests.
"""

import json
import os
import platform
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

from eshopclaude.s03_agentic_loops.loop import (
    MAX_TOKENS,
    LoopLimitReached,
    LoopResult,
    run_support_loop,
)
from eshopclaude.s03_agentic_loops.tools import TOOLS
from eshopclaude.settings import MODEL

COMMAND = "python -m eshopclaude.s03_agentic_loops.live_loop"
QUESTION = (
    "Hi, I am Anna Keller, anna.keller@example.com. "
    "Where is my order 5001?"
)
ROOT = Path(__file__).resolve().parents[3]
FOLDER = ROOT / "live" / "s03-own-loop"
NAME = "order_question"
NO_KEY = (
    "ANTHROPIC_API_KEY is not set. Set it in this terminal first. "
    "See live/README.md."
)
NO_PACKAGE = (
    "The package anthropic is not installed. Install it first:\n"
    'python -m pip install -e ".[live]"'
)


def block_to_dict(block: Any) -> dict[str, Any]:
    """One block of a response as plain data."""
    if block.type == "text":
        return {"type": "text", "text": block.text}
    if block.type == "tool_use":
        return {
            "type": "tool_use",
            "id": block.id,
            "name": block.name,
            "input": dict(block.input),
        }
    return {"type": block.type, "content": "(not kept)"}


def response_to_dict(response: Any) -> dict[str, Any]:
    """One response as plain data: what the loop and a reader need."""
    return {
        "model": response.model,
        "stop_reason": response.stop_reason,
        "content": [block_to_dict(block) for block in response.content],
        "input_tokens": response.usage.input_tokens,
        "output_tokens": response.usage.output_tokens,
    }


def make_run(
    create_message: Callable[..., Any], sdk: str, date: str
) -> dict[str, Any]:
    """Run our own loop once, and keep what came back."""
    responses: list[Any] = []

    def create(**request: Any) -> Any:
        response = create_message(**request)
        responses.append(response)
        return response

    result: LoopResult = run_support_loop(create, QUESTION)
    return {
        "kind": "live run",
        "date": date,
        "command": COMMAND,
        "python": platform.python_version(),
        "sdk": sdk,
        "question": QUESTION,
        "request": {
            "model": MODEL,
            "max_tokens": MAX_TOKENS,
            "tools": [tool["name"] for tool in TOOLS],
        },
        "responses": [response_to_dict(response) for response in responses],
        "tool_results": [
            message["content"]
            for message in result.messages[1:]
            if message["role"] == "user"
        ],
        "stop_reason": result.response.stop_reason,
        "tool_turns": result.tool_turns,
        "completed": result.completed,
        "answer": result.answer,
    }


def run_to_text(run: dict[str, Any]) -> str:
    """The run for a reader, one line per event."""
    request = run["request"]
    lines = [
        f"Live run of {run['date']}, model {run['responses'][0]['model']}, "
        f"anthropic {run['sdk']}",
        f"Command: {run['command']}",
        f"Request: model={request['model']}, "
        f"max_tokens={request['max_tokens']}, tools={request['tools']}",
        f"User: {run['question']}",
    ]
    for number, response in enumerate(run["responses"], start=1):
        lines.append(
            f"Response {number}: stop_reason={response['stop_reason']}"
        )
        for block in response["content"]:
            if block["type"] == "text":
                lines.append(f"Assistant, text: {block['text']}")
            elif block["type"] == "tool_use":
                tool_input = json.dumps(block["input"])
                lines.append(
                    f"Assistant, tool call: {block['name']} {tool_input}"
                )
            else:
                lines.append(f"Assistant, {block['type']} (not kept)")
        if number <= len(run["tool_results"]):
            for block in run["tool_results"][number - 1]:
                kind = "error: " if block.get("is_error") else ""
                lines.append(f"Tool result: {kind}{block['content']}")
    tokens_in = sum(one["input_tokens"] for one in run["responses"])
    tokens_out = sum(one["output_tokens"] for one in run["responses"])
    lines.append(
        f"Result: stop_reason={run['stop_reason']}, "
        f"tool_turns={run['tool_turns']}, completed={run['completed']}"
    )
    lines.append(f"Tokens: input={tokens_in}, output={tokens_out}")
    return "\n".join(lines) + "\n"


def keep(run: dict[str, Any], folder: Path = FOLDER) -> str:
    """Write the two files of a run, and return its text."""
    text = run_to_text(run)
    folder.mkdir(parents=True, exist_ok=True)
    (folder / f"{NAME}.json").write_text(
        json.dumps(run, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    (folder / f"{NAME}.txt").write_text(text, encoding="utf-8")
    return text


def main() -> int:
    """Make the run and print it."""
    # a terminal that cannot show a sign of the answer prints "?"
    sys.stdout.reconfigure(errors="replace")  # type: ignore[union-attr]
    if not os.environ.get("ANTHROPIC_API_KEY"):
        print(NO_KEY)
        return 1
    try:
        import anthropic
    except ImportError:
        print(NO_PACKAGE)
        return 1
    client = anthropic.Anthropic()  # reads ANTHROPIC_API_KEY
    date = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    try:
        run = make_run(client.messages.create, anthropic.__version__, date)
    except (anthropic.APIError, LoopLimitReached) as error:
        print(f"The run failed, and nothing was kept. {error}")
        return 1
    print(keep(run))
    print("Kept: live/s03-own-loop/ (1 run)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
```

### `tests/s03_agentic_loops/test_live_loop.py` (new file, exact content)

```python
"""Tests of the live run of our own loop, with the model as a script.

No test here calls a model, and none needs the package anthropic.
"""

import json
import runpy
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

from eshopclaude import settings
from eshopclaude.s03_agentic_loops import live_loop
from eshopclaude.s03_agentic_loops.loop import MAX_TOKENS, run_support_loop
from eshopclaude.scripted_model import ScriptedModel

ROOT = Path(__file__).resolve().parents[2]
PREPARED = Path(__file__).parent / "prepared" / "where_is_my_order.json"
SETTINGS = ROOT / "src" / "eshopclaude" / "settings.py"
DATE = "2026-01-01T00:00:00Z"


@pytest.fixture
def scripted_run():
    """The run of live_loop.py, with prepared responses."""
    model = ScriptedModel.load(PREPARED)
    return live_loop.make_run(model.create, "0.0.0", DATE), model


def test_the_run_uses_our_own_loop_and_the_model_of_the_settings(
    scripted_run,
):
    run, model = scripted_run
    assert len(model.requests) == 3
    for request in model.requests:
        assert request["model"] == settings.MODEL
        assert request["max_tokens"] == MAX_TOKENS
    assert run["tool_turns"] == 2 and run["completed"]
    reasons = [one["stop_reason"] for one in run["responses"]]
    assert reasons == ["tool_use", "tool_use", "end_turn"]


def test_the_text_of_a_run_has_one_line_for_each_event(scripted_run):
    run, _ = scripted_run
    text = live_loop.run_to_text(run)
    lines = text.splitlines()
    starts = [
        "Live run of ", "Command: ", "Request: model=", "User: ",
        "Response 1: stop_reason=tool_use",
    ]
    for line, start in zip(lines, starts):
        assert line.startswith(start)
    assert text.count("Assistant, tool call: ") == 2
    assert text.count("Tool result: ") == 2
    assert lines[-2] == (
        "Result: stop_reason=end_turn, tool_turns=2, completed=True"
    )
    assert lines[-1].startswith("Tokens: input=")


def test_a_run_is_kept_in_two_files(scripted_run, tmp_path):
    run, _ = scripted_run
    text = live_loop.keep(run, tmp_path)
    assert (tmp_path / "order_question.txt").read_text("utf-8") == text
    kept = json.loads((tmp_path / "order_question.json").read_text("utf-8"))
    assert kept == run


def test_a_thinking_block_goes_back_unchanged():
    """The API needs the thinking blocks back as they came."""
    thinking = SimpleNamespace(type="thinking", thinking="", signature="abc")
    call = SimpleNamespace(
        type="tool_use", id="toolu_1", name="lookup_order",
        input={"order_id": 5001},
    )
    end = SimpleNamespace(type="text", text="Your order was shipped.")
    answers = [
        SimpleNamespace(stop_reason="tool_use", content=[thinking, call]),
        SimpleNamespace(stop_reason="end_turn", content=[end]),
    ]
    requests = []

    def create_message(**request):
        requests.append(list(request["messages"]))
        return answers[len(requests) - 1]

    result = run_support_loop(create_message, "Where is my order 5001?")
    assert result.answer == "Your order was shipped."
    assert requests[1][1]["content"] == [thinking, call]
    assert live_loop.block_to_dict(thinking) == {
        "type": "thinking", "content": "(not kept)",
    }


def test_without_a_key_the_run_stops(monkeypatch, capsys):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    assert live_loop.main() == 1
    assert "ANTHROPIC_API_KEY is not set" in capsys.readouterr().out


def test_without_the_package_the_run_says_what_to_install(
    monkeypatch, capsys
):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "not-a-key")
    monkeypatch.setitem(sys.modules, "anthropic", None)
    assert live_loop.main() == 1
    assert '".[live]"' in capsys.readouterr().out


@pytest.mark.parametrize(
    ("value", "model"),
    [
        (None, settings.DEFAULT_MODEL),
        ("", settings.DEFAULT_MODEL),
        ("claude-sonnet-5-6", "claude-sonnet-5-6"),
    ],
)
def test_one_variable_sets_the_model(value, model, monkeypatch):
    if value is None:
        monkeypatch.delenv("ANTHROPIC_MODEL", raising=False)
    else:
        monkeypatch.setenv("ANTHROPIC_MODEL", value)
    assert runpy.run_path(str(SETTINGS))["MODEL"] == model


def test_only_the_settings_file_names_a_model():
    named = [
        path.relative_to(ROOT).as_posix()
        for path in (ROOT / "src").rglob("*.py")
        if '"claude-opus-' in path.read_text(encoding="utf-8")
        or '"claude-sonnet-' in path.read_text(encoding="utf-8")
        or '"claude-haiku-' in path.read_text(encoding="utf-8")
    ]
    assert named == ["src/eshopclaude/settings.py"]
```

### `src/eshopclaude/s03_agentic_loops/README.md`: 2 changes

**Change 1.** Find:

```text
- `loop.py`: the loop. It goes on while `stop_reason` is `tool_use`. Any other stop reason ends it, and only `end_turn` counts as a completed answer. After every tool turn it adds two messages to the history: the content of the assistant, and one `tool_result` block for each `tool_use` block. A tool that fails gets its `tool_result` too, with `is_error`: it does not end the loop.
```

Write in its place:

```text
- `loop.py`: the loop. It goes on while `stop_reason` is `tool_use`. Any other stop reason ends it, and only `end_turn` counts as a completed answer. After every tool turn it adds two messages to the history: the content of the assistant, and one `tool_result` block for each `tool_use` block. A tool that fails gets its `tool_result` too, with `is_error`: it does not end the loop. The content goes back unchanged for a reason: today's models can also send thinking blocks, and the API needs them back as they came, together with the tool results.
```

**Change 2.** Find:

````text
The responses in the demo are prepared responses. They show how the code works, not what a model answers.
````

Write in its place:

````text
The responses in the demo are prepared responses. They show how the code works, not what a model answers.

## Your own loop with a real model (optional)

`run_support_loop` gets the function that calls the model as an argument. In the tests and in the demo this function is a script. `live_loop.py` gives it the real call, `client.messages.create` of the package `anthropic`, the Client SDK. Nothing in the loop changes.

This part is on `main`, and not at the tags of Section 3. It needs an API key, and it costs a few cents. Set the key first, as `live/README.md` says. Then:

```text
git checkout main
python -m pip install -e ".[live]"
python -m eshopclaude.s03_agentic_loops.live_loop
```

You should see one line for each response with its stop reason, the tool calls and their results, and at the end `Result: stop_reason=end_turn` and `Kept: live/s03-own-loop/ (1 run)`. If you write your own version of `run_support_loop` first (step 2 of lab 1), this command runs your loop.
````

### `live/README.md`: 2 changes

**Change 1.** Find:

```text
| --- | --- | --- |
```

Write in its place:

```text
| --- | --- | --- |
| `s03-own-loop/` | Section 3: our own loop on the Messages API. It is on `main` only | `python -m eshopclaude.s03_agentic_loops.live_loop` |
```

**Change 2.** Find:

````text
```

Never write the key into a file of the repository. A new run writes over the kept files of its folder: use `git diff` to compare, and `git checkout live/` to get the kept runs back.
````

Write in its place:

````text
```

The run of our own loop needs one more package. Install it once: `python -m pip install -e ".[live]"`.

**To use another model,** set `ANTHROPIC_MODEL` in the same terminal, with the full name of the model, for example `claude-sonnet-5-6`. Claude Code and the Agent SDK read this variable, and so does our own loop: its default stands in `src/eshopclaude/settings.py`. A short name such as `opus` is an alias of Claude Code, so do not use it for our own loop.

Never write the key into a file of the repository. A new run writes over the kept files of its folder: use `git diff` to compare, and `git checkout live/` to get the kept runs back.
````

### `prompts/README.md`: 1 change

**Change 1.** Find:

```text
| `21_main-exercises.md` | none | On `main`: the five coding exercises leave the decision to the student, and every message of a failed test fits its fault |
```

Write in its place:

```text
| `21_main-exercises.md` | none | On `main`: the five coding exercises leave the decision to the student, and every message of a failed test fits its fault |
| `22_main-own-loop.md` | none | On `main`: one file names the model, and one kept live run of our own loop on the Messages API |
```

## Step 3: check

```text
git diff --shortstat
python -m pytest tests/s03_agentic_loops -q
python -m pytest -q
```

The first command must print `6 files changed, 26 insertions(+), 5 deletions(-)`. The second one ends with `31 passed`, and the third one with `752 passed`.

Do not commit yet. Stop here, and tell me the last lines of the three commands, and: "Phase A is done. Make the live run now, then tell me to do phase B."

# Phase B: the kept run

The live run is made: the two files in `live/s03-own-loop/` are its output, as it came. Never change them.

## Step 4: the README and the test of the kept run

### `src/eshopclaude/s03_agentic_loops/README.md`: 1 change

**Change 1.** Find:

````text
## The same task with the Claude Agent SDK
````

Write in its place:

````text
Our kept run is in `live/s03-own-loop/`: `order_question.txt` for a reader, and `order_question.json` with every block.

What the kept run shows, as it came:

- Three responses: two with `stop_reason=tool_use`, then one with `stop_reason=end_turn`, after 2 tool turns. The loop read only the stop reason, as in the tests.
- The model called `get_customer` first and then `lookup_order`. The system prompt asks for this order, and nothing in the loop forces it.
- The input grows with each call: 755, 868 and 1,151 tokens. Each request holds the whole history.
- The answer gives the prices without a currency, because no tool result names one. In the kept run of the SDK agent (the next part) the model guessed euro. Each one is a single run, and it proves nothing about the next one.
- No response of this run held a thinking block. Another run can hold one, and the loop sends it back unchanged.

## The same task with the Claude Agent SDK
````


### `tests/s03_agentic_loops/test_kept_own_loop.py` (new file, exact content)

```python
"""Tests of the kept live run of our own loop.

They check what the loop guarantees, and not what the model wrote.
"""

import json
from pathlib import Path

import pytest

from eshopclaude.s03_agentic_loops import live_loop

FOLDER = Path(__file__).resolve().parents[2] / "live" / "s03-own-loop"


@pytest.fixture(scope="module")
def run():
    path = FOLDER / "order_question.json"
    return json.loads(path.read_text(encoding="utf-8"))


def test_the_kept_text_is_the_text_of_the_kept_run(run):
    kept = (FOLDER / "order_question.txt").read_text(encoding="utf-8")
    assert kept == live_loop.run_to_text(run)
    assert run["kind"] == "live run"
    assert run["command"] == live_loop.COMMAND
    assert run["question"] == live_loop.QUESTION


def test_only_the_stop_reason_ended_the_kept_run(run):
    reasons = [one["stop_reason"] for one in run["responses"]]
    assert set(reasons[:-1]) == {"tool_use"}
    assert reasons[-1] == run["stop_reason"] == "end_turn"
    assert run["completed"] is True
    assert run["tool_turns"] == len(reasons) - 1


def test_every_tool_call_got_its_result_in_order(run):
    for response, results in zip(run["responses"], run["tool_results"]):
        calls = [
            block["id"] for block in response["content"]
            if block["type"] == "tool_use"
        ]
        assert calls
        assert [one["tool_use_id"] for one in results] == calls
    assert len(run["tool_results"]) == run["tool_turns"]


def test_the_kept_files_hold_no_key_and_no_path(run):
    for ending in ("json", "txt"):
        path = FOLDER / f"order_question.{ending}"
        text = path.read_text(encoding="utf-8")
        for private in ("sk-ant", "Users\\", "/home/", "/Users/"):
            assert private not in text
        assert "signature" not in text
```

## Step 5: check

```text
git diff --shortstat
python -m pytest tests/s03_agentic_loops -q
python -m compileall -q src
python -m pytest -q
```

The first command must print `6 files changed, 36 insertions(+), 5 deletions(-)`. The second one ends with `35 passed`, the third one prints nothing, and the last one ends with `756 passed`. If a test of the kept run fails, do not change the kept files: stop, and tell me which test.

## Step 6: commit

```text
git add -A
git reset -q -- prompts/23_main-readme-and-labs.md
git status --short
git commit -m "One place for the model, and our own loop on the real API: settings.py, live_loop.py with one kept live run, and Python 3.11"
```

Before the commit, `git status --short` lists the files of this prompt, the two kept files and `prompts/22_main-own-loop.md`. Set no tag. Do not push.

## Step 7: report

Tell me, in a few lines: the last line of the test run, the output of `git log --oneline -3` and of `git status --short`, and anything that did not go as this prompt says.

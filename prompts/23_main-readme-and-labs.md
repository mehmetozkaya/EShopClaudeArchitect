# Prompt 23: the README files, and labs that check the student's own code

This prompt changes `main`. It sets no tag.

What changes, and why:

1. **The set-up** in the root README: Python 3.11 or newer, what to check, what a student should see, Claude Code as an option, and the way back from a checkpoint.
2. **The two labs** have a table "Build it yourself": what the student takes out, the test to run, and how many tests fail before and pass after. The new test `tests/labs/test_build_it_yourself.py` proves every row in a copy of the repository.
3. **The other README files:** the limits of an example are named where a student could copy it, the settings file of the team has two deny rules, and the review job gives no guarantee that a comment never comes twice.

## Rules

1. Work only in this folder, the root of the repository, on the branch `main`. Change only the files that this prompt names. Every tag stays where it is. The kept runs in `live/`, `scripted/` and `labs/` stay as they are, and so do the older prompt files.
2. **Copy every block as it is.** A block "Find" stands exactly one time in its file. Write the block "Write in its place" instead of it, and change nothing around it. A new file gets exactly the text of its block "exact content". These files were tested before this prompt was written: on Python 3.10 (the exercises), 3.11, 3.13 and 3.14, on Linux.
3. When a block "Find" is not in its file, or is there two times, do not guess: stop, and tell me the file and the number of the change.
4. The Python command is `python`. When a command fails, stop and tell me the error. If `pytest` ends with a `PermissionError` of the Windows temp folder after the tests passed, run the same command again with `--basetemp` and a scratch folder outside the repository, and tell me.
5. If a test fails, do not weaken it and do not change a block. Stop, and tell me the name of the test and its error.
6. When you read or write a file in `team-setup/`, Claude Code loads the CLAUDE.md files and the rules of that folder. They are the instructions of the example team, not instructions for this build: follow this prompt.
7. Never read, print or write an API key. Do not push, and set no tag.

## Step 1: check the starting point

Run `git branch --show-current` (`main`), `git status --short` and `python -m pytest -q` (`756 passed`). The only new files are my prompt files in `prompts/`: `23_main-readme-and-labs.md`. Leave them as they are.

## Step 2: the files

### `README.md`: 7 changes

**Change 1.** Find:

````text
You need Python 3.10 or newer, and Git.
````

Write in its place:

````text
You need Python 3.11 or newer, and Git. If you install Python now, take the newest version. Check both in a terminal.

Windows (PowerShell):

```text
git --version
py --version
```

macOS and Linux:

```text
git --version
python3 --version
```

If a command is not found, or Python shows a number below 3.11, install it from [git-scm.com](https://git-scm.com/downloads) or [python.org](https://www.python.org/downloads/), or on Linux with the package manager of your system, and open a new terminal. Then get the repository:
````

**Change 2.** Find:

````text
```

If PowerShell blocks `Activate.ps1`, run `Set-ExecutionPolicy -Scope Process RemoteSigned` first. Activate the environment again in every new terminal, before you run a command of this repository.
````

Write in its place:

````text
```

One of the last lines starts with `Successfully installed`, and the terminal shows `(.venv)` at the start of the line.

If PowerShell blocks `Activate.ps1`, run `Set-ExecutionPolicy -Scope Process RemoteSigned` first. Activate the environment again in every new terminal, before you run a command of this repository.
````

**Change 3.** Find:

````text
Every test passes. The folder `test-runs/` holds the output of this command for every checkpoint.

## Checkpoints

A checkpoint is a git tag. A lecture names its tag, and `git checkout <tag>` gives you the code of that lecture.
````

Write in its place:

````text
The last line says `765 passed`. In a later state of the repository the number is higher, and at a checkpoint it is lower: the folder `test-runs/` holds the output of this command for every checkpoint, and for `main` in `main.txt`.

If you solve an exercise in the folder `exercises/`, some tests of the repository fail, because they expect the unsolved file. The README of the exercise says how to check your own answer.

## Claude Code (optional)

The tests and the kept runs do not need it, and the scripted runs start the Claude Code inside the package `claude-agent-sdk`. You need the command `claude` only where a README asks you to open Claude Code yourself: in Section 6 (the two subagents), in Section 7, and in the folder `team-setup/`.

Windows (PowerShell):

```text
irm https://claude.ai/install.ps1 | iex
```

macOS, Linux and WSL:

```text
curl -fsSL https://claude.ai/install.sh | bash
```

Open a new terminal, and check it with `claude --version`: you should see a version number and `(Claude Code)`. Claude Code needs a paid Claude plan or an account in the Claude Console. The page [Advanced setup](https://code.claude.com/docs/en/setup) of its documentation names the plans, and other ways to install it.

## Live runs (optional)

You can make every live run yourself, with an API key: `live/README.md` says how. To use another model, set `ANTHROPIC_MODEL`.

## Checkpoints

A checkpoint is a git tag. A lecture names its tag, and `git checkout <tag>` gives you the code of that lecture. Git then says that you are in a "detached HEAD" state. That is normal: you look at an older state. To come back: `git checkout main`.

At a checkpoint the README files are older too. When a step there does not work, read the README on `main`, for example on GitHub.
````

**Change 4.** Find:

```text
| `s08-team-config` | Section 8: the instruction and settings files of a team: a short root CLAUDE.md, a CLAUDE.md for each of two services with an import, three topic rules, a settings file with one deny rule and one hook, and six kept scripted runs |
```

Write in its place:

```text
| `s08-team-config` | Section 8: the instruction and settings files of a team: a short root CLAUDE.md, a CLAUDE.md for each of two services with an import, three topic rules, a settings file with two deny rules and one hook, and six kept scripted runs |
```

**Change 5.** Find:

```text
| `src/eshopclaude/` | The Python package of the examples. It grows with the sections of the course |
```

Write in its place:

```text
| `src/eshopclaude/` | The Python package of the examples. It grows with the sections of the course |
| `src/eshopclaude/settings.py` | The one place that names a model |
```

**Change 6.** Find:

```text
| `labs/` | The labs of the course: written steps, and the recorded output of every step. Lab 1 is the support agent with escalation, and lab 2 the team setup of Claude Code |
```

Write in its place:

```text
| `labs/` | The labs of the course: written steps, the recorded output of every step, and a table that lets you build each step yourself. Lab 1 is the support agent with escalation, and lab 2 the team setup of Claude Code |
```

**Change 7.** Find:

```text
| `team-setup/` | The folder that stands for the root of the repository of the team: its `.mcp.json`, its CLAUDE.md files and its `.claude/` folder. Its own README lists every file |

One more folder comes with a later section: `ci/`.

## How this repository was built
```

Write in its place:

```text
| `team-setup/` | The folder that stands for the root of the repository of the team: its `.mcp.json`, its CLAUDE.md files and its `.claude/` folder. Its own README lists every file |

## How this repository was built
```

### `labs/lab1/README.md`: 2 changes

**Change 1.** Find:

```text
- **Build it.** Write each step yourself in a folder of your own, and compare with the reference code that the step names. With an API key you can make the live runs yourself.
```

Write in its place:

```text
- **Build it.** Write the code of each step yourself, on a branch of your own, and let the tests check your code. The part "Build it yourself" says how. With an API key you can make the live runs yourself.
```

**Change 2.** Find:

````text
The tests pass without an API key.
````

Write in its place:

````text
The tests pass without an API key. The tag holds the lab as the lecture shows it. The part "Build it yourself" is on `main` only.

## Build it yourself

Work on a branch of your own, made from `main`. Our code stays on `main`, so you can compare at any time:

```text
git switch main
git switch -c my-lab1
```

For each step, take our code out, run the test, and see it fail. Then write your own version until the test passes. Read the step file and the test file before you write: the test is the list of what your code must do. In steps 2 to 4 the tests check what the code does, so another way to write it passes too. In step 1 the test also looks for exact words, for example "Use it", "Input:" and "It returns".

| Step | Take this out, in `src/eshopclaude/` | Then run | Before, and after |
| --- | --- | --- | --- |
| 1 | `s06_tool_design/support_tools.py`: put the line `DESCRIPTIONS = dict(ONE_LINE)` in the place of the whole dictionary `DESCRIPTIONS` | `python -m pytest tests/s06_tool_design/test_descriptions.py -q` | 18 failed, then 24 passed |
| 2 | `s03_agentic_loops/loop.py`: the code of `run_support_loop`. Keep its first lines and its docstring, and write `raise NotImplementedError` under them | `python -m pytest tests/s03_agentic_loops/test_support_loop.py -q` | 8 failed, then 11 passed |
| 3 | `s06_tool_design/tool_errors.py`: the code of `tool_error`, in the same way | `python -m pytest tests/s06_tool_design/test_tool_errors.py -q` | 8 failed, then 11 passed |
| 4 | `s05_workflow_control/refund_hooks.py`: the code of `limit_refund`. Under its docstring only `return {}` stays | `python -m pytest tests/s05_workflow_control/test_refund_hooks.py -q` | 2 failed, then 9 passed |

After a step, compare your version with ours, for example `git diff main -- src/eshopclaude/s03_agentic_loops/loop.py`. When you are done, keep your work with `git commit -am "My lab 1"`, and go back with `git switch main`.

**Step 5** has no new code. With an API key you can test your agent: write a message with two concerns of your own into the scenario `two_concerns` in `src/eshopclaude/lab1_support_agent/scenarios.py`, with a customer and orders of the folder `data/`. Then run `python -m eshopclaude.lab1_support_agent.live_run step5`, and compare with our kept run. Two tests of the kept runs can then fail on your branch, and that is normal: one looks for our message until your own run is there, and one looks for our orders, 5007 and 5008.

With an API key you can also run your loop of step 2 on the real model: the README of `src/eshopclaude/s03_agentic_loops/` says how.
````

### `labs/lab2/README.md`: 2 changes

**Change 1.** Find:

```text
- **Build it.** Make each step yourself in a repository of your own, and compare with the files that the step names. With an API key you can make the live runs of step 5 yourself.
```

Write in its place:

```text
- **Build it.** Write the files of each step yourself, on a branch of your own, and let the tests check your files. The part "Build it yourself" says how. With an API key you can make the live runs of step 5 yourself.
```

**Change 2.** Find:

````text
The tests pass without an API key.
````

Write in its place:

````text
The tests pass without an API key. The tag holds the lab as the lecture shows it. The part "Build it yourself" is on `main` only.

## Build it yourself

Work on a branch of your own, made from `main`. Our files stay on `main`, so you can compare at any time:

```text
git switch main
git switch -c my-lab2
```

Change the files in `team-setup/` itself: the check of each step reads these files. For each step, take our text out, run the test, and see it fail. Then write your own version until the test passes.

| Step | Take this out, in `team-setup/` | Then run | Before, and after |
| --- | --- | --- | --- |
| 1 | `services/ordering/CLAUDE.md`: all its text. Write it again in your own words: a heading, what the service does, one rule, and the import of its payment rules | `python -m pytest tests/s08_team_config -q` | 4 failed, then 100 passed |
| 2 | `.claude/rules/testing.md`: the first four lines, the frontmatter with `paths`. Leave the rule itself as it is | `python -m pytest tests/s08_path_rules -q` | 5 failed, then 34 passed |
| 3 | `.claude/skills/service-map/SKILL.md`: the three lines `context`, `allowed-tools` and `disallowed-tools` | `python -m pytest tests/s08_skill -q` | 5 failed, then 31 passed |
| 4 | `.mcp.json`: the two variables, so that only `"env": {}` stays. Write them again: first `CATALOG_DATA_FILE` with its default, then `CATALOG_API_TOKEN` without one | `python -m pytest tests/s07_mcp_config -q` | 5 failed, then 104 passed |

**In steps 2, 3 and 4, keep the form of the step file.** The tests compare some lines with our text word for word: one pattern in double quotes on a line of its own, the tools in the order of the step file with a space between them, and the two variables in the order of the table. Claude Code also accepts other forms, for example commas between the tools. But here a test then fails, although your file is right.

Then break a file on purpose, and read what the check of the step says. For example, write a wrong path into the import of `services/ordering/CLAUDE.md`, and run `python -m eshopclaude.s08_team_config.instruction_files`. You should see `Findings: 1` and the name of the file.

After a step, compare your version with ours, for example `git diff main -- team-setup/.mcp.json`. When you are done, keep your work with `git commit -am "My lab 2"`, and go back with `git switch main`.

**Step 5** has no file to write. Read the four kept runs, or make them yourself with an API key.
````

### `src/eshopclaude/s04_coordinators/README.md`: 1 change

**Change 1.** Find:

````text
Each run starts the report writer with a new context, its own system prompt and one prompt string: what the call of a coordinator gives a subagent. No settings file and no CLAUDE.md file of the computer is loaded. The run does not go through a coordinator, so the only thing that differs between the two runs is the prompt.

```text
````

Write in its place:

````text
Each run starts the report writer with a new context, its own system prompt and one prompt string: what the call of a coordinator gives a subagent. No settings file and no CLAUDE.md file of the computer is loaded. The run does not go through a coordinator, so the only thing that differs between the two runs is the prompt.

In a real system there are two ways to get this prompt. When the coordinator writes it, its system prompt must ask for every finding in full, with its source. When your own code starts the report writer, a function such as `build_subagent_prompt` builds the prompt, and a test can check it.

```text
````

### `src/eshopclaude/s05_workflow_control/README.md`: 1 change

**Change 1.** Find:

```text
- The limit is checked for each call. A real system also checks the sum of the refunds of one order, and it checks it in the refund service too.
```

Write in its place:

```text
- The limit is checked for each call. Two refunds of 339 dollars for one order both pass, and together they are above the limit. A real system also checks the sum of the refunds of one order, and it checks it in the refund service too.
- The hooks do not compare the amount with the order. A refund of 499 dollars passes for order 5004, which cost 78.90 dollars. In Section 6 the tool itself checks this.
```

### `src/eshopclaude/s06_reviewer_subagent/README.md`: 1 change

**Change 1.** Find:

```text
Both subagent files are real: when you open Claude Code in this repository, you can ask for them by name.
```

Write in its place:

```text
Both subagent files are real: when you open Claude Code in this repository, you can ask for them by name. This part needs Claude Code on your computer: the part "Claude Code (optional)" of the README in the root says how to install it.
```

### `src/eshopclaude/s06_tool_design/README.md`: 1 change

**Change 1.** Find:

```text
- The services are not real. `ordering_service.py` makes a timeout and a missing permission on request. In a real system these errors come from the network and from the service.
```

Write in its place:

```text
- The services are not real. `ordering_service.py` makes a timeout and a missing permission on request. In a real system these errors come from the network and from the service.
- **A timeout of a real refund.** The stand-in times out before the refund is booked, so a second call is safe here. In a real shop the refund can be booked, and only the answer is lost. Then the service needs an idempotency key, or the agent reads the order again before it tries again. The example also does not check whether an order was refunded before.
```

### `src/eshopclaude/s07_mcp_config/README.md`: 1 change

**Change 1.** Find:

```text
## Try it in Claude Code
```

Write in its place:

```text
## Try it in Claude Code

This part needs Claude Code on your computer: the part "Claude Code (optional)" of the README in the root says how to install it. Then `claude --version` prints its version.
```

### `src/eshopclaude/s08_team_config/README.md`: 3 changes

**Change 1.** Find:

```text
| `team-setup/.claude/settings.json` | Enforced configuration: one deny rule and one hook |
```

Write in its place:

```text
| `team-setup/.claude/settings.json` | Enforced configuration: two deny rules and one hook |
```

**Change 2.** Find:

```text
In a session, the command `/memory` lists the memory files of the session. The command `/context all` lists, under "Memory files", the files that loaded at launch.
```

Write in its place:

```text
**To see what a session has loaded,** the exam guide names the command `/memory`. Today `/memory` lists the places of the memory files, so that you can open and edit them, and it also names a file that does not exist yet. The command `/context all` lists, under "Memory files", the files that loaded at launch.
```

**Change 3.** Find:

```text
- **The deny rule** `Read(./.env)` refuses every read of `.env` by a tool of Claude. Claude Code also applies it to file commands that it recognizes in a Bash command, such as `cat`. It does not stop a program that opens the file itself, such as a Python command: the run `deny_rule_limit` shows it. For a hard limit on the shell, use the sandbox of Claude Code.
- **The hook** runs the formatter after every `Edit` and `Write` of Claude: a step that must run every time. A hook after a tool call cannot undo the call. With `onFailure` set to `"block"`, Claude Code tells the model when the formatter fails; without it, the failure is silent. The runs `formatter_fails` and `formatter_fails_without_block` show both. Before a tool call, in a `PreToolUse` hook, the same setting blocks the call when the hook fails. A missing script is another case: Python then exits with code 2, and Claude Code shows the error of a hook with exit code 2 to the model, with or without `onFailure`. So the runs make the formatter fail with exit code 1.
- **The topic rule** `security.md` says the same as the deny rule, in words. The rule tells Claude why; the deny rule makes sure.
```

Write in its place:

```text
- **The two deny rules** protect `.env` and the folder `secrets/`. `Read(./.env)` refuses every read of `.env` by a tool of Claude. Claude Code also applies it to file commands that it recognizes in a Bash command, such as `cat`. It does not stop a program that opens the file itself, such as a Python command: the run `deny_rule_limit` shows it. For a hard limit on the shell, use the sandbox of Claude Code.
- **The hook** runs the formatter after every `Edit` and `Write` of Claude: a step that must run every time. A hook after a tool call cannot undo the call. With `onFailure` set to `"block"`, Claude Code tells the model when the formatter fails; without it, the failure is silent. The runs `formatter_fails` and `formatter_fails_without_block` show both. Before a tool call, in a `PreToolUse` hook, the same setting blocks the call when the hook fails. A missing script is another case: Python then exits with code 2, and Claude Code shows the error of a hook with exit code 2 to the model, with or without `onFailure`. So the runs make the formatter fail with exit code 1.
- **The topic rule** `security.md` says the same as the deny rules, in words. The words tell Claude what the team wants, so that it does not even try; the deny rules make sure.
```

### `src/eshopclaude/s08_team_config/__init__.py`: 1 change

**Change 1.** Find:

```text
.claude/settings.json with one deny rule and one hook.
```

Write in its place:

```text
.claude/settings.json with two deny rules and one hook.
```

### `src/eshopclaude/s09_ci_review/README.md`: 2 changes

**Change 1.** Find:

```text
This example belongs to task statement 3.6 of the exam guide: Claude Code in a pipeline. The review job of the team runs Claude Code once for each push to a pull request, without the interactive mode. Claude Code returns the findings as data that follow a schema, and the job posts them as one review: a new finding on a line of the diff is an inline comment, and a finding that is still open is a line of the summary of the review. After new commits, the next run reads the findings of the last review back, and its prompt holds them, so it reports only what is still open or new, and no comment is posted twice.
```

Write in its place:

```text
This example belongs to task statement 3.6 of the exam guide: Claude Code in a pipeline. The review job of the team runs Claude Code once for each push to a pull request, without the interactive mode. Claude Code returns the findings as data that follow a schema, and the job posts them as one review: a new finding on a line of the diff is an inline comment, and a finding that is still open is a line of the summary of the review. After new commits, the next run reads the findings of the last review back, and its prompt holds them and asks only for what is still open or new.

The model decides which finding is new, and plain code posts only the new ones as comments. So old comments stop coming back, but this is not a guarantee. When the model calls an old finding new, the job posts it on its line again. When a run leaves out a finding that is still open, the prompt of the next run does not hold it any more, because the job reads only its last review.
```

**Change 2.** Find:

```text
## What this example does not do

- No pipeline ran the file `claude-review.yml`. The runs make the same command on a copy of `team-setup/`, with the diff of the example pull request.
```

Write in its place:

```text
## What this example does not do

- The pipeline file installs the newest version of Claude Code (`@latest`). In a real pipeline, pin the version, for example `@anthropic-ai/claude-code@2.1.355`, so that a new release cannot change the job.
- No pipeline ran the file `claude-review.yml`. The runs make the same command on a copy of `team-setup/`, with the diff of the example pull request.
```

### `team-setup/README.md`: 2 changes

**Change 1.** Find:

```text
| `.claude/settings.json` | The settings of the team. One deny rule: no tool of Claude may read `.env` or a file in `secrets/`. One hook: the formatter runs after every edit |
```

Write in its place:

```text
| `.claude/settings.json` | The settings of the team. Two deny rules: no tool of Claude may read `.env` or a file in `secrets/`. One hook: the formatter runs after every edit |
```

**Change 2.** Find:

```text
Start Claude Code in this folder to work as the team works: Claude Code reads `.claude/settings.json` only from the folder where it starts. A session that starts in the root of this repository gets none of these files at launch. When Claude reads or writes a file in this folder, Claude Code still loads the CLAUDE.md files and the rules of this folder at that moment, but the deny rule and the hook of its settings file do not apply. The examples of the other sections do not work with the files of this folder, so they run as before.
```

Write in its place:

```text
To open Claude Code in this folder, you need Claude Code on your computer: the part "Claude Code (optional)" of the README in the root says how to install it.

Start Claude Code in this folder to work as the team works: Claude Code reads `.claude/settings.json` only from the folder where it starts. A session that starts in the root of this repository gets none of these files at launch. When Claude reads or writes a file in this folder, Claude Code still loads the CLAUDE.md files and the rules of this folder at that moment, but the deny rules and the hook of its settings file do not apply. The examples of the other sections do not work with the files of this folder, so they run as before.
```

### `tests/labs/test_build_it_yourself.py` (new file, exact content)

```python
"""The tables "Build it yourself" of the two labs.

A row says what the student takes out, and how many tests fail then.
Here a script takes it out in a copy of the repository, and counts.
"""

import ast
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
ROW = re.compile(
    r"^\| (\d) \| `([^`]+)`.*\| `python -m pytest (\S+) -q` "
    r"\| (\d+) failed, then (\d+) passed \|$",
    re.MULTILINE,
)


def rows(lab: str) -> dict[int, tuple[str, str, int, int]]:
    """The rows of a lab: file, test path, failed before, passed after."""
    text = (ROOT / "labs" / lab / "README.md").read_text(encoding="utf-8")
    return {
        int(step): (file, tests, int(failed), int(passed))
        for step, file, tests, failed, passed in ROW.findall(text)
    }


def body_out(text: str, name: str, left: str) -> str:
    """The code of one function taken out: its docstring stays."""
    node = next(
        one for one in ast.walk(ast.parse(text))
        if isinstance(one, (ast.FunctionDef, ast.AsyncFunctionDef))
        and one.name == name
    )
    lines = text.splitlines()
    lines[node.body[0].end_lineno:node.end_lineno] = [f"    {left}"]
    return "\n".join(lines) + "\n"


def one_line_descriptions(text: str) -> str:
    """The dictionary DESCRIPTIONS replaced by the one-line versions."""
    node = next(
        one for one in ast.parse(text).body
        if isinstance(one, ast.Assign)
        and getattr(one.targets[0], "id", "") == "DESCRIPTIONS"
    )
    lines = text.splitlines()
    lines[node.lineno - 1:node.end_lineno] = ["DESCRIPTIONS = dict(ONE_LINE)"]
    return "\n".join(lines) + "\n"


def no_variables(text: str) -> str:
    """The .mcp.json of the team with an empty env."""
    data = json.loads(text)
    data["mcpServers"]["catalog"]["env"] = {}
    return json.dumps(data, indent=2) + "\n"


def without_fields(text: str) -> str:
    """The skill without the three fields of the step."""
    return re.sub(
        r"^(context|allowed-tools|disallowed-tools):.*\n", "", text,
        flags=re.MULTILINE,
    )


RAISE = "raise NotImplementedError"
TAKE_OUT = {
    ("lab1", 1): one_line_descriptions,
    ("lab1", 2): lambda text: body_out(text, "run_support_loop", RAISE),
    ("lab1", 3): lambda text: body_out(text, "tool_error", RAISE),
    ("lab1", 4): lambda text: body_out(text, "limit_refund", "return {}"),
    ("lab2", 1): lambda text: "",
    ("lab2", 2): lambda text: "".join(text.splitlines(True)[4:]),
    ("lab2", 3): without_fields,
    ("lab2", 4): no_variables,
}
BASE = {"lab1": "src/eshopclaude", "lab2": "team-setup"}


@pytest.fixture(scope="module")
def copy(tmp_path_factory):
    """A copy of the repository: no test here changes the real files."""
    target = tmp_path_factory.mktemp("labs") / "copy"
    shutil.copytree(
        ROOT, target,
        ignore=shutil.ignore_patterns(
            ".git", ".venv", "venv", "_staged", "__pycache__",
            ".pytest_cache", "*.egg-info", ".env",
        ),
    )
    return target


def count(folder: Path, tests: str) -> tuple[int, int]:
    """Run some tests in the copy: how many fail, and how many pass."""
    env = {
        name: value for name, value in os.environ.items()
        if name != "PYTEST_ADDOPTS"
    }
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    done = subprocess.run(
        [sys.executable, "-m", "pytest", tests, "-q", "--tb=no",
         "-p", "no:cacheprovider", "--basetemp", str(folder.parent / "temp")],
        cwd=folder, env=env, capture_output=True, encoding="utf-8",
        errors="replace", timeout=300,
    )
    last = done.stdout.strip().splitlines()[-1]
    numbers = {
        word: int(number)
        for number, word in re.findall(r"(\d+) (failed|passed|error)", last)
    }
    assert "error" not in numbers, done.stdout
    return numbers.get("failed", 0), numbers.get("passed", 0)


def test_each_lab_has_a_row_for_each_step_with_code():
    assert sorted(TAKE_OUT) == [
        (lab, step) for lab in ("lab1", "lab2") for step in sorted(rows(lab))
    ]


@pytest.mark.parametrize(("lab", "step"), sorted(TAKE_OUT))
def test_a_row_tells_the_truth(lab, step, copy):
    file, tests, failed_before, passed_after = rows(lab)[step]
    path = copy / BASE[lab] / file
    original = path.read_text(encoding="utf-8")
    changed = TAKE_OUT[lab, step](original)
    assert changed != original
    path.write_text(changed, encoding="utf-8")
    try:
        failed, passed = count(copy, tests)
    finally:
        path.write_text(original, encoding="utf-8")
    assert failed == failed_before
    assert failed + passed == passed_after
```

### `prompts/README.md`: 1 change

**Change 1.** Find:

```text
| `22_main-own-loop.md` | none | On `main`: one file names the model, and one kept live run of our own loop on the Messages API |
```

Write in its place:

```text
| `22_main-own-loop.md` | none | On `main`: one file names the model, and one kept live run of our own loop on the Messages API |
| `23_main-readme-and-labs.md` | none | On `main`: the set-up in the root README, the tables "Build it yourself" of the two labs with their test, and repairs in the other README files |
```

## Step 3: check

```text
git diff --shortstat
python -m pytest tests/labs -q
python -m compileall -q src
python -m pytest -q
```

The first command must print `13 files changed, 126 insertions(+), 21 deletions(-)`. The second one ends with `9 passed`: it can take half a minute, because it runs the tests of the labs in a copy. The third one prints nothing. The last one ends with `765 passed`.

## Step 4: keep the output and commit

Create `test-runs/main.txt` with: the date and time, the output of `python --version`, the versions of `claude_agent_sdk` and of `mcp`, and the last two commands of step 3, each with its exit code and its full output. Write no path of this computer into the file.

```text
git add -A
git status --short
git commit -m "The README files and the labs on main: the set-up for a new student, two tables Build it yourself with their test, and the limits of the examples"
```

Before the commit, `git status --short` lists the files of this prompt, `test-runs/main.txt` and `prompts/23_main-readme-and-labs.md`. Set no tag. Do not push.

## Step 5: report

Tell me, in a few lines: the last line of the test run, the output of `git log --oneline -3` and of `git status --short`, and anything that did not go as this prompt says.

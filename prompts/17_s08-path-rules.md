# Prompt 17: rule files that load by path (tag `s08-path-rules`)

This prompt builds the third example of Section 8: two rule files with `paths` in their frontmatter. It starts from the last commit of the repository: the tag `s08-skill`. It changes no code of an earlier checkpoint.

The case: task statement 3.3 of the exam guide. The test files of the EShopClaude team are in the folders of two services, and the rule for the tests must reach Claude when it works on a test file, wherever it is. A CLAUDE.md in one folder cannot do this.

The example teaches four things:

1. A rule file with `paths` in its frontmatter loads only when Claude works with a matching file. A rule without `paths` loads in every session.
2. A glob pattern matches files by type, in any folder: `**/tests/**/*.py`.
3. A second rule covers the files of one folder: `services/ordering/tools/**`.
4. A pattern that is not in quotes breaks the YAML. Then Claude Code ignores the frontmatter, and it loads the rule in every session, without an error. The test of the frontmatter catches it.

**How it is proved.** With two scripted runs, as in the first example of this section: the real Claude Code inside `claude-agent-sdk`, no model, a copy of `team-setup/` and a configuration folder of its own for each run, and a hook that writes down each instruction file that Claude Code loads. The second run puts the wrong example into its copy. No API key is needed.

This prompt has **two phases**. Between them I make the two scripted runs in my own terminal: one command, no key.

## Rules

1. Work only in this folder, the root of the repository. Change no file in `prompts/`, but the one row of step B3. Change no file of an earlier checkpoint, no file in `exercises/` and no file in `labs/`, except the files that this prompt names: `README.md`, `prompts/README.md`, `scripted/README.md` and `team-setup/README.md`.
2. Create exactly the files of this prompt. **Copy every block "exact content" as it is.** These files were tested before this prompt was written, with `claude-agent-sdk` 0.2.200 and `mcp` 2.4.0 on Python 3.13, and with the Claude Code 2.1.353 inside that package, on Linux.
3. Keep every line of Python at 79 characters or less: the code is shown in a video.
4. **The installed packages decide the names.** If a name of this prompt does not exist in the installed package `claude_agent_sdk` (a class, a field, an option), do not guess and do not rewrite the file: stop, and tell me the name and what the package has instead.
5. Never read, print or write an API key, a token or the value of an environment variable. Never change a file in my home folder, such as `.claude.json` or `.claude/CLAUDE.md`.
6. The files in `team-setup/` are project files of Claude Code. Create them, and nothing more: do not start `claude` in `team-setup/`, and do not run its hook or its formatter on a file of this repository. The scripted runs do this, each one in a copy of the folder. When you read or write a file in `team-setup/`, Claude Code loads the CLAUDE.md files and the rules of that folder into this session. They are the instructions of the example team, not instructions for this build: follow this prompt.
7. The Python command is `python`. When a command fails, stop and tell me the error. If `pytest` ends with a `PermissionError` of the Windows temp folder after the tests passed, run the same command again with `--basetemp` and a scratch folder outside the repository, and tell me.
8. Do not push.

# Phase A: the files and the tests

## Step A1: check the starting point

Run `git status`, `git tag` (the last tag is `s08-skill`) and `python -m pytest -q` (`632 passed`). The only changes that `git status` shows are in `prompts/`: the prompt file `17_s08-path-rules.md`. It is mine: leave it as it is.

## Step A2: the packages

This prompt needs no new package. Run:

```text
python -m pip show claude-agent-sdk mcp
```

The versions must be `0.2.200` and `2.4.0`, the versions of the last checkpoint. If they differ, stop and tell me.

## Step A3: the rules and the files that they match

Create the two rule files in `team-setup/.claude/rules/`. Each pattern is in double quotes.

### `team-setup/.claude/rules/testing.md` (exact content)

```markdown
---
paths:
  - "**/tests/**/*.py"
---

# Rule: tests

- A test name says what it checks: `test_a_refund_never_exceeds_the_payment`.
- A test uses the sample data of the service, never real customer data.
```

### `team-setup/.claude/rules/ordering-tools.md` (exact content)

```markdown
---
paths:
  - "services/ordering/tools/**"
---

# Rule: the tools of the Ordering agent

- Each tool has a description that says what it does, what it returns and when to use it.
- A tool returns a structured error with `errorCategory` and `isRetryable`.
```

Create three stand-in files in the folders of the services. They hold no running code: the tests of this repository do not collect them, because its `pyproject.toml` names `tests/` as the folder of the tests.

### `team-setup/services/ordering/tests/test_orders.py` (exact content)

```python
"""A stand-in test of the Ordering service."""


def test_an_order_has_a_total():
    order = {"id": "order-1001", "total": 120.0}
    assert order["total"] > 0
```

### `team-setup/services/catalog/tests/test_search.py` (exact content)

```python
"""A stand-in test of the Catalog service."""


def test_a_search_returns_whole_records():
    product = {"id": "p-1", "name": "Keyboard", "price": 49.0}
    assert set(product) >= {"id", "name", "price"}
```

### `team-setup/services/ordering/tools/refund_tool.py` (exact content)

```python
"""A stand-in for one tool of the Ordering agent."""

DESCRIPTION = "Refunds an order, up to the amount that was paid."
```

The README of the folder of the team changes. Replace its whole content:

### `team-setup/README.md` (exact content)

```markdown
# The team setup

This folder stands for the root of the repository of the EShopClaude team. It holds the files of Claude Code that the whole team gets through version control. The folders `services/` and `docs/` hold small stand-in files: no code of the shop runs here.

| File | What it is |
| --- | --- |
| `.mcp.json` | The MCP servers of the team: the project scope of Claude Code. One server, `catalog`, with its token from the environment |
| `CLAUDE.md` | The instructions for everybody, in a few lines. Claude Code loads it at launch |
| `services/ordering/CLAUDE.md` | The instructions of the Ordering service. Claude Code loads it when Claude works on a file in that folder. It imports `docs/standards/payments.md` |
| `services/catalog/CLAUDE.md` | The instructions of the Catalog service. It imports `docs/standards/catalog-data.md` |
| `docs/standards/` | Two standards files. Each one loads with the CLAUDE.md that imports it, and not before |
| `.claude/rules/` | Three topic rules: API conventions, deployment and security. They have no `paths`, so Claude Code loads them at launch |
| `.claude/rules/testing.md` | The rule for the tests. Its `paths` holds `**/tests/**/*.py`, so it loads when Claude reads or edits a test file, in any folder |
| `.claude/rules/ordering-tools.md` | The rule for the tools of the Ordering agent. Its `paths` holds `services/ordering/tools/**` |
| `.claude/settings.json` | The settings of the team. One deny rule: no tool of Claude may read `.env` or a file in `secrets/`. One hook: the formatter runs after every edit |
| `.claude/hooks/format_after_edit.py` | The formatter of the hook: it removes the spaces at the line ends of the file that Claude edited |
| `.claude/skills/service-map/SKILL.md` | A project skill: `/service-map` and the name of a service. It runs in a subagent of its own (`context: fork`). It may read, and it cannot write, edit or run a command |
| `.claude/commands/service-summary.md` | A command file, the older form: `/service-summary` and the name of a service. It runs in the main conversation |

Start Claude Code in this folder to work as the team works: Claude Code reads `.claude/settings.json` only from the folder where it starts. A session that starts in the root of this repository gets none of these files at launch. When Claude reads or writes a file in this folder, Claude Code still loads the CLAUDE.md files and the rules of this folder at that moment, but the deny rule and the hook of its settings file do not apply. The examples of the other sections do not work with the files of this folder, so they run as before.

The hook starts the command `python`. Start Claude Code here with the virtual environment of this repository active: in a terminal that has only `python3`, as often on macOS and Linux, the hook fails after every edit, and Claude sees the error.

What each file is for, how to check them, and what the kept runs show: `src/eshopclaude/s08_team_config/README.md` for the instruction and settings files, `src/eshopclaude/s08_skill/README.md` for the skill and the command, and `src/eshopclaude/s08_path_rules/README.md` for the rules with paths.
```

## Step A4: the package of the example

Create the folder `src/eshopclaude/s08_path_rules/` with these files. The wrong example is in the folder `wrong_example/` of the package, so Claude Code does not load it as a rule.

### `src/eshopclaude/s08_path_rules/__init__.py` (exact content)

```python
"""Section 8, task statement 3.3: rule files that load by path.

The rule files are in team-setup/.claude/rules/: two of them have
paths in their frontmatter, and three have none.
"""
```

### `src/eshopclaude/s08_path_rules/rule_files.py` (exact content)

```python
"""Which rule files of the team load for one file.

Start it with: python -m eshopclaude.s08_path_rules.rule_files
or with the paths of files of the team folder after it. It prints the
rules that load at launch, and for each file the rules whose paths
match it. A pattern is relative to the folder of the team.
"""

import re
import sys
from pathlib import Path

from eshopclaude.s08_team_config.instruction_files import (
    RULES,
    TEAM_FOLDER,
    read_frontmatter,
    rule_files,
)

EXAMPLES = [
    "services/catalog/tests/test_search.py",
    "services/ordering/tests/test_orders.py",
    "services/ordering/tools/refund_tool.py",
    "services/ordering/README.md",
]


def glob_regex(pattern: str) -> re.Pattern[str]:
    """A glob pattern as a regular expression for one relative path.

    ** stands for any number of folders, * for any text inside one
    name, and ? for one sign. A pattern that ends with ** matches
    everything below its folder.
    """
    parts = []
    index = 0
    pattern = pattern.lstrip("/")
    while index < len(pattern):
        if pattern.startswith("**/", index):
            parts.append("(?:.*/)?")
            index += 3
        elif pattern.startswith("**", index):
            parts.append(".*")
            index += 2
        elif pattern[index] == "*":
            parts.append("[^/]*")
            index += 1
        elif pattern[index] == "?":
            parts.append("[^/]")
            index += 1
        else:
            parts.append(re.escape(pattern[index]))
            index += 1
    return re.compile("".join(parts))


def matches(pattern: str, relative: str) -> bool:
    """Does the pattern match this path of the team folder?"""
    return glob_regex(pattern).fullmatch(relative) is not None


def paths_of(path: Path) -> list[str]:
    """The patterns of one rule file: none for a rule of every session."""
    fields, _ = read_frontmatter(path.read_text(encoding="utf-8"))
    paths = fields.get("paths", [])
    return list(paths) if isinstance(paths, list) else [str(paths)]


def rules_at_launch(team: Path = TEAM_FOLDER) -> list[str]:
    """The rule files without paths: they load in every session."""
    return [
        path.relative_to(team).as_posix()
        for path in rule_files(team)
        if not paths_of(path)
    ]


def rules_for(relative: str, team: Path = TEAM_FOLDER) -> list[str]:
    """The rule files with paths that load when Claude opens this file."""
    return [
        path.relative_to(team).as_posix()
        for path in rule_files(team)
        if any(matches(one, relative) for one in paths_of(path))
    ]


def report(files: list[str], team: Path = TEAM_FOLDER) -> str:
    """The rules at launch, and the rules of each file."""
    launch = ", ".join(rules_at_launch(team))
    lines = [f"At launch, in every session: {launch}"]
    for relative in files:
        found = ", ".join(rules_for(relative, team)) or "no rule with paths"
        lines.append(f"{relative}: {found}")
    return "\n".join(lines)


def main(arguments: list[str]) -> int:
    print(f"The rule files of team-setup/{RULES.as_posix()}/, by path")
    print(report(arguments or EXAMPLES))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
```

### `src/eshopclaude/s08_path_rules/wrong_example/testing-unquoted.md` (exact content)

```markdown
---
paths:
  - **/tests/**/*.py
---

# Rule: tests

- A test name says what it checks: `test_a_refund_never_exceeds_the_payment`.
- A test uses the sample data of the service, never real customer data.
```

### `src/eshopclaude/s08_path_rules/scripted_run.py` (exact content)

```python
"""Two runs of the real Claude Code on the rule files with paths.

Start it with: python -m eshopclaude.s08_path_rules.scripted_run
It needs no API key and it calls no model. The runs work as the runs
of the instruction files do: each one in a copy of the folder
team-setup, with a configuration folder of its own, and a hook of
that folder writes down each instruction file that Claude Code loads.

The first run reads a test file, and then a file of the tools of the
Ordering service. The second run puts the wrong example into the
copy: the rule for the tests with a pattern that is not quoted.

The runs are kept in scripted/s08-path-rules/.
"""

import sys
from pathlib import Path
from typing import Any

from eshopclaude.s06_reviewer_subagent.stand_in_api import (
    last_text,
    tool_call,
)
from eshopclaude.s08_team_config import scripted_run as team_runs
from eshopclaude.s08_team_config.instruction_files import ROOT, check_rules

COMMAND = "python -m eshopclaude.s08_path_rules.scripted_run"
FOLDER = ROOT / "scripted" / "s08-path-rules"
TESTING = ".claude/rules/testing.md"
TOOLS = ".claude/rules/ordering-tools.md"
TEST_FILE = "services/catalog/tests/test_search.py"
TOOL_FILE = "services/ordering/tools/refund_tool.py"
WRONG = Path(__file__).with_name("wrong_example") / "testing-unquoted.md"


def wrong_rule() -> str:
    """The text of the wrong example."""
    return WRONG.read_text(encoding="utf-8")


RUNS: list[dict[str, Any]] = [
    {
        "name": "path_rules",
        "watch": (
            "The script reads a test file of the Catalog service, and "
            "then a file of the tools of the Ordering service."
        ),
        "command": COMMAND,
        "personal": False,
        "allowed": team_runs.READ_TOOLS,
        "steps": [
            tool_call("Read", file_path=TEST_FILE),
            tool_call("Read", file_path=TOOL_FILE),
            last_text(team_runs.END),
        ],
    },
    {
        "name": "unquoted_pattern",
        "watch": (
            "The copy holds the rule for the tests with its pattern not "
            "in quotes. The script answers at once: no file is read."
        ),
        "command": COMMAND,
        "personal": False,
        "allowed": team_runs.READ_TOOLS,
        "wrong_rule": True,
        "steps": [last_text(team_runs.END)],
    },
]


def holds(run: dict[str, Any], number: int, name: str) -> bool:
    """Does request number (from 0) hold the text of this file?"""
    requests = run["requests"]
    return number < len(requests) and name in requests[number][
        "instructions"
    ]


def came_with(run: dict[str, Any], name: str, trigger: str) -> bool:
    """Did this rule load because of its paths, with this file?"""
    return any(
        one["file"] == name
        and one["reason"] == "path_glob_match"
        and one["trigger"] == trigger
        for one in run["loads"]
    )


def checks_of(run: dict[str, Any]) -> list[tuple[str, bool, bool]]:
    """What each run is for: a line, what we saw, and what we expect."""
    start = team_runs.loaded(run, "session_start")
    if run["name"] == "path_rules":
        return [
            (
                "at launch: CLAUDE.md and the three rules without paths",
                start == team_runs.AT_LAUNCH,
                True,
            ),
            ("the first request holds the rule for the tests",
             holds(run, 0, TESTING), False),
            (f"the rule for the tests came with the Read of {TEST_FILE}",
             came_with(run, TESTING, TEST_FILE), True),
            ("the second request holds the rule for the tests",
             holds(run, 1, TESTING), True),
            ("the second request holds the rule for the tools",
             holds(run, 1, TOOLS), False),
            (f"the rule for the tools came with the Read of {TOOL_FILE}",
             came_with(run, TOOLS, TOOL_FILE), True),
            ("the third request holds both rules",
             holds(run, 2, TESTING) and holds(run, 2, TOOLS), True),
        ]
    if run["name"] == "unquoted_pattern":
        return [
            ("at launch: the rule for the tests", TESTING in start, True),
            ("a test file was read", bool(run["calls"]), False),
            ("the first request holds the rule for the tests",
             holds(run, 0, TESTING), True),
            ("the check of the repository names the fault",
             any(TESTING in one for one in run.get("check_findings", [])),
             True),
        ]
    return []


def make_run(spec: dict[str, Any], work: Path) -> dict[str, Any]:
    """Make one run, and add what the check finds in its copy."""
    if spec.get("wrong_rule"):
        spec = {**spec, "write": {TESTING: wrong_rule()}}
    run = team_runs.make_run(spec, work, checks_of)
    team = work / spec["name"] / "team"
    run["check_findings"] = check_rules(team.resolve())
    run["checks"] = team_runs.run_checks(run, checks_of)
    return run


def run_to_text(run: dict[str, Any]) -> str:
    """The run for a reader: the lines of the check before the checks."""
    lines = team_runs.run_to_text(run).splitlines()
    first = next(
        index for index, line in enumerate(lines)
        if line.startswith("Check:")
    )
    found = [f"The check of the repository: {one}"
             for one in run["check_findings"]]
    return "\n".join(lines[:first] + found + lines[first:]) + "\n"


def main() -> int:
    return team_runs.make_all(
        RUNS, FOLDER, make=make_run, to_text=run_to_text
    )


if __name__ == "__main__":
    sys.exit(main())
```

### `src/eshopclaude/s08_path_rules/README.md` (exact content)

````markdown
# Section 8: rule files that load by path

This example belongs to task statement 3.3 of the exam guide: path-specific rules. Two rule files of the team have `paths` in their frontmatter, so Claude Code loads each one only when Claude works with a matching file. The files are in `team-setup/.claude/rules/`.

| File | What it is |
| --- | --- |
| `team-setup/.claude/rules/testing.md` | The rule for the tests: `paths` holds `**/tests/**/*.py`. The test files of the team are in the folders of two services, so one CLAUDE.md in one folder could not cover them |
| `team-setup/.claude/rules/ordering-tools.md` | The rule for the tools of the Ordering agent: `paths` holds `services/ordering/tools/**` |
| `team-setup/.claude/rules/api-conventions.md` | A rule without `paths`, as the other two topic rules: it loads in every session |
| `rule_files.py` | Says which rule files load for a file of the team |
| `wrong_example/testing-unquoted.md` | The rule for the tests with its pattern not in quotes. Claude Code does not load a file of this folder |
| `scripted_run.py` | Two runs of the real Claude Code, without a model |

## Run it yourself

Set up the repository once, as the README in the root says. Then:

```text
git checkout s08-path-rules
python -m pip install -e ".[dev]"
python -m pytest tests/s08_path_rules -q
python -m eshopclaude.s08_path_rules.rule_files
```

The tests pass without an API key, and they start no Claude Code. They check the frontmatter of every rule file, they match the patterns against the files of the team, and they read the kept runs in `scripted/s08-path-rules/`. The last command prints the rules of every session, and the rules that load for four files of the team. Give it the path of another file to see its rules.

## How a rule with paths works

- The frontmatter is the part between two lines `---` at the top of the file. `paths` is the only field that Claude Code reads from a rule.
- Each pattern is a glob, relative to the folder that holds `.claude/`: `**` stands for any number of folders, and `*` for any text inside one name.
- The rule loads when Claude reads, writes or edits a matching file, and also when Claude reads one with a shell command such as `cat`. The exam guide says "when editing matching files". Today's documentation also names reading.
- A rule without `paths` loads at launch, in every session.
- Write each pattern in double quotes. A YAML value that starts with `*` is not text: the YAML does not parse. Then Claude Code ignores the frontmatter, and it loads the rule in every session, without an error. The tests and the check of this repository refuse such a file.

## What the two kept runs show

To make the two runs yourself, with the virtual environment of this repository active: `python -m eshopclaude.s08_path_rules.scripted_run`. No key and no model: each run works in a copy of `team-setup/`, and a hook of its configuration folder writes down each instruction file that Claude Code loads, and why.

- **`path_rules`.** At launch Claude Code loads the root CLAUDE.md and the three rules without `paths`, and neither rule with `paths`. The script reads a test file of the Catalog service: the rule for the tests loads, because of its pattern. The rule for the tools does not. Then the script reads a file of the tools of the Ordering service: the rule for the tools loads. Each rule reaches the model in the request after the read.
- **`unquoted_pattern`.** The copy holds the wrong example in the place of the rule for the tests. No file is read, and the rule for the tests loads at launch all the same. The check of the repository names the line.

A later version of Claude Code can behave in another way: make the runs again, and compare.

## What this example does not do

- A shell command that changes a file, such as `sed -i`, does not load a rule with paths: put a rule that must apply to such changes in a rule without `paths`.
- The function `matches` of `rule_files.py` follows the glob forms of this example: `**`, `*` and `?`. It does not expand braces such as `{ts,tsx}`.
````


## Step A5: the tests

### `tests/s08_path_rules/test_rule_files.py` (exact content)

```python
"""The rule files with paths, and which file loads which rule."""

import shutil
from pathlib import Path

import pytest

from eshopclaude.s08_path_rules.rule_files import (
    EXAMPLES,
    glob_regex,
    matches,
    paths_of,
    report,
    rules_at_launch,
    rules_for,
)
from eshopclaude.s08_path_rules.scripted_run import WRONG
from eshopclaude.s08_team_config.instruction_files import (
    TEAM_FOLDER,
    check_team_setup,
    matching_files,
    rule_files,
)

RULES = TEAM_FOLDER / ".claude" / "rules"
TESTING = ".claude/rules/testing.md"
TOOLS = ".claude/rules/ordering-tools.md"


def test_two_rules_have_paths_and_three_load_in_every_session() -> None:
    assert paths_of(RULES / "testing.md") == ["**/tests/**/*.py"]
    assert paths_of(RULES / "ordering-tools.md") == [
        "services/ordering/tools/**"
    ]
    assert rules_at_launch() == [
        ".claude/rules/api-conventions.md",
        ".claude/rules/deployment.md",
        ".claude/rules/security.md",
    ]


def test_the_check_finds_nothing_in_the_files_of_the_team() -> None:
    assert check_team_setup() == []


def test_the_test_files_are_spread_over_two_services() -> None:
    found = matching_files(TEAM_FOLDER, "**/tests/**/*.py")
    folders = {path.relative_to(TEAM_FOLDER).parts[1] for path in found}
    assert folders == {"catalog", "ordering"}


@pytest.mark.parametrize(
    ("relative", "rules"),
    [
        ("services/catalog/tests/test_search.py", [TESTING]),
        ("services/ordering/tests/test_orders.py", [TESTING]),
        ("services/ordering/tools/refund_tool.py", [TOOLS]),
        ("services/ordering/README.md", []),
        ("services/catalog/README.md", []),
    ],
)
def test_which_rule_a_file_loads(relative: str, rules: list[str]) -> None:
    assert (TEAM_FOLDER / relative).is_file()
    assert rules_for(relative) == rules


@pytest.mark.parametrize(
    ("pattern", "relative", "result"),
    [
        # the two examples of the exam guide
        ("**/*.test.tsx", "src/components/Button.test.tsx", True),
        ("**/*.test.tsx", "Button.test.tsx", True),
        ("**/*.test.tsx", "src/components/Button.tsx", False),
        ("terraform/**/*", "terraform/main.tf", True),
        ("terraform/**/*", "terraform/modules/vpc/main.tf", True),
        ("terraform/**/*", "infra/terraform/main.tf", False),
        # the patterns of the team
        ("**/tests/**/*.py", "services/catalog/tests/test_search.py", True),
        ("**/tests/**/*.py", "services/catalog/test_search.py", False),
        ("services/ordering/tools/**", "services/ordering/tools/a.py", True),
        ("services/ordering/tools/**", "services/catalog/tools/a.py", False),
        ("src/*.py", "src/a/b.py", False),
        ("src/?.py", "src/a.py", True),
    ],
)
def test_a_pattern_matches_as_a_glob(
    pattern: str, relative: str, result: bool
) -> None:
    assert matches(pattern, relative) is result


def test_a_dot_in_a_pattern_is_a_dot() -> None:
    assert glob_regex("*.md").fullmatch("readme_md") is None


def test_the_report_names_the_rules_of_each_example() -> None:
    text = report(EXAMPLES)
    assert text.splitlines()[1:] == [
        "services/catalog/tests/test_search.py: .claude/rules/testing.md",
        "services/ordering/tests/test_orders.py: .claude/rules/testing.md",
        "services/ordering/tools/refund_tool.py: "
        ".claude/rules/ordering-tools.md",
        "services/ordering/README.md: no rule with paths",
    ]


def test_the_wrong_example_differs_only_in_the_quotes() -> None:
    right = (RULES / "testing.md").read_text(encoding="utf-8")
    wrong = WRONG.read_text(encoding="utf-8")
    assert wrong == right.replace('"**/tests/**/*.py"', "**/tests/**/*.py")
    assert wrong != right


def test_the_check_finds_the_wrong_example(tmp_path: Path) -> None:
    team = tmp_path / "team"
    shutil.copytree(TEAM_FOLDER, team)
    shutil.copy(WRONG, team / TESTING)
    [finding] = check_team_setup(team)
    assert finding.startswith(f"{TESTING}: line 3: put the item in double")
    assert finding.endswith("Claude Code would load it in every session")


def test_every_rule_file_is_found_also_in_a_subfolder(tmp_path: Path) -> None:
    team = tmp_path / "team"
    shutil.copytree(TEAM_FOLDER, team)
    (team / ".claude" / "rules" / "backend").mkdir()
    (team / ".claude" / "rules" / "backend" / "db.md").write_text("# Db\n")
    names = [p.relative_to(team).as_posix() for p in rule_files(team)]
    assert ".claude/rules/backend/db.md" in names
```

### `tests/s08_path_rules/test_kept_runs.py` (exact content)

```python
"""The two kept scripted runs of the rule files with paths.

The runs are made with the real Claude Code, and no model:
python -m eshopclaude.s08_path_rules.scripted_run
"""

import json
import re
from typing import Any

import pytest

from eshopclaude.s08_path_rules.scripted_run import (
    FOLDER,
    RUNS,
    TEST_FILE,
    TESTING,
    TOOL_FILE,
    TOOLS,
    run_to_text,
)
from eshopclaude.s08_team_config.scripted_run import AT_LAUNCH

NAMES = [spec["name"] for spec in RUNS]
PRIVATE = re.compile(
    r"(?<![A-Za-z])[A-Za-z]:\\|/Users/|/home/|AppData|sk-ant|/tmp/"
)


def kept(name: str) -> dict[str, Any]:
    return json.loads((FOLDER / f"{name}.json").read_text(encoding="utf-8"))


def kept_text(name: str) -> str:
    return (FOLDER / f"{name}.txt").read_text(encoding="utf-8")


@pytest.mark.parametrize("name", NAMES)
def test_the_text_says_what_the_json_holds(name: str) -> None:
    assert run_to_text(kept(name)) == kept_text(name)


@pytest.mark.parametrize("name", NAMES)
def test_every_check_of_the_run_is_as_planned(name: str) -> None:
    for check in kept(name)["checks"]:
        assert check["seen"] == check["expected"], check["text"]


@pytest.mark.parametrize("name", NAMES)
def test_a_run_holds_no_path_of_its_computer_and_no_key(name: str) -> None:
    for text in (kept_text(name), json.dumps(kept(name))):
        assert not PRIVATE.search(text)


def test_each_rule_with_paths_came_with_its_file() -> None:
    loads = {one["file"]: one for one in kept("path_rules")["loads"]}
    assert loads[TESTING]["reason"] == "path_glob_match"
    assert loads[TESTING]["trigger"] == TEST_FILE
    assert loads[TOOLS]["reason"] == "path_glob_match"
    assert loads[TOOLS]["trigger"] == TOOL_FILE


def test_the_rules_reach_the_model_one_request_after_their_file() -> None:
    requests = [one["instructions"] for one in kept("path_rules")["requests"]]
    assert [TESTING in one for one in requests] == [False, True, True]
    assert [TOOLS in one for one in requests] == [False, False, True]
    assert all(set(AT_LAUNCH) <= set(one) for one in requests)


def test_an_unquoted_pattern_loads_the_rule_at_launch() -> None:
    run = kept("unquoted_pattern")
    start = [one for one in run["loads"] if one["file"] == TESTING]
    assert [one["reason"] for one in start] == ["session_start"]
    assert run["calls"] == []
    [finding] = run["check_findings"]
    assert "put the item in double quotes" in finding
```

## Step A6: build and test without the kept runs

```text
python -m compileall -q src
python -m pytest -q --deselect tests/s08_path_rules/test_kept_runs.py
python -m eshopclaude.s08_path_rules.rule_files
```

The second command must end with `657 passed, 9 deselected`. The third command must print exactly this:

```text
The rule files of team-setup/.claude/rules/, by path
At launch, in every session: .claude/rules/api-conventions.md, .claude/rules/deployment.md, .claude/rules/security.md
services/catalog/tests/test_search.py: .claude/rules/testing.md
services/ordering/tests/test_orders.py: .claude/rules/testing.md
services/ordering/tools/refund_tool.py: .claude/rules/ordering-tools.md
services/ordering/README.md: no rule with paths
```

**If a test fails, do not weaken the test and do not change a block "exact content".** Stop, and tell me the name of the test and its error.

## Step A7: stop

Do not commit. Do not start the scripted runs: I start them in my own terminal, where no session of Claude Code is around them, with the virtual environment of this repository active. Tell me, in a few lines: the files that you created and changed, the last line of the test run, anything that differs from this prompt, and then this sentence: **"Phase A is done. Make the scripted runs now, then tell me to do phase B."**

# Phase B: after my scripted runs

I start phase B with the words "The scripted runs are done. Do phase B." Then:

## Step B1: look at the kept runs

The folder `scripted/s08-path-rules/` now holds 4 files: a `.txt` and a `.json` file for each of the two runs (`path_rules`, `unquoted_pattern`). Read the text files. Do not change them, and do not change the JSON files.

Check three things, and stop and tell me if one does not hold:

1. No file under `scripted/s08-path-rules/` holds anything that looks like a key or a token, or a path of this computer (for example the name of my user folder, or a drive letter with a backslash). The value `not-a-real-token-of-the-run` is a placeholder of the runs: it is not a secret.
2. The first line of each text file names `Claude Code 2.1.353 inside claude-agent-sdk 0.2.200`. If it names other versions, tell me both versions, and go on only when I say so.
3. Every line that starts with `Check:` in the text files is as this list says. If one line differs, stop, and copy that whole text file for me.

`path_rules`:

```text
Check: a loaded file is outside the copy and the run: no
Check: a file reached the model with no line of the hook: no
Check: the session ended with the script: yes
Check: at launch: CLAUDE.md and the three rules without paths: yes
Check: the first request holds the rule for the tests: no
Check: the rule for the tests came with the Read of services/catalog/tests/test_search.py: yes
Check: the second request holds the rule for the tests: yes
Check: the second request holds the rule for the tools: no
Check: the rule for the tools came with the Read of services/ordering/tools/refund_tool.py: yes
Check: the third request holds both rules: yes
```

`unquoted_pattern`:

```text
Check: a loaded file is outside the copy and the run: no
Check: a file reached the model with no line of the hook: no
Check: the session ended with the script: yes
Check: at launch: the rule for the tests: yes
Check: a test file was read: no
Check: the first request holds the rule for the tests: yes
Check: the check of the repository names the fault: yes
```

## Step B2: all tests

```text
python -m compileall -q src
python -m pytest -q
```

It must end with `666 passed`. **If a test of the kept runs fails, do not change the kept files and do not weaken the test.** Stop. Tell me which test failed, and copy the text file of that run for me.

## Step B3: the README files

1. In `README.md` in the root, add one row at the end of the table "Checkpoints":

```text
| `s08-path-rules` | Section 8: two rule files with `paths`, stand-in test and tool files in two services, a wrong example, and two kept scripted runs |
```

2. In `README.md` in the root, add one row to the table "Folders", right after the row of `src/eshopclaude/s08_skill/`:

```text
| `src/eshopclaude/s08_path_rules/` | Section 8: rule files that load by path. Its own README says how to run it |
```

3. In `prompts/README.md`, add one row to the table, right after the row of `16_s08-skill.md`:

```text
| `17_s08-path-rules.md` | `s08-path-rules` | Section 8: two rule files with `paths` in `team-setup/.claude/rules/`, the files that they match, and two kept scripted runs with their tests |
```

4. In `scripted/README.md`, add one row to the table, right after the row of `s08-skill/`:

```text
| `s08-path-rules/` | Section 8: rule files with paths, two runs | `python -m eshopclaude.s08_path_rules.scripted_run` |
```


## Step B4: keep the output, commit and tag

Create `test-runs/s08-path-rules.txt` with: the date and time, the output of `python --version`, the versions of `claude_agent_sdk` and of `mcp`, the two commands of step B2 and the command `python -m eshopclaude.s08_path_rules.rule_files`, each with its exit code and its full output, as this computer printed it.

```text
git add -A
git status --short
git commit -m "s08-path-rules: two rule files with paths, stand-in test and tool files in two services, a wrong example, and two kept scripted runs"
git tag s08-path-rules
```

Before the commit, `git status --short` must list the files of this prompt, the kept runs, `test-runs/s08-path-rules.txt`, the changed README files and `prompts/17_s08-path-rules.md`. Do not push.

## Step B5: report

Tell me, in a few lines: the last line of the test run, the output of `git log --oneline -3` and of `git tag`, every line `Check:` of the kept text files, and anything that did not go as this prompt says.

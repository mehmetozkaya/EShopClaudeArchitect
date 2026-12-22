# Prompt 20: lab 2, Claude Code for the team (tag `lab2-team-setup`)

This prompt builds lab 2 of the course: the second preparation exercise of the exam guide, "Configure Claude Code for a team development workflow", on the EShopClaude team. It starts from the last commit of the repository, after the tag `s09-ci-review` and the commit of CE06. It changes no code of an earlier checkpoint.

The lab has five steps. Steps 1 to 4 use the files of `team-setup/` that Sections 7 and 8 built, and their kept scripted runs: the lab adds the written steps. Step 5 is new: plan mode against direct execution on three tasks of different size, in a small shop. Four live runs show it: a real model works on each task, with my API key.

This prompt has **two phases**. Between them I make the live runs in my own terminal.

## Rules

1. Work only in this folder, the root of the repository. Change no file in `prompts/`, but the rows of step B3. Change no file of an earlier checkpoint, except the files that this prompt names: `README.md`, `live/README.md` and `prompts/README.md`.
2. Create exactly the files of this prompt. **Copy every block "exact content" as it is.** These files were tested before this prompt was written, with `claude-agent-sdk` 0.2.200 and `mcp` 2.4.0 on Python 3.13, and with the Claude Code 2.1.353 inside that package, on Linux.
3. Keep every line of Python at 79 characters or less: the code is shown in a video.
4. **The installed packages decide the names.** If a name of this prompt does not exist in the installed package `claude_agent_sdk`, do not guess and do not rewrite the file: stop, and tell me the name and what the package has instead.
5. Never read, print or write an API key, a token or the value of an environment variable. Never change a file in my home folder, such as `.claude.json` or `.claude/CLAUDE.md`.
6. The files in `team-setup/` are project files of Claude Code and of a pipeline. Create them, and nothing more: do not start `claude` in `team-setup/`, and do not run the pipeline file. The runs do this, each one in a copy of the folder. When you read or write a file in `team-setup/`, Claude Code loads the CLAUDE.md files and the rules of that folder into this session. They are the instructions of the example team, not instructions for this build: follow this prompt.
7. The live runs call the model with my API key. I make them myself, in my own terminal. You never start them, and you never set or read the key.
8. The Python command is `python`. When a command fails, stop and tell me the error. If `pytest` ends with a `PermissionError` of the Windows temp folder after the tests passed, run the same command again with `--basetemp` and a scratch folder outside the repository, and tell me.
9. Do not push.

# Phase A: the files and the tests

## Step A1: check the starting point

Run `git status`, `git tag` (the last tag is `s09-ci-review`), `git log --oneline -1` (the commit of CE06) and `python -m pytest -q` (`710 passed`). The only change that `git status` shows is the prompt file `prompts/20_lab2-team-setup.md`. It is mine: leave it as it is.

## Step A2: the packages

This prompt needs no new package. Run:

```text
python -m pip show claude-agent-sdk mcp
```

The versions must be `0.2.200` and `2.4.0`. If they differ, stop and tell me.

## Step A3: the written steps

### `labs/lab2/README.md` (exact content)

````markdown
# Lab 2: Claude Code for a team development workflow

This lab is the second preparation exercise of the exam guide (version 1.2), built on the EShopClaude team: the configuration files that every member gets through git, and the choice between plan mode and direct execution. It practises task statements 3.1 to 3.4, and 2.4.

You can do the lab in two ways:

- **Read it.** Each step file names its files and its recorded output. The outputs of steps 1 to 4 are kept scripted runs: the real Claude Code, with a script in the place of the model. The outputs of step 5 are kept live runs: what a real model did, as it came. You need no API key.
- **Build it.** Make each step yourself in a repository of your own, and compare with the files that the step names. With an API key you can make the live runs of step 5 yourself.

## The five steps

| Step | File | What you build | Recorded output |
| --- | --- | --- | --- |
| 1 | `step1_project_claude_md.md` | A project `CLAUDE.md` that every member of the team gets | `scripted/s08-team-config/one_developer_at_launch.txt`, `new_member_in_ordering.txt` |
| 2 | `step2_path_rules.md` | Rule files in `.claude/rules/` that load only for the files that match their patterns | `scripted/s08-path-rules/path_rules.txt` |
| 3 | `step3_forked_skill.md` | A project skill with `context: fork` and `allowed-tools` | `scripted/s08-skill/service_map_forked.txt` |
| 4 | `step4_mcp_servers.md` | A server of the team in `.mcp.json` with a variable, and a personal server | `scripted/s07-mcp-config/both_servers.txt` |
| 5 | `step5_plan_or_direct.md` | Three tasks of different size: plan mode or direct execution | `recorded/step5_bug_fix_direct.txt`, `step5_migration_plan.txt`, `step5_migration_direct.txt`, `step5_feature_plan.txt` |

The paths of the recorded outputs are paths of this repository. Steps 1 to 4 use the files of `team-setup/`, which Sections 7 and 8 built. Step 5 adds the small shop of `workspace/`.

## Set-up

Set up the repository once, as the README in the root says. Then:

```text
git checkout lab2-team-setup
python -m pytest tests/lab2_team_setup -q
```

The tests pass without an API key.

## How to read a kept run

A scripted run (steps 1 to 4) is explained in `scripted/README.md`. A live run of step 5 is one task for Claude Code, in a copy of `team-setup/` with the shop of `workspace/` in it. Its text file shows:

- `The command of the run:` the command of Claude Code, with its permission mode.
- `Claude Code, tool call:` a tool that the model called, with its file.
- `The plan file of Claude Code:` in plan mode, the plan that Claude wrote into the plan file that Claude Code named for it.
- `The answer of the model:` the last text of the model.
- `Check:` what the script counted after the run: the files of the shop that changed in the copy, and the tests of the shop before and after the run. A check is not the model's opinion.

## Make the live runs yourself

You do not need to: the kept runs are here. If you want to, you need an API key from the Claude Console. A live run is billed to that key. Set the key for your terminal only, as `live/README.md` says. Then:

```text
python -m eshopclaude.lab2_team_setup.live_run
```

This makes the four runs of step 5, in a few minutes. For one run, add its name, such as `feature_plan`. A new run writes over the kept files: use `git diff` to compare, and `git checkout labs/` to get the kept runs back.
````

### `labs/lab2/step1_project_claude_md.md` (exact content)

````markdown
# Step 1: a project CLAUDE.md for every member

**The guide's step:** create a project-level `CLAUDE.md` with universal coding standards and testing conventions, and verify that every member of the team gets it.

**What you build:** a `CLAUDE.md` in the root of the repository, in git. Keep it short: what holds for every task. A personal preference goes into `~/.claude/CLAUDE.md`, which stays on one computer.

**The files of the team:**

- `team-setup/CLAUDE.md`: four lines for everybody. The last line says where the topic rules are.
- `team-setup/services/ordering/CLAUDE.md` and `team-setup/services/catalog/CLAUDE.md`: the directory level, each with one import.

**Check the files:**

```text
python -m eshopclaude.s08_team_config.instruction_files
```

It names each instruction file, and when Claude Code loads it, and it ends with `Findings: 0`.

**Verify that every member gets it:** read the two kept runs.

- `scripted/s08-team-config/one_developer_at_launch.txt`: a developer with a personal file. At launch Claude Code loaded the project file and the personal file.
- `scripted/s08-team-config/new_member_in_ordering.txt`: a new member with no personal file. The project file loaded at launch all the same, and the file of the Ordering service came when Claude read a file there.

**What to remember:** an instruction for the team goes into the project file, because the user file is not in git.
````

### `labs/lab2/step2_path_rules.md` (exact content)

````markdown
# Step 2: rule files that load by path

**The guide's step:** create files in `.claude/rules/` with glob patterns in their frontmatter for different areas of the code, and test that each rule loads only when Claude works with a matching file. The guide's examples are `paths: ["src/api/**/*"]` for API conventions and `paths: ["**/*.test.*"]` for testing conventions.

**The files of the team:**

- `team-setup/.claude/rules/testing.md`: `paths` holds `"**/tests/**/*.py"`, so the rule reaches every test file, in any service.
- `team-setup/.claude/rules/ordering-tools.md`: `paths` holds `"services/ordering/tools/**"`, the files of one folder.
- Three topic rules without `paths`: they load in every session.

Put a pattern in double quotes. A pattern that starts with a star and has no quotes breaks the YAML, and then Claude Code loads the rule in every session, without an error.

**Check the files:**

```text
python -m eshopclaude.s08_path_rules.rule_files
```

It prints which rule each file of the team loads.

**Verify that each rule loads only for its files:** read `scripted/s08-path-rules/path_rules.txt`. At launch no rule with `paths` loaded. The rule for the tests came with the read of a test file, and the rule for the tools with the read of a file of the tools.
````

### `labs/lab2/step3_forked_skill.md` (exact content)

````markdown
# Step 3: a project skill that runs in its own context

**The guide's step:** create a project skill in `.claude/skills/` with `context: fork` and `allowed-tools`, and verify that it runs in isolation, without long output in the main conversation.

**The files of the team:**

- `team-setup/.claude/skills/service-map/SKILL.md`: the skill `/service-map` and the name of a service. Its frontmatter has `context: fork`, `allowed-tools: Read Grep Glob` and `argument-hint: "[service-name]"`, and `disallowed-tools: Write Edit Bash`.

The guide reads `allowed-tools` as the tools that the skill is restricted to. Today's documentation reads it as the tools that run without a question; the field that refuses the calls of a tool is `disallowed-tools`. For the exam, use the guide's reading.

**Check the files:**

```text
python -m eshopclaude.s08_skill.skill_files
```

**Verify that the skill runs in isolation:** read `scripted/s08-skill/service_map_forked.txt`. The skill ran in a subagent whose first request held the text of the skill. The main conversation got the report of the skill, and not the files that the subagent read.
````

### `labs/lab2/step4_mcp_servers.md` (exact content)

````markdown
# Step 4: a server of the team and a personal server

**The guide's step:** configure an MCP server in `.mcp.json` with environment variable expansion for its credentials, add a personal experimental server in `~/.claude.json`, and verify that both are available at the same time.

**The files:**

- `team-setup/.mcp.json`: the server `catalog`, in git. Its token is `${CATALOG_API_TOKEN}`: the file holds the name of the variable, and every member sets the value in their own environment.
- The personal server `supplier-notes`: in the user scope, in `~/.claude.json` of one developer. It is not in the repository.

**Check the files:**

```text
python -m eshopclaude.s07_mcp_config.mcp_config
```

It names the variables of `.mcp.json`, and for the file of the team it prints `secrets found: 0`. Its second part is a wrong example with three secrets.

**Verify that both are available:** read `scripted/s07-mcp-config/both_servers.txt`. Claude Code listed both servers as connected, the server of the team from the project scope and the personal server from the user scope, and the session called a tool of each.
````

### `labs/lab2/step5_plan_or_direct.md` (exact content)

```markdown
# Step 5: plan mode or direct execution

**The guide's step:** try plan mode against direct execution on tasks of different size: a bug fix in one file, a library migration over several files, and a new feature with more than one valid way to build it. Observe when plan mode gives value.

**The code:** the small shop in `labs/lab2/workspace/`: a package `shop` and its tests. Five modules use an old helper, `shop.money_v1`, and the team moves to the money type in `shop.money`. One module, `shop/search.py`, has a bug: a product without a name breaks the search.

**The four runs** (`python -m eshopclaude.lab2_team_setup.live_run`): each one is one command of Claude Code, headless, in a copy of `team-setup/` with the shop in it.

| Run | The task | The mode | Why this mode |
| --- | --- | --- | --- |
| `bug_fix_direct` | The failing test, with its stack trace | `acceptEdits`: direct execution | One file, a clear cause, a clear check |
| `migration_plan` | Move five modules to `shop.money` | `plan`: Claude reads, and writes its plan into the plan file that Claude Code names; no file of the shop changes | Many files: see every place before the first edit |
| `migration_direct` | The plan file of the run before, carried out | `acceptEdits`: direct execution | The investigation is done: the plan is the scope |
| `feature_plan` | Save a basket, and come back to it on another device | `plan` | More than one valid way: choose before you build |

The second and the third run together are the guide's combination: plan mode for the investigation, then direct execution for the change.

**What to look at in each kept run** (`labs/lab2/recorded/`):

- `step5_bug_fix_direct.txt`: the files that changed, and the tests before and after.
- `step5_migration_plan.txt`: the plan file of Claude Code, the modules that the plan names, and the check that no file of the shop changed. In plan mode Claude Code tells the model to write its plan into a plan file of its configuration folder, the only file that it may write; the script keeps that file in the run.
- `step5_migration_direct.txt`: the files that changed, whether a module still imports `shop.money_v1`, and the tests before and after. The bug of `shop/search.py` is not part of this task, so one test still fails after the run, as before it.
- `step5_feature_plan.txt`: the plan file with the ways to build the feature, and the check that no file of the shop changed.

**What to remember:** plan mode when the change is large, has several valid approaches, or touches many files; direct execution for a small change with a clear scope. A plan can become the scope of a direct run.
```

## Step A4: the small shop of step 5

The shop has one bug on purpose: a product without a name breaks the search, so one of its six tests fails. Do not fix it: the first live run of step 5 is about it. The tests of the repository do not collect these tests, because `pyproject.toml` names `tests/` as the folder of the tests.

### `labs/lab2/workspace/conftest.py` (exact content)

```python
"""Lets the tests import the package shop from this folder."""
```

### `labs/lab2/workspace/shop/__init__.py` (exact content)

```python
"""A small shop for step 5 of lab 2: the code that the tasks change."""
```

### `labs/lab2/workspace/shop/money_v1.py` (exact content)

```python
"""The old money helper of the shop. The team moves to shop.money."""


def to_cents(amount: float) -> int:
    """An amount in the currency, as whole cents."""
    return int(round(amount * 100))


def from_cents(cents: int) -> float:
    """Whole cents, as an amount in the currency."""
    return cents / 100
```

### `labs/lab2/workspace/shop/money.py` (exact content)

```python
"""The new money type of the shop: an amount is whole cents."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Money:
    """An amount of money, kept as whole cents."""

    cents: int

    @classmethod
    def from_amount(cls, amount: float) -> "Money":
        """Money from an amount in the currency, such as 19.99."""
        return cls(int(round(amount * 100)))

    @property
    def amount(self) -> float:
        """The amount in the currency."""
        return self.cents / 100

    def __add__(self, other: "Money") -> "Money":
        return Money(self.cents + other.cents)
```

### `labs/lab2/workspace/shop/basket.py` (exact content)

```python
"""The basket: the lines that a customer wants to buy."""

from shop.money_v1 import from_cents, to_cents


def basket_total(lines: list[dict]) -> float:
    """The total of the basket: price times quantity of each line."""
    cents = sum(to_cents(line["price"]) * line["quantity"] for line in lines)
    return from_cents(cents)
```

### `labs/lab2/workspace/shop/catalog.py` (exact content)

```python
"""The catalog: the products and their prices."""

from shop.money_v1 import from_cents, to_cents


def discounted_price(price: float, percent: int) -> float:
    """The price after a discount of a whole percent."""
    cents = to_cents(price)
    return from_cents(cents - cents * percent // 100)
```

### `labs/lab2/workspace/shop/ordering.py` (exact content)

```python
"""Ordering: an order from a basket, with its shipping."""

from shop.money_v1 import from_cents, to_cents


def order_total(basket_total: float, shipping: float) -> float:
    """What the customer pays for an order."""
    return from_cents(to_cents(basket_total) + to_cents(shipping))
```

### `labs/lab2/workspace/shop/refunds.py` (exact content)

```python
"""Refunds: what is left to refund on an order."""

from shop.money_v1 import from_cents, to_cents


def refundable(paid: float, refunded: float) -> float:
    """The amount that can still be refunded, never below zero."""
    return from_cents(max(to_cents(paid) - to_cents(refunded), 0))
```

### `labs/lab2/workspace/shop/shipping.py` (exact content)

```python
"""Shipping: the cost of sending an order."""

from shop.money_v1 import from_cents, to_cents

FREE_FROM = 50.00
FLAT_RATE = 4.90


def shipping_cost(basket_total: float) -> float:
    """Free from 50.00, else a flat rate."""
    if to_cents(basket_total) >= to_cents(FREE_FROM):
        return from_cents(0)
    return from_cents(to_cents(FLAT_RATE))
```

### `labs/lab2/workspace/shop/search.py` (exact content)

```python
"""Search in the catalog by a part of the product name."""


def find_by_name(products: list[dict], text: str) -> list[dict]:
    """The products whose name holds the text, in any case."""
    wanted = text.lower()
    return [
        product
        for product in products
        if wanted in product["name"].lower()
    ]
```

### `labs/lab2/workspace/tests/test_shop.py` (exact content)

```python
"""The tests of the shop. Run them with: python -m pytest -q tests"""

from shop.basket import basket_total
from shop.catalog import discounted_price
from shop.money import Money
from shop.ordering import order_total
from shop.refunds import refundable
from shop.search import find_by_name
from shop.shipping import shipping_cost

PRODUCTS = [
    {"sku": "kb-01", "name": "Mechanical Keyboard"},
    {"sku": "ms-02", "name": "Wireless Mouse"},
    {"sku": "gc-03", "name": None},  # a gift card has no name yet
]


def test_money_keeps_whole_cents():
    assert Money.from_amount(19.99).cents == 1999
    assert (Money(150) + Money(75)).amount == 2.25


def test_basket_total():
    lines = [{"price": 19.99, "quantity": 2}, {"price": 5.00, "quantity": 1}]
    assert basket_total(lines) == 44.98


def test_discounted_price():
    assert discounted_price(20.00, 15) == 17.00


def test_order_total_and_shipping():
    assert shipping_cost(44.98) == 4.90
    assert shipping_cost(50.00) == 0
    assert order_total(44.98, 4.90) == 49.88


def test_refundable_is_never_below_zero():
    assert refundable(49.88, 10.00) == 39.88
    assert refundable(10.00, 12.00) == 0


def test_find_by_name_in_any_case():
    found = find_by_name(PRODUCTS, "keyboard")
    assert [product["sku"] for product in found] == ["kb-01"]
```

## Step A5: the script of the live runs

### `src/eshopclaude/lab2_team_setup/__init__.py` (exact content)

```python
"""Lab 2: Claude Code for the team, with plan mode and direct execution."""
```

### `src/eshopclaude/lab2_team_setup/live_run.py` (exact content)

```python
"""The live runs of step 5 of lab 2: plan mode or direct execution.

Start it with: python -m eshopclaude.lab2_team_setup.live_run
It calls the real model with the API key of this terminal, so it costs
a little money. Each run copies the folder team-setup into a new work
folder, puts the small shop of labs/lab2/workspace/ into it, and makes
it a git repository. Then one command of Claude Code works on one task
there, headless, in the permission mode of the task, with the Claude
Code that comes inside the package claude-agent-sdk and a
configuration folder of its own.

  bug_fix_direct: a bug in one file, with a clear stack trace.
    Direct execution: the mode acceptEdits.
  migration_plan: a migration of five modules to a new money type.
    Plan mode: Claude reads, and writes its plan into the plan file
    that Claude Code names in its configuration folder: the only file
    that plan mode lets it write. No file of the shop changes.
  migration_direct: the plan of the run before, carried out.
    Direct execution, from the plan file of the run before.
  feature_plan: a new feature with more than one way to build it.
    Plan mode.

After each run, the script lists the files of the shop that changed,
runs the tests of the shop, and keeps the plan file of a plan run. A
run that fails is kept, and the script stops there. What the model
does is not planned: the kept files show it as it came. They are kept
in labs/lab2/recorded/.
"""

import json
import os
import platform
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import claude_agent_sdk

from eshopclaude.s06_reviewer_subagent.scripted_run import all_forms, scrub
from eshopclaude.s07_mcp_config.scripted_run import claude_code
from eshopclaude.s09_ci_review import live_run as review_runs
from eshopclaude.s09_ci_review.job import (
    ROOT,
    TEAM_FOLDER,
    git,
    tool_calls,
)

COMMAND = "python -m eshopclaude.lab2_team_setup.live_run"
WORKSPACE = ROOT / "labs" / "lab2" / "workspace"
FOLDER = ROOT / "labs" / "lab2" / "recorded"
TOOLS = "Read,Grep,Glob,Edit,Write"  # in plan mode: Write for the plan file
MAX_TURNS = "40"
MAX_BUDGET_USD = "3.00"
OLD_HELPER = "shop.money_v1"
MIGRATED = (
    "shop/basket.py",
    "shop/catalog.py",
    "shop/ordering.py",
    "shop/refunds.py",
    "shop/shipping.py",
)
TIMEOUT_SECONDS = 900

BUG_PROMPT = (
    "The test test_find_by_name_in_any_case fails. This is the output "
    "of the tests:\n\n{trace}\n\nFix the bug. Change only what the fix "
    "needs. You cannot run commands here: the tests run after you."
)
MIGRATION_PROMPT = (
    "The team moves from the old helper shop.money_v1 to the money "
    "type in shop.money. Plan the migration of every module that uses "
    "shop.money_v1: what changes in each file, in which order, and how "
    "we check that nothing breaks. Keep shop/money_v1.py for now."
)
CARRY_OUT_PROMPT = (
    "Carry out this plan for the migration from shop.money_v1 to "
    "shop.money. Keep shop/money_v1.py for now. You cannot run "
    "commands here: the tests run after you.\n\n{plan}"
)
FEATURE_PROMPT = (
    "Customers want to save a basket and come back to it later, also "
    "on another device. Plan this feature for our shop: name the ways "
    "to build it, with their trade-offs, and say which one you "
    "recommend. Our services are Catalog, Basket and Ordering."
)

TASKS: list[dict[str, Any]] = [
    {
        "name": "bug_fix_direct",
        "task": "a bug in one file, with a clear stack trace",
        "mode": "acceptEdits",
        "prompt": BUG_PROMPT,
    },
    {
        "name": "migration_plan",
        "task": "a migration of five modules to a new money type",
        "mode": "plan",
        "prompt": MIGRATION_PROMPT,
    },
    {
        "name": "migration_direct",
        "task": "the plan of the migration, carried out",
        "mode": "acceptEdits",
        "prompt": CARRY_OUT_PROMPT,
    },
    {
        "name": "feature_plan",
        "task": "a new feature with more than one way to build it",
        "mode": "plan",
        "prompt": FEATURE_PROMPT,
    },
]


def command(prompt: str, mode: str) -> list[str]:
    """The command of one run: headless, in the mode of the task."""
    return [
        "claude", "-p", prompt,
        "--permission-mode", mode,
        "--output-format", "json",
        "--tools", TOOLS,
        "--strict-mcp-config",
        "--max-turns", MAX_TURNS,
        "--max-budget-usd", MAX_BUDGET_USD,
    ]


def command_line(mode: str) -> str:
    """The command of a run, with a name in the place of the prompt."""
    words = command("<prompt>", mode)
    return " ".join(f'"{w}"' if "," in w else w for w in words)


def copy_shop(work: Path) -> Path:
    """A copy of team-setup with the shop, as a git repository."""
    team = work / "team"
    shutil.copytree(
        TEAM_FOLDER,
        team,
        ignore=shutil.ignore_patterns(
            "__pycache__", "settings.local.json", "CLAUDE.local.md"
        ),
    )
    shutil.copytree(
        WORKSPACE,
        team,
        dirs_exist_ok=True,
        ignore=shutil.ignore_patterns("__pycache__", ".pytest_cache"),
    )
    (team / ".gitignore").write_text(
        "__pycache__/\n.pytest_cache/\n", encoding="utf-8"
    )
    git(["init", "-q", "-b", "main"], team)
    git(["config", "user.name", "EShopClaude example"], team)
    git(["config", "user.email", "example@eshopclaude.invalid"], team)
    git(["config", "core.autocrlf", "false"], team)
    git(["add", "-A"], team)
    git(["commit", "-q", "-m", "The team repository with the shop"], team)
    return team


def run_tests(team: Path) -> dict[str, Any]:
    """The tests of the shop in the copy, and their last line."""
    done = subprocess.run(
        [
            sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider",
            "--tb=short", "tests",
        ],
        cwd=team,
        capture_output=True,
        encoding="utf-8",
        errors="replace",
        timeout=120,
    )
    lines = [line for line in done.stdout.splitlines() if line.strip()]
    last = lines[-1] if lines else ""
    return {
        "exit_code": done.returncode,
        # the counts, without the time that the tests took
        "summary": last.split(" in ")[0].strip("= "),
        "output": done.stdout,
    }


def changed_files(team: Path) -> list[str]:
    """The files that the run changed, added or removed."""
    output = git(["status", "--porcelain", "--untracked-files=all"], team)
    return sorted(line[3:].strip() for line in output.splitlines() if line)


def old_imports(team: Path) -> list[str]:
    """The modules of the shop that still import the old helper."""
    return [
        name
        for name in MIGRATED
        if OLD_HELPER in (team / name).read_text(encoding="utf-8")
    ]


def plan_file(config: Path) -> tuple[str, str] | None:
    """The newest plan file of a run, as its name and its text."""
    found = sorted(
        (config / "plans").glob("*.md"), key=lambda one: one.stat().st_mtime
    )
    if not found:
        return None
    newest = found[-1]
    return f"plans/{newest.name}", newest.read_text(encoding="utf-8")


def plan_names(text: str) -> list[str]:
    """The modules of the migration that a plan names."""
    return [name for name in MIGRATED if Path(name).name in text]


def make_run(
    spec: dict[str, Any], work: Path, env: dict[str, str], plan: str
) -> dict[str, Any]:
    """One run: a fresh copy, one command, then the files and the tests."""
    place = work / spec["name"]
    place.mkdir()
    config = place / "config"
    config.mkdir()
    team = copy_shop(place)
    before = run_tests(team)
    prompt = spec["prompt"].format(trace=before["output"].strip(), plan=plan)
    done = subprocess.run(
        [str(claude_code()), *command(prompt, spec["mode"])[1:]],
        cwd=team,
        env={**env, "CLAUDE_CONFIG_DIR": str(config)},
        capture_output=True,
        encoding="utf-8",
        errors="replace",
        timeout=TIMEOUT_SECONDS,
    )
    try:
        result = json.loads(done.stdout)
    except ValueError:
        result = None
    changed = changed_files(team)
    after = run_tests(team)
    kept_plan = plan_file(config) if spec["mode"] == "plan" else None
    run = {
        "kind": "live run",
        "date": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "command": COMMAND,
        "system": platform.system(),
        "python": platform.python_version(),
        "sdk": claude_agent_sdk.__version__,
        "claude_code": review_runs.claude_code_version(team, config),
        "model": review_runs.model_of(result),
        "name": spec["name"],
        "task": spec["task"],
        "mode": spec["mode"],
        "command_line": command_line(spec["mode"]),
        "prompt": prompt,
        "tool_calls": tool_calls(config),
        "exit_code": done.returncode,
        "result": result,
        "stderr": done.stderr.strip(),
        "changed": changed,
        "tests_before": before["summary"],
        "tests_after": after["summary"],
        "old_imports": old_imports(team),
        "plan_file": kept_plan[0] if kept_plan else None,
        "plan": kept_plan[1] if kept_plan else "",
    }
    run["checks"] = checks_of(run)
    shown = json.dumps(run)
    for form in all_forms(team):
        shown = shown.replace(form, "<copy>")
    return json.loads(scrub(shown, work))


def answer_of(run: dict[str, Any]) -> str:
    """The last text of the model."""
    return str((run["result"] or {}).get("result") or "")


def plan_of(run: dict[str, Any]) -> str:
    """The plan of a plan run: its plan file, or else its last text."""
    return run.get("plan") or answer_of(run)


def failed(run: dict[str, Any]) -> bool:
    """A run that ended with an error, or a plan run with no plan."""
    if (run["result"] or {}).get("is_error", True):
        return True
    return run["mode"] == "plan" and not plan_of(run).strip()


def checks_of(run: dict[str, Any]) -> dict[str, Any]:
    """What happened, counted by code and not by a reader."""
    changed = [name for name in run["changed"] if name.endswith(".py")]
    checks: dict[str, Any] = {
        "the run ended without an error": not (run["result"] or {}).get(
            "is_error", True
        ),
        "files that the run changed": ", ".join(run["changed"]) or "none",
    }
    if run["name"] == "bug_fix_direct":
        checks["a file other than shop/search.py changed"] = any(
            name != "shop/search.py" for name in changed
        )
        checks["the tests of the shop before the run"] = run["tests_before"]
        checks["the tests of the shop after the run"] = run["tests_after"]
    if run["mode"] == "plan":
        checks["a file of the shop changed"] = bool(run["changed"])
        checks["the plan is in the plan file of Claude Code"] = bool(
            run["plan_file"]
        )
    if run["name"] == "migration_plan":
        named = plan_names(plan_of(run))
        checks["the plan names each module that uses shop.money_v1"] = (
            f"{len(named)} of {len(MIGRATED)}"
        )
    if run["name"] == "migration_direct":
        checks["a module still imports shop.money_v1"] = bool(
            run["old_imports"]
        )
        checks["the tests of the shop before the run"] = run["tests_before"]
        checks["the tests of the shop after the run"] = run["tests_after"]
    return checks


def run_to_text(run: dict[str, Any]) -> str:
    """The run for a reader."""
    yes_no = {True: "yes", False: "no"}
    result = run["result"] or {}
    cost = result.get("total_cost_usd")
    lines = [
        f"Live run of {run['date']}: Claude Code {run['claude_code']} "
        f"inside claude-agent-sdk {run['sdk']}, model {run['model']}",
        "A real model worked on the task. Kept as it came.",
        f"Command: {run['command']}",
        f"Run: {run['name']}",
        f"The task: {run['task']}. Permission mode: {run['mode']}",
        f"The command of the run: {run['command_line']}",
        "Prompt:",
        *(f"  {line}".rstrip() for line in run["prompt"].splitlines()),
    ]
    for call in run["tool_calls"]:
        values = call["input"] or {}
        what = values.get("file_path") or values.get("pattern") or ""
        lines.append(f"Claude Code, tool call: {call['tool']} {what}".rstrip())
    lines.append(
        f"Result: subtype={result.get('subtype')}, "
        f"is_error={result.get('is_error')}, "
        f"num_turns={result.get('num_turns')}, total_cost_usd="
        f"{'none' if cost is None else f'{float(cost):.2f}'}, "
        f"exit code {run['exit_code']}"
    )
    if run["mode"] == "plan":
        lines.append(f"The plan file of Claude Code: {run['plan_file']}")
        lines.extend(f"  {line}".rstrip() for line in run["plan"].splitlines())
    lines.append("The answer of the model:")
    lines.extend(f"  {line}".rstrip() for line in answer_of(run).splitlines())
    for name, value in run["checks"].items():
        shown = yes_no[value] if isinstance(value, bool) else value
        lines.append(f"Check: {name}: {shown}")
    return "\n".join(lines) + "\n"


def keep(run: dict[str, Any]) -> str:
    """Keep the two files of a run, and return its text."""
    text = run_to_text(run)
    kept = json.dumps(run, indent=2, ensure_ascii=False) + "\n"
    FOLDER.mkdir(parents=True, exist_ok=True)
    name = f"step5_{run['name']}"
    (FOLDER / f"{name}.json").write_text(kept, encoding="utf-8")
    (FOLDER / f"{name}.txt").write_text(text, encoding="utf-8")
    home = Path.home()
    if str(home) in kept or home.as_posix() in kept:
        print(f"WARNING: {name} holds a path of this computer.")
    return text


def main(names: list[str]) -> int:
    """Make the runs of step 5, or the runs that names give."""
    sys.stdout.reconfigure(errors="replace")  # type: ignore[union-attr]
    environ = dict(os.environ)
    problem = review_runs.problem_before(environ)
    if problem is not None:
        print(problem)
        return 1
    env = review_runs.run_environment(Path(tempfile.gettempdir()))
    wanted = [spec for spec in TASKS if not names or spec["name"] in names]
    work = Path(tempfile.mkdtemp(prefix="eshopclaude-lab2-")).resolve()
    plan = ""
    try:
        for spec in wanted:
            if spec["name"] == "migration_direct" and not plan:
                plan = plan_of(load_kept("migration_plan"))
            run = make_run(spec, work, env, plan)
            print(keep(run))
            if failed(run):
                print(f"{spec['name']} failed, or gave no plan. Stop here.")
                return 1
            if spec["name"] == "migration_plan":
                plan = plan_of(run)
    finally:
        shutil.rmtree(work, ignore_errors=True)
    print(f"Kept: labs/lab2/recorded/ ({len(wanted)} runs)")
    return 0


def load_kept(name: str) -> dict[str, Any]:
    """A kept run of step 5."""
    path = FOLDER / f"step5_{name}.json"
    return json.loads(path.read_text(encoding="utf-8"))


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
```

## Step A6: the tests

### `tests/lab2_team_setup/test_lab2.py` (exact content)

```python
"""Lab 2: its step files, the shop of step 5, and the commands of the runs."""

import os
import re
import shutil
import subprocess
import sys

import pytest

from eshopclaude.lab2_team_setup import live_run
from eshopclaude.lab2_team_setup.live_run import (
    MIGRATED,
    ROOT,
    TASKS,
    WORKSPACE,
)

LAB = ROOT / "labs" / "lab2"
STEPS = [
    "step1_project_claude_md.md",
    "step2_path_rules.md",
    "step3_forked_skill.md",
    "step4_mcp_servers.md",
    "step5_plan_or_direct.md",
]
NAMED = re.compile(r"`((?:team-setup|scripted|labs|src)/[^`\s]+)`")


def test_the_readme_names_the_five_steps():
    text = (LAB / "README.md").read_text(encoding="utf-8")
    for number, name in enumerate(STEPS, start=1):
        assert f"| {number} | `{name}` |" in text
        assert (LAB / name).is_file()


@pytest.mark.parametrize("name", STEPS[:4])
def test_a_step_names_files_that_exist(name):
    text = (LAB / name).read_text(encoding="utf-8")
    named = NAMED.findall(text)
    assert named, name
    for path in named:
        assert (ROOT / path).exists(), path


def test_step_five_names_the_kept_runs_and_the_tasks():
    text = (LAB / STEPS[4]).read_text(encoding="utf-8")
    for spec in TASKS:
        assert f"`{spec['name']}`" in text
        assert f"`step5_{spec['name']}.txt`" in text
        assert f"`{spec['mode']}`" in text


def run_shop_tests(folder):
    done = subprocess.run(
        [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider",
         "--tb=short", "tests"],
        cwd=folder, capture_output=True, encoding="utf-8",
        errors="replace", timeout=120,
    )
    return done.stdout


def test_the_shop_has_one_bug_with_a_clear_stack_trace(tmp_path):
    shutil.copytree(WORKSPACE, tmp_path / "shop-copy")
    output = run_shop_tests(tmp_path / "shop-copy")
    assert "1 failed, 5 passed" in output
    assert "AttributeError" in output
    # pytest writes the path with the separator of the system
    assert "shop/search.py" in output.replace("\\", "/")


def test_the_bug_is_fixed_in_one_file(tmp_path):
    copy = tmp_path / "shop-copy"
    shutil.copytree(WORKSPACE, copy)
    search = copy / "shop" / "search.py"
    text = search.read_text(encoding="utf-8")
    fixed = text.replace('product["name"].lower()',
                         '(product["name"] or "").lower()')
    assert fixed != text
    search.write_text(fixed, encoding="utf-8")
    assert "6 passed" in run_shop_tests(copy)


def test_exactly_five_modules_use_the_old_helper():
    users = sorted(
        path.relative_to(WORKSPACE).as_posix()
        for path in (WORKSPACE / "shop").glob("*.py")
        if "shop.money_v1" in path.read_text(encoding="utf-8")
    )
    assert users == sorted(MIGRATED)


def test_each_task_runs_headless_in_its_mode():
    modes = {spec["name"]: spec["mode"] for spec in TASKS}
    assert modes == {
        "bug_fix_direct": "acceptEdits",
        "migration_plan": "plan",
        "migration_direct": "acceptEdits",
        "feature_plan": "plan",
    }
    words = live_run.command("P", "plan")
    assert words[:3] == ["claude", "-p", "P"]
    assert words[words.index("--permission-mode") + 1] == "plan"
    assert "--strict-mcp-config" in words
    assert "--max-turns" in words and "--max-budget-usd" in words


def test_the_plan_check_counts_the_modules_that_a_plan_names():
    plan = "Change basket.py and catalog.py first, then shipping.py."
    assert live_run.plan_names(plan) == [
        "shop/basket.py", "shop/catalog.py", "shop/shipping.py"
    ]


def test_the_prompt_of_the_bug_holds_the_trace():
    text = TASKS[0]["prompt"].format(trace="TRACE", plan="")
    assert "TRACE" in text and "Fix the bug" in text
    carry = TASKS[2]["prompt"].format(trace="", plan="THE PLAN")
    assert carry.endswith("THE PLAN")


def test_the_plan_comes_from_the_newest_plan_file(tmp_path):
    assert live_run.plan_file(tmp_path) is None
    plans = tmp_path / "plans"
    plans.mkdir()
    old = plans / "first-try.md"
    old.write_text("Old plan.\n", encoding="utf-8")
    new = plans / "second-try.md"
    new.write_text("New plan.\n", encoding="utf-8")
    later = old.stat().st_mtime + 10
    os.utime(new, (later, later))
    assert live_run.plan_file(tmp_path) == ("plans/second-try.md",
                                            "New plan.\n")


def test_a_plan_run_without_a_plan_or_with_an_error_failed():
    def run(mode, is_error=False, plan="", answer=""):
        return {"mode": mode, "plan": plan,
                "result": {"is_error": is_error, "result": answer}}

    assert live_run.failed({"mode": "plan", "plan": "", "result": None})
    assert live_run.failed(run("acceptEdits", is_error=True))
    assert live_run.failed(run("plan", answer="  "))
    assert not live_run.failed(run("plan", plan="1. Change basket.py"))
    assert not live_run.failed(run("plan", answer="The plan: ..."))
    assert not live_run.failed(run("acceptEdits", answer="Done."))
    assert live_run.plan_of(run("plan", plan="FILE", answer="TEXT")) == "FILE"
    assert live_run.plan_of(run("plan", answer="TEXT")) == "TEXT"
```

### `tests/lab2_team_setup/test_kept_runs.py` (exact content)

```python
"""The four kept live runs of step 5 of lab 2, as they came."""

import json

import pytest

from eshopclaude.lab2_team_setup import live_run
from eshopclaude.lab2_team_setup.live_run import FOLDER, TASKS

VERSIONS = "Claude Code 2.1.353 inside claude-agent-sdk 0.2.200"


def kept(name):
    run = json.loads(
        (FOLDER / f"step5_{name}.json").read_text(encoding="utf-8")
    )
    text = (FOLDER / f"step5_{name}.txt").read_text(encoding="utf-8")
    return run, text


@pytest.mark.parametrize("spec", TASKS, ids=[t["name"] for t in TASKS])
def test_a_run_is_kept_as_it_came(spec):
    run, text = kept(spec["name"])
    assert run["kind"] == "live run"
    assert run["mode"] == spec["mode"]
    assert run["command_line"] == live_run.command_line(spec["mode"])
    assert text == live_run.run_to_text(run)
    assert live_run.checks_of(run) == run["checks"]
    assert VERSIONS in text.splitlines()[0]
    assert "sk-ant" not in text


@pytest.mark.parametrize("name", ["migration_plan", "feature_plan"])
def test_plan_mode_changed_no_file_of_the_shop(name):
    run, _ = kept(name)
    assert run["changed"] == []
    assert run["checks"]["a file of the shop changed"] is False
    assert live_run.plan_of(run).strip()
    assert not live_run.failed(run)


def test_the_migration_was_carried_out_from_the_kept_plan():
    plan, _ = kept("migration_plan")
    carried, _ = kept("migration_direct")
    assert carried["prompt"].endswith(live_run.plan_of(plan))
    assert not live_run.failed(carried)


def test_the_bug_fix_started_from_the_failing_test():
    run, _ = kept("bug_fix_direct")
    assert run["tests_before"].startswith("1 failed, 5 passed")
    assert "AttributeError" in run["prompt"]
```

## Step A7: build and test without the kept runs

```text
python -m compileall -q src
python -m pytest -q --deselect tests/lab2_team_setup/test_kept_runs.py
```

The second command must end with `724 passed, 8 deselected`. **If a test fails, do not weaken the test and do not change a block "exact content".** Stop, and tell me the name of the test and its error.

## Step A8: stop

Do not commit. Do not start the live runs: I start them in my own terminal. Tell me, in a few lines: the files that you created, the last line of the test run, anything that differs from this prompt, and then this sentence: **"Phase A is done. Make the live runs now, then tell me to do phase B."**

# Phase B: after my live runs

I start phase B with the words "The live runs are done. Do phase B." Then:

## Step B1: look at the kept runs

The folder `labs/lab2/recorded/` now holds 8 files, a `.txt` and a `.json` file for each of the four runs of step 5 (`step5_bug_fix_direct`, `step5_migration_plan`, `step5_migration_direct`, `step5_feature_plan`). Read the text files. Do not change them, and do not change the JSON files.

Check three things, and stop and tell me if one does not hold:

1. No file under `labs/lab2/recorded/` holds anything that looks like a key or a token, or a path of this computer (for example the name of my user folder, or a drive letter with a backslash).
2. The first line of each text file names `Claude Code 2.1.353 inside claude-agent-sdk 0.2.200`. If it names other versions, tell me both versions, and go on only when I say so.
3. What the model did is not planned. These lines must hold:

```text
step5_migration_plan:  Check: a file of the shop changed: no
step5_feature_plan:    Check: a file of the shop changed: no
step5_bug_fix_direct:  Check: the tests of the shop before the run: 1 failed, 5 passed
```

In plan mode, Claude Code tells the model to write its plan into a plan file of its configuration folder. The line `The plan file of Claude Code:` names that file, and the lines under it are the plan. If it says `None`, the model gave its plan only as its answer: tell me.

The other lines `Check:` can be any value. Copy them all for me in step B5.

## Step B2: all tests

```text
python -m compileall -q src
python -m pytest -q
```

It must end with `732 passed`. **If a test of the kept runs fails, do not change the kept files and do not weaken the test.** Stop. Tell me which test failed, and copy the text file of that run for me.

## Step B3: the README files

1. In `README.md`, add one row at the end of the table "Checkpoints", right after the row of `s09-ci-review`:

```text
| `lab2-team-setup` | Lab 2: Claude Code for the team, as five written steps: four with the kept scripted runs of Sections 7 and 8, and plan mode against direct execution on a small shop, with four kept live runs |
```

2. In `README.md`, add one row to the table "Folders", right after the row of `src/eshopclaude/lab1_support_agent/`:

```text
| `src/eshopclaude/lab2_team_setup/` | Lab 2: the script of the live runs of step 5 |
```

3. In `README.md`, in the table "Folders", change the words "Lab 1 is the support agent with escalation" to "Lab 1 is the support agent with escalation, and lab 2 the team setup of Claude Code".

4. In `prompts/README.md`, add one row to the table, right after the row of `19_ce06-second-review-run.md`:

```text
| `20_lab2-team-setup.md` | `lab2-team-setup` | Lab 2: five written steps, the small shop of step 5, the script of its live runs, four kept live runs and their tests |
```

5. In `live/README.md`, add one row to the table, right after the row of `../labs/lab1/recorded/`:

```text
| `../labs/lab2/recorded/` | Lab 2: step 5, plan mode or direct execution, four runs | `python -m eshopclaude.lab2_team_setup.live_run` |
```

## Step B4: keep the output, commit and tag

Create `test-runs/lab2-team-setup.txt` with: the date and time, the output of `python --version`, the versions of `claude_agent_sdk` and of `mcp`, and the two commands of step B2, each with its exit code and its full output, as this computer printed it.

```text
git add -A
git status --short
git commit -m "lab2-team-setup: lab 2 as five written steps, a small shop for step 5, the script of its live runs and four kept live runs"
git tag lab2-team-setup
```

Before the commit, `git status --short` must list the files of this prompt, the kept runs, `test-runs/lab2-team-setup.txt`, the changed README files and `prompts/20_lab2-team-setup.md`. Do not push.

## Step B5: report

Tell me, in a few lines: the last line of the test run, the output of `git log --oneline -3` and of `git tag`, every line `Check:` of the kept text files, and anything that did not go as this prompt says.

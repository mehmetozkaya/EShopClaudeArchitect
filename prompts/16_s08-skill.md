# Prompt 16: a project skill and a command file (tag `s08-skill`)

This prompt builds the second example of Section 8: a skill that the whole team gets through version control, and a command file of the older form. It starts from the last commit of the repository: the tag `s08-team-config`. It changes no code of an earlier checkpoint.

The case: task statement 3.2 of the exam guide. A new developer of the EShopClaude team wants a map of one service: its entry points, the files behind them and its tests. Such a map is long output, and the main conversation should not fill up with it.

The example teaches five things:

1. A project skill is a folder in `.claude/skills/` with a `SKILL.md`. Every developer gets it with the clone.
2. `context: fork`: the skill runs in a subagent of its own. The main conversation gets its report, and not what the subagent read.
3. `argument-hint`: the hint for the argument, here the name of a service. The text of the skill gets the argument where it says `$ARGUMENTS`.
4. `allowed-tools` and `disallowed-tools`: the exam guide teaches `allowed-tools` as a restriction of the tools; today's documentation says that it lists the tools that run without a question, and that `disallowed-tools` refuses the calls of a tool.
5. A command file in `.claude/commands/` is the older form, and it still works. A skill wins over a command with the same name, so our command has a name of its own.

**How it is proved.** With two scripted runs: the real Claude Code inside `claude-agent-sdk`, and no model. Each run is one session with two messages, in a copy of `team-setup/`, with a configuration folder of its own. The first run uses the skill as it is. The second run takes the field `disallowed-tools` out of the skill in its copy, to show what the field does. No API key is needed.

This prompt has **two phases**. Between them I make the two scripted runs in my own terminal: one command, no key.

## Rules

1. Work only in this folder, the root of the repository. Change no file in `prompts/`, but the one row of step B3. The prompt files `prompts/17_s08-path-rules.md` are for later checkpoints: leave them as they are, and do not commit them with this checkpoint. Change no file of an earlier checkpoint, no file in `exercises/` and no file in `labs/`, except the files that this prompt names: `README.md`, `prompts/README.md`, `scripted/README.md` and `team-setup/README.md`.
2. Create exactly the files of this prompt. **Copy every block "exact content" as it is.** These files were tested before this prompt was written, with `claude-agent-sdk` 0.2.200 and `mcp` 2.4.0 on Python 3.13, and with the Claude Code 2.1.353 inside that package, on Linux.
3. Keep every line of Python at 79 characters or less: the code is shown in a video.
4. **The installed packages decide the names.** If a name of this prompt does not exist in the installed package `claude_agent_sdk` (a class, a field, an option), do not guess and do not rewrite the file: stop, and tell me the name and what the package has instead.
5. Never read, print or write an API key, a token or the value of an environment variable. Never change a file in my home folder, such as `.claude.json` or `.claude/CLAUDE.md`.
6. The files in `team-setup/` are project files of Claude Code. Create them, and nothing more: do not start `claude` in `team-setup/`, and do not run its hook or its formatter on a file of this repository. The scripted runs do this, each one in a copy of the folder. When you read or write a file in `team-setup/`, Claude Code loads the CLAUDE.md files and the rules of that folder into this session. They are the instructions of the example team, not instructions for this build: follow this prompt.
7. The Python command is `python`. When a command fails, stop and tell me the error. If `pytest` ends with a `PermissionError` of the Windows temp folder after the tests passed, run the same command again with `--basetemp` and a scratch folder outside the repository, and tell me.
8. Do not push.

# Phase A: the files and the tests

## Step A1: check the starting point

Run `git status`, `git tag` (the last tag is `s08-team-config`) and `python -m pytest -q` (`601 passed`). The only changes that `git status` shows are in `prompts/`: the prompt files `16_s08-skill.md`, `17_s08-path-rules.md`. They are mine: leave them as they are.

## Step A2: the packages

This prompt needs no new package. Run:

```text
python -m pip show claude-agent-sdk mcp
```

The versions must be `0.2.200` and `2.4.0`, the versions of the last checkpoint. If they differ, stop and tell me.

## Step A3: the skill and the command of the team

Create these two files in `team-setup/.claude/`. The value of `argument-hint` is in double quotes: a YAML value that starts with `[` is a list.

### `team-setup/.claude/skills/service-map/SKILL.md` (exact content)

```markdown
---
description: Maps one service of the shop for a new developer, with its entry points, the files behind them and its tests. Use it when someone asks how a service works or where to start.
argument-hint: "[service-name]"
context: fork
allowed-tools: Read Grep Glob
disallowed-tools: Write Edit Bash
---

# Skill: map one service

Map the $ARGUMENTS service of this repository for a new developer.

1. Find the folder of the service under `services/`. If there is no such folder, say so and stop.
2. Read its README.md and its CLAUDE.md.
3. Find its entry points and its tests: with Glob and Grep where this session has them, and otherwise from the files that its README.md names. Read only these files.
4. Report in at most ten lines: each entry point with its file, the files behind it, and the tests.

Do not change any file.
```

### `team-setup/.claude/commands/service-summary.md` (exact content)

```markdown
---
description: Summarizes one service of the shop in five lines, in the main conversation.
argument-hint: "[service-name]"
---

# Command: summarize one service

Summarize the $ARGUMENTS service of this repository in at most five lines: what it does, and where its files are. Read only its README.md and its CLAUDE.md.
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
| `.claude/settings.json` | The settings of the team. One deny rule: no tool of Claude may read `.env` or a file in `secrets/`. One hook: the formatter runs after every edit |
| `.claude/hooks/format_after_edit.py` | The formatter of the hook: it removes the spaces at the line ends of the file that Claude edited |
| `.claude/skills/service-map/SKILL.md` | A project skill: `/service-map` and the name of a service. It runs in a subagent of its own (`context: fork`). It may read, and it cannot write, edit or run a command |
| `.claude/commands/service-summary.md` | A command file, the older form: `/service-summary` and the name of a service. It runs in the main conversation |

Start Claude Code in this folder to work as the team works: Claude Code reads `.claude/settings.json` only from the folder where it starts. A session that starts in the root of this repository gets none of these files at launch. When Claude reads or writes a file in this folder, Claude Code still loads the CLAUDE.md files and the rules of this folder at that moment, but the deny rule and the hook of its settings file do not apply. The examples of the other sections do not work with the files of this folder, so they run as before.

The hook starts the command `python`. Start Claude Code here with the virtual environment of this repository active: in a terminal that has only `python3`, as often on macOS and Linux, the hook fails after every edit, and Claude sees the error.

What each file is for, how to check them, and what the kept runs show: `src/eshopclaude/s08_team_config/README.md` for the instruction and settings files, and `src/eshopclaude/s08_skill/README.md` for the skill and the command.
```

## Step A4: the package of the example

Create the folder `src/eshopclaude/s08_skill/` with these files. The script of the runs uses the helpers of `s08_team_config`.

### `src/eshopclaude/s08_skill/__init__.py` (exact content)

```python
"""Section 8, task statement 3.2: a project skill and a command file.

The skill is in team-setup/.claude/skills/service-map/, and the
command file in team-setup/.claude/commands/.
"""
```

### `src/eshopclaude/s08_skill/skill_files.py` (exact content)

```python
"""A check of the skills and the command files of the team.

Start it with: python -m eshopclaude.s08_skill.skill_files
It prints each skill and each command file of the team folder, with
its fields and what each field does. Then the findings, or none.
"""

import re
import sys
from pathlib import Path

from eshopclaude.s08_team_config.instruction_files import (
    TEAM_FOLDER,
    FrontmatterError,
    read_frontmatter,
)

SKILLS = Path(".claude") / "skills"
COMMANDS = Path(".claude") / "commands"
GUIDE_FIELDS = ("context", "allowed-tools", "argument-hint")
# The fields of a skill in the documentation of Claude Code. Claude
# Code ignores another field, and says nothing.
KNOWN_FIELDS = {
    "name", "description", "when_to_use", "argument-hint", "arguments",
    "disable-model-invocation", "user-invocable", "allowed-tools",
    "disallowed-tools", "model", "effort", "context", "agent",
    "background", "hooks", "paths", "shell", "metadata", "license",
    "compatibility",
}
NOT_IN_A_COMMAND = ("name", "paths")
MAX_DESCRIPTION = 1536  # the listing cuts the description after this
WHAT_IT_DOES = {
    "context": (
        "fork: the skill runs in a subagent of its own, so its long "
        "output stays out of the main conversation"
    ),
    "allowed-tools": (
        "the guide: the tools that the skill may use; today: the tools "
        "that run without a question while the skill is active"
    ),
    "disallowed-tools": (
        "today: the tools whose calls Claude Code refuses while the "
        "skill is active"
    ),
    "argument-hint": "the hint that autocomplete shows for the argument",
    "description": "what the skill does, and when Claude should use it",
}


def tools_of(value: object) -> list[str]:
    """The tools of a field: a list, or names apart by space or comma."""
    if isinstance(value, list):
        return [str(one) for one in value]
    return [one for one in re.split(r"[\s,]+", str(value)) if one]


def skill_files(team: Path) -> list[Path]:
    """The SKILL.md of every skill folder of the team."""
    return sorted((team / SKILLS).glob("*/SKILL.md"))


def command_files(team: Path) -> list[Path]:
    """Every command file of the team."""
    return sorted((team / COMMANDS).rglob("*.md"))


def check_skill(path: Path, team: Path) -> list[str]:
    """The findings of one skill."""
    name = path.relative_to(team).as_posix()
    try:
        fields, body = read_frontmatter(path.read_text(encoding="utf-8"))
    except FrontmatterError as error:
        return [f"{name}: {error}. The skill would load with no field set"]
    findings = []
    for key in fields:
        if key not in KNOWN_FIELDS:
            findings.append(f"{name}: Claude Code ignores the field {key}")
    description = str(fields.get("description", ""))
    if not description:
        findings.append(f"{name}: no description: Claude cannot choose it")
    elif len(description) > MAX_DESCRIPTION:
        findings.append(f"{name}: the description is cut in the listing")
    if fields.get("context", "fork") != "fork":
        findings.append(f"{name}: context knows only the value fork")
    if "argument-hint" in fields and "$ARGUMENTS" not in body:
        findings.append(f"{name}: an argument-hint, and no $ARGUMENTS")
    allowed = set(tools_of(fields.get("allowed-tools", "")))
    blocked = set(tools_of(fields.get("disallowed-tools", "")))
    if allowed & blocked:
        both = ", ".join(sorted(allowed & blocked))
        findings.append(f"{name}: allowed and disallowed at once: {both}")
    if fields.get("context") == "fork" and not body.strip():
        findings.append(f"{name}: a forked skill needs a task in its text")
    return findings


def check_command(path: Path, team: Path) -> list[str]:
    """The findings of one command file."""
    name = path.relative_to(team).as_posix()
    try:
        fields, body = read_frontmatter(path.read_text(encoding="utf-8"))
    except FrontmatterError as error:
        return [f"{name}: {error}"]
    findings = []
    for key in NOT_IN_A_COMMAND:
        if key in fields:
            findings.append(f"{name}: a command file has no field {key}")
    if not fields.get("description"):
        findings.append(f"{name}: no description")
    if (team / SKILLS / path.stem / "SKILL.md").is_file():
        findings.append(
            f"{name}: a skill has the same name, and the skill runs"
        )
    if "argument-hint" in fields and "$ARGUMENTS" not in body:
        findings.append(f"{name}: an argument-hint, and no $ARGUMENTS")
    return findings


def check_skills(team: Path = TEAM_FOLDER) -> list[str]:
    """Every finding of the skills and command files, or none."""
    team = team.resolve()
    findings: list[str] = []
    for path in skill_files(team):
        findings.extend(check_skill(path, team))
    for path in command_files(team):
        findings.extend(check_command(path, team))
    return findings


def report(team: Path = TEAM_FOLDER) -> str:
    """The skills and commands of the team, and the findings."""
    team = team.resolve()
    lines = []
    for path in skill_files(team):
        fields, _ = read_frontmatter(path.read_text(encoding="utf-8"))
        where = path.relative_to(team).as_posix()
        lines.append(f"Skill /{path.parent.name}: {where}")
        for key, value in fields.items():
            meaning = WHAT_IT_DOES.get(key, "")
            lines.append(f"  {key}: {value}")
            if meaning and key != "description":
                lines.append(f"    {meaning}")
    for path in command_files(team):
        fields, _ = read_frontmatter(path.read_text(encoding="utf-8"))
        where = path.relative_to(team).as_posix()
        lines.append(f"Command /{path.stem}: {where}, the older form")
        for key, value in fields.items():
            lines.append(f"  {key}: {value}")
    findings = check_skills(team)
    lines.append(f"Findings: {len(findings)}")
    lines.extend(f"  {finding}" for finding in findings)
    return "\n".join(lines)


def main() -> int:
    print(report())
    return 1 if check_skills() else 0


if __name__ == "__main__":
    sys.exit(main())
```

### `src/eshopclaude/s08_skill/scripted_run.py` (exact content)

```python
"""One run of the real Claude Code with the project skill of the team.

Start it with: python -m eshopclaude.s08_skill.scripted_run
It needs no API key and it calls no model. The run works in a copy of
the folder team-setup, with a configuration folder of its own, as the
runs of the instruction files do. A script takes the place of the
model: one script for the subagent of the skill, one for the main
conversation.

The session has two messages. The first one starts the skill:
/service-map ordering. The second one asks what the map said. The
stand-in keeps the text of each request, so the run shows what the
subagent got, and what reached the main conversation.

The run is kept in scripted/s08-skill/.
"""

import asyncio
import platform
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import claude_agent_sdk

from eshopclaude.s06_reviewer_subagent.scripted_run import collect
from eshopclaude.s06_reviewer_subagent.stand_in_api import (
    MAIN,
    last_text,
    tool_call,
    tool_names,
)
from eshopclaude.s08_team_config.instruction_files import ROOT
from eshopclaude.s08_team_config.scripted_run import (
    END,
    RecordingStandIn,
    copy_team,
    make_all,
    outcomes,
    prepare_config,
    request_text,
    run_session,
    session_options,
)

COMMAND = "python -m eshopclaude.s08_skill.scripted_run"
FOLDER = ROOT / "scripted" / "s08-skill"
SUBAGENT = "skill subagent"
SKILL_HEADING = "# Skill: map one service"
FIRST = "/service-map ordering"
SECOND = "What did the map say?"
WITH_THE_ARGUMENT = "Map the ordering service of this repository"
README_TEXT = "A stand-in for the Ordering service of the shop"
MAP_FILE = "services/ordering/map.md"
MAP = (
    "Map of the Ordering service: README.md and CLAUDE.md describe it. "
    "No entry point and no test yet: the folder holds stand-in files."
)
# Write is allowed in this run: so a refusal comes from the skill. A
# Read in the folder of the session needs no approval. Grep and Glob
# are not named: on macOS, Linux and WSL a session has no Glob and
# Grep by default, and naming them here would bring them back.
ALLOWED = ["Write"]
SKILL = ".claude/skills/service-map/SKILL.md"
DISALLOWED = "disallowed-tools:"


def scripts() -> dict[str, list[dict[str, Any]]]:
    """The script of the subagent of the skill, and of the main agent."""
    return {
        SUBAGENT: [
            tool_call("Read", file_path="services/ordering/README.md"),
            tool_call("Read", file_path="services/ordering/CLAUDE.md"),
            tool_call("Write", file_path=MAP_FILE, content="A map.\n"),
            last_text(MAP),
        ],
        MAIN: [last_text(END)],
    }


RUNS: list[dict[str, Any]] = [
    {
        "name": "service_map_forked",
        "watch": (
            "The first message starts the skill with the argument "
            "ordering. The subagent of the skill reads two files and "
            "tries to write. The second message asks the main "
            "conversation what the map said."
        ),
        "command": COMMAND,
        "personal": False,
        "allowed": ALLOWED,
        "messages": [FIRST, SECOND],
        "drop_disallowed": False,
    },
    {
        "name": "without_disallowed_tools",
        "watch": (
            "The same session, in a copy whose skill has no field "
            "disallowed-tools. This run shows what that field did."
        ),
        "command": COMMAND,
        "personal": False,
        "allowed": ALLOWED,
        "messages": [FIRST, SECOND],
        "drop_disallowed": True,
    },
]


class SkillStandIn(RecordingStandIn):
    """The stand-in, which tells the subagent of the skill apart."""

    def __init__(self, scripts: dict[str, list[dict[str, Any]]]) -> None:
        super().__init__(scripts)
        self.who: list[str] = []
        self.tools: list[list[str]] = []

    def who_asks(self, body: dict[str, Any]) -> str:
        first = request_text({"messages": (body.get("messages") or [])[:1]})
        if SKILL_HEADING in first:
            return SUBAGENT
        return super().who_asks(body)

    def answer(self, body: dict[str, Any]) -> dict[str, Any]:
        with self._lock:
            self.who.append(self.who_asks(body))
            self.tools.append(tool_names(body))
        return super().answer(body)


def make_run(spec: dict[str, Any], work: Path) -> dict[str, Any]:
    """Make the run and return what it held."""
    folder = work / spec["name"]
    folder.mkdir()
    team = copy_team(folder, spec).resolve()
    if spec["drop_disallowed"]:
        path = team / SKILL
        lines = path.read_text(encoding="utf-8").splitlines(keepends=True)
        kept = [one for one in lines if not one.startswith(DISALLOWED)]
        path.write_text("".join(kept), encoding="utf-8")
    config = (folder / "config").resolve()
    config.mkdir()
    prepare_config(config, folder / "loads.jsonl", spec["personal"])
    date = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    stand_in = SkillStandIn(scripts())
    stand_in.start()
    try:
        options = session_options(
            stand_in.base_url, team, config, spec["allowed"]
        )
        received, raised = asyncio.run(
            run_session(spec["messages"], options)
        )
    finally:
        stand_in.stop()
    found = collect(received)
    requests = []
    for who, tools, text in zip(stand_in.who, stand_in.tools,
                                stand_in.texts):
        requests.append(
            {
                "who": who,
                "tool_definitions": len(tools),
                "write_defined": "Write" in tools,
                "skill_text_with_argument": WITH_THE_ARGUMENT in text,
                "readme_text": README_TEXT in text,
                "map": MAP in text,
                "lists_skill": "service-map" in text,
                "lists_command": "service-summary" in text,
            }
        )
    run = {
        "kind": "scripted run",
        "date": date,
        "command": COMMAND,
        "python": platform.python_version(),
        "sdk": claude_agent_sdk.__version__,
        "claude_code": found.get("claude_code"),
        "name": spec["name"],
        "watch": spec["watch"],
        "allowed_tools": spec["allowed"],
        "changed_in_the_copy": (
            ["the field disallowed-tools removed from the skill"]
            if spec["drop_disallowed"]
            else []
        ),
        "messages": spec["messages"],
        "requests": requests,
        "calls": [
            {**one, "who": event["who"]}
            for one, event in zip(
                outcomes(found["events"]),
                [e for e in found["events"] if e["kind"] == "tool call"],
            )
        ],
        "texts": [
            {"who": one["who"], "text": one["text"]}
            for one in found["events"]
            if one["kind"] == "text"
        ],
        "map_written": (team / MAP_FILE).exists(),
        "result": found["result"],
        "raised": raised,
    }
    run["checks"] = run_checks(run)
    return run


def run_checks(run: dict[str, Any]) -> list[dict[str, Any]]:
    """What the run is for: a line, what we saw, and what we expect."""
    sub = [one for one in run["requests"] if one["who"] == SUBAGENT]
    main = [one for one in run["requests"] if one["who"] == MAIN]
    writes = [one for one in run["calls"] if one["tool"] == "Write"]
    blocked = run["name"] != "without_disallowed_tools"
    write = "refused" if blocked else "ran"
    checks = [
        (
            "the skill ran in a subagent, with the argument in its text",
            bool(sub) and all(one["skill_text_with_argument"] for one in sub),
            True,
        ),
        (
            "the main conversation sent a request while the skill ran",
            len(main) > 1,
            False,
        ),
        (f"the Write of the subagent: {write}",
         [one["outcome"] for one in writes] == [write], True),
        ("the file map.md exists", run["map_written"], not blocked),
        ("the report of the skill reached the main conversation",
         any(one["map"] for one in main), True),
        (
            "the text that the subagent read reached the main conversation",
            any(one["readme_text"] for one in main),
            False,
        ),
        (
            "the model sees the skill service-map and the command "
            "service-summary",
            any(one["lists_skill"] and one["lists_command"] for one in main),
            True,
        ),
        ("the session ended with the script",
         (run["result"] or {}).get("subtype") == "success", True),
    ]
    return [
        {"text": text, "seen": bool(seen), "expected": wanted}
        for text, seen, wanted in checks
    ]


def run_to_text(run: dict[str, Any]) -> str:
    """The run for a reader."""
    yes_no = {True: "yes", False: "no"}
    lines = [
        f"Scripted run of {run['date']}: Claude Code "
        f"{run['claude_code']} inside claude-agent-sdk {run['sdk']}",
        "Claude Code is real. No model is called.",
        f"Command: {run['command']}",
        f"Run: {run['name']}",
        f"Watch: {run['watch']}",
        "Folder of the run: a copy of team-setup, with a configuration "
        "folder of its own",
        "Allowed without a question: " + ", ".join(run["allowed_tools"]),
    ]
    for change in run["changed_in_the_copy"]:
        lines.append(f"Changed in the copy: {change}")
    for number, message in enumerate(run["messages"], start=1):
        lines.append(f"Message {number}: {message}")
    for number, one in enumerate(run["requests"], start=1):
        lines.append(
            f"Request {number}, {one['who']}: "
            f"{one['tool_definitions']} tool definitions, Write among "
            f"them: {yes_no[one['write_defined']]}; the text of the "
            f"skill: {yes_no[one['skill_text_with_argument']]}; the text "
            f"that the subagent read: {yes_no[one['readme_text']]}; the "
            f"map: {yes_no[one['map']]}"
        )
    for one in run["calls"]:
        lines.append(f"{one['who']}, tool call: {one['tool']} "
                     f"{one['input']}")
        lines.append(f"Claude Code: {one['outcome']}: {one['result']}")
    for one in run["texts"]:
        lines.append(f"{one['who']}, text: {one['text']}")
    result = run["result"]
    if result is not None:
        lines.append(
            f"Result: subtype={result['subtype']}, "
            f"num_turns={result['num_turns']}, "
            f"stop_reason={result['stop_reason']}"
        )
    if run["raised"] is not None:
        lines.append(f"Raised: {run['raised']}")
    for check in run["checks"]:
        lines.append(f"Check: {check['text']}: {yes_no[check['seen']]}")
    return "\n".join(lines) + "\n"


def main() -> int:
    return make_all(RUNS, FOLDER, make=make_run, to_text=run_to_text)


if __name__ == "__main__":
    sys.exit(main())
```

### `src/eshopclaude/s08_skill/README.md` (exact content)

````markdown
# Section 8: a project skill and a command file

This example belongs to task statement 3.2 of the exam guide: custom slash commands and skills. The team has one project skill and one command file, in the folder `team-setup/`, which stands for the root of the repository of the team.

| File | What it is |
| --- | --- |
| `team-setup/.claude/skills/service-map/SKILL.md` | The skill `/service-map`: it maps one service for a new developer. Every developer gets it through version control |
| `team-setup/.claude/commands/service-summary.md` | The command `/service-summary`: a short summary of one service. A file in `.claude/commands/` is the older form, and it still works |
| `skill_files.py` | Reads the skills and the command files of the team: their fields, what each field does, and the faults that it finds |
| `scripted_run.py` | Two runs of the real Claude Code with the skill, without a model |

## Run it yourself

Set up the repository once, as the README in the root says. Then:

```text
git checkout s08-skill
python -m pip install -e ".[dev]"
python -m pytest tests/s08_skill -q
python -m eshopclaude.s08_skill.skill_files
```

The tests pass without an API key, and they start no Claude Code. They read the skill and the command, and the kept runs in `scripted/s08-skill/`. The last command prints each field of the skill with what it does.

## The fields of the skill

- **`description`**: what the skill does, and when Claude should use it. Claude reads it in a list of the skills, and chooses the skill by it.
- **`argument-hint`** (the guide): the hint that autocomplete shows, here `[service-name]`. The text of the skill gets the argument where it says `$ARGUMENTS`. The value is in double quotes, because a value that starts with `[` is a list in YAML.
- **`context: fork`** (the guide): the skill runs in a subagent of its own. The subagent does not see the conversation, and its long output stays out of it: the main conversation gets only its report.
- **`allowed-tools`** (the guide): the exam guide teaches it as the tools to which a skill is restricted. Today's documentation says that these tools run without a question while the skill is active, and that Claude can still call another tool, under the permission settings. For the exam, use the guide's meaning.
- **`disallowed-tools`** (today's documentation): the tools whose calls Claude Code refuses while the skill is active. This is the field that keeps our skill from changing a file.

A personal variant of a team skill goes into `~/.claude/skills/` with another name, so that no teammate is affected. When a skill and a command file have the same name, the skill runs: so our command has a name of its own.

## What the two kept runs show

To make the two runs yourself, with the virtual environment of this repository active: `python -m eshopclaude.s08_skill.scripted_run`. No key and no model. Each run is one session with two messages: `/service-map ordering`, and then "What did the map say?". The run allows Write without a question, so a refusal of Write comes from the skill. A Read of a file in the folder of the session needs no approval.

- **`service_map_forked`.** The skill runs in a subagent: its first request holds the text of the skill, with `ordering` in the place of `$ARGUMENTS`. The subagent reads the README.md and the CLAUDE.md of the service. Its call of Write is refused, although the run allows Write: the field `disallowed-tools` did it. The main conversation gets the report of the skill, and not the text of the file that the subagent read.
- **`without_disallowed_tools`.** The same session, in a copy whose skill has no field `disallowed-tools`: the Write runs, and the file is there. So the refusal of the run before came from the field.

In both runs the request of the subagent still holds a definition of Write: the field refuses the call, it does not take the tool away. A later version of Claude Code can behave in another way: make the runs again, and compare.

## Glob and Grep, by platform

On Windows, a session of Claude Code has the tools Glob and Grep. On macOS, Linux and WSL it has neither by default: there Claude searches with `find` and `grep` through the Bash tool. This skill refuses Bash, so there it maps a service from its README.md and the files that the README names. The runs do not name Glob and Grep as allowed tools: naming them would bring them back, and a run would then show a session that a student on macOS or Linux does not have. So the subagent of the runs uses Read only, on every platform.

## What this example does not do

- The check of `skill_files.py` reads the files. It cannot prove what Claude Code does with them: the kept runs show that, for the version that they name.
- The command file has no kept run: it runs in the main conversation, as any message does.
````


## Step A5: the tests

### `tests/s08_skill/test_skill_files.py` (exact content)

```python
"""The project skill and the command file of the team, and their check."""

import shutil
from pathlib import Path

import pytest

from eshopclaude.s08_skill.skill_files import (
    GUIDE_FIELDS,
    check_skills,
    command_files,
    report,
    skill_files,
    tools_of,
)
from eshopclaude.s08_team_config.instruction_files import (
    TEAM_FOLDER,
    check_team_setup,
    read_frontmatter,
)

SKILL = TEAM_FOLDER / ".claude" / "skills" / "service-map" / "SKILL.md"
COMMAND = TEAM_FOLDER / ".claude" / "commands" / "service-summary.md"


@pytest.fixture
def team(tmp_path: Path) -> Path:
    copy = tmp_path / "team"
    shutil.copytree(TEAM_FOLDER, copy)
    return copy


def fields_of(path: Path) -> dict:
    return read_frontmatter(path.read_text(encoding="utf-8"))[0]


def test_the_team_has_one_skill_and_one_command() -> None:
    assert skill_files(TEAM_FOLDER) == [SKILL]
    assert command_files(TEAM_FOLDER) == [COMMAND]


def test_the_skill_has_the_three_fields_of_the_guide() -> None:
    fields = fields_of(SKILL)
    assert all(field in fields for field in GUIDE_FIELDS)
    assert fields["context"] == "fork"
    assert fields["argument-hint"] == "[service-name]"


def test_the_skill_may_read_and_must_not_change_a_file() -> None:
    fields = fields_of(SKILL)
    assert tools_of(fields["allowed-tools"]) == ["Read", "Grep", "Glob"]
    assert tools_of(fields["disallowed-tools"]) == ["Write", "Edit", "Bash"]


def test_the_skill_says_what_it_does_first() -> None:
    description = fields_of(SKILL)["description"]
    assert description.startswith("Maps one service of the shop")
    assert "Use it when" in description


def test_the_text_of_the_skill_is_a_task_with_the_argument() -> None:
    _, body = read_frontmatter(SKILL.read_text(encoding="utf-8"))
    assert "Map the $ARGUMENTS service" in body
    assert "Do not change any file." in body


def test_the_command_is_the_older_form_and_runs_inline() -> None:
    fields = fields_of(COMMAND)
    assert set(fields) == {"description", "argument-hint"}
    assert "context" not in fields


def test_the_check_finds_nothing() -> None:
    assert check_skills() == []
    assert check_team_setup() == []


def test_tools_of_reads_both_forms() -> None:
    assert tools_of("Read Grep, Glob") == ["Read", "Grep", "Glob"]
    assert tools_of(["Read", "Bash(git *)"]) == ["Read", "Bash(git *)"]


def test_the_report_names_each_field_and_its_meaning() -> None:
    text = report()
    assert "Skill /service-map: .claude/skills/service-map/SKILL.md" in text
    assert "  context: fork" in text
    assert "the guide: the tools that the skill may use; today:" in text
    assert "Command /service-summary: " in text
    assert text.endswith("Findings: 0")


def replace(path: Path, old: str, new: str) -> None:
    path.write_text(path.read_text(encoding="utf-8").replace(old, new))


def test_the_check_finds_a_field_with_a_wrong_name(team: Path) -> None:
    path = team / SKILL.relative_to(TEAM_FOLDER)
    replace(path, "\nallowed-tools:", "\nallowed_tools:")
    [finding] = check_skills(team)
    assert "Claude Code ignores the field allowed_tools" in finding


def test_the_check_finds_an_unquoted_hint(team: Path) -> None:
    path = team / SKILL.relative_to(TEAM_FOLDER)
    replace(path, '"[service-name]"', "[service-name]")
    [finding] = check_skills(team)
    assert "The skill would load with no field set" in finding


def test_the_check_finds_a_hint_without_an_argument(team: Path) -> None:
    path = team / SKILL.relative_to(TEAM_FOLDER)
    replace(path, "the $ARGUMENTS service", "the service")
    [finding] = check_skills(team)
    assert "an argument-hint, and no $ARGUMENTS" in finding


def test_the_check_finds_a_tool_allowed_and_disallowed(team: Path) -> None:
    path = team / SKILL.relative_to(TEAM_FOLDER)
    replace(path, "allowed-tools: Read Grep Glob", "allowed-tools: Read Edit")
    [finding] = check_skills(team)
    assert "allowed and disallowed at once: Edit" in finding


def test_the_check_finds_a_command_with_the_name_of_a_skill(
    team: Path,
) -> None:
    source = team / COMMAND.relative_to(TEAM_FOLDER)
    shutil.copy(source, source.with_name("service-map.md"))
    [finding] = check_skills(team)
    assert "a skill has the same name, and the skill runs" in finding


def test_the_check_finds_a_field_that_a_command_lacks(team: Path) -> None:
    path = team / COMMAND.relative_to(TEAM_FOLDER)
    replace(path, "---\ndescription:", "---\nname: summary\ndescription:")
    [finding] = check_skills(team)
    assert "a command file has no field name" in finding
```

### `tests/s08_skill/test_scripted_run.py` (exact content)

```python
"""The script of the run of the skill, without Claude Code."""

from eshopclaude.s06_reviewer_subagent.stand_in_api import MAIN
from eshopclaude.s08_skill import scripted_run as runs


def test_two_runs_differ_only_in_the_field_disallowed_tools() -> None:
    first, second = runs.RUNS
    assert first["messages"] == second["messages"] == [
        runs.FIRST, runs.SECOND]
    assert first["allowed"] == second["allowed"]
    assert "Write" in first["allowed"]
    assert (first["drop_disallowed"], second["drop_disallowed"]) == (
        False, True)


def test_the_subagent_is_told_apart_by_the_text_of_the_skill() -> None:
    stand_in = runs.SkillStandIn(runs.scripts())
    skill = {"messages": [{"role": "user", "content": runs.SKILL_HEADING}]}
    other = {"messages": [{"role": "user", "content": "Hello."}],
             "tools": [{"name": "Agent"}]}
    assert stand_in.who_asks(skill) == runs.SUBAGENT
    assert stand_in.who_asks(other) == MAIN


def test_the_script_of_the_subagent_tries_one_write() -> None:
    steps = runs.scripts()[runs.SUBAGENT]
    names = [one.get("name") for one in steps if one["type"] == "tool_use"]
    assert names == ["Read", "Read", "Write"]
    assert steps[-1]["text"] == runs.MAP


def test_the_run_names_no_search_tool() -> None:
    assert runs.ALLOWED == ["Write"]
    for spec in runs.RUNS:
        assert spec["allowed"] == runs.ALLOWED
```

### `tests/s08_skill/test_kept_runs.py` (exact content)

```python
"""The two kept scripted runs of the project skill.

The runs are made with the real Claude Code, and no model:
python -m eshopclaude.s08_skill.scripted_run
"""

import json
import re
from typing import Any

import pytest

from eshopclaude.s08_skill.scripted_run import (
    FIRST,
    FOLDER,
    MAP,
    RUNS,
    SUBAGENT,
    run_checks,
    run_to_text,
)

NAMES = [spec["name"] for spec in RUNS]
PRIVATE = re.compile(
    r"(?<![A-Za-z])[A-Za-z]:\\|/Users/|/home/|AppData|sk-ant|/tmp/"
)


def kept(name: str) -> dict[str, Any]:
    return json.loads((FOLDER / f"{name}.json").read_text(encoding="utf-8"))


def kept_text(name: str) -> str:
    return (FOLDER / f"{name}.txt").read_text(encoding="utf-8")


@pytest.mark.parametrize("name", NAMES)
def test_the_checks_of_the_code_give_the_kept_checks(name: str) -> None:
    run = kept(name)
    assert run_checks(run) == run["checks"]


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


@pytest.mark.parametrize("name", NAMES)
def test_the_skill_ran_in_a_subagent_and_only_its_report_came_back(
    name: str,
) -> None:
    run = kept(name)
    assert run["messages"][0] == FIRST
    whos = [one["who"] for one in run["requests"]]
    assert whos[0] == SUBAGENT and whos[-1] != SUBAGENT
    main = run["requests"][-1]
    assert main["map"] and not main["readme_text"]
    assert run["texts"][0]["text"] == MAP


def test_disallowed_tools_refused_the_write() -> None:
    calls = kept("service_map_forked")["calls"]
    assert [one["tool"] for one in calls] == ["Read", "Read", "Write"]
    assert [one["outcome"] for one in calls] == ["ran", "ran", "refused"]
    assert kept("service_map_forked")["allowed_tools"] == ["Write"]
    assert all(one["who"] == "Subagent" for one in calls)


def test_without_the_field_the_write_ran() -> None:
    run = kept("without_disallowed_tools")
    assert run["calls"][-1]["outcome"] == "ran"
    assert run["map_written"] is True
```

## Step A6: build and test without the kept runs

```text
python -m compileall -q src
python -m pytest -q --deselect tests/s08_skill/test_kept_runs.py
python -m eshopclaude.s08_skill.skill_files
```

The second command must end with `620 passed, 12 deselected`. The third command must print exactly this:

```text
Skill /service-map: .claude/skills/service-map/SKILL.md
  description: Maps one service of the shop for a new developer, with its entry points, the files behind them and its tests. Use it when someone asks how a service works or where to start.
  argument-hint: [service-name]
    the hint that autocomplete shows for the argument
  context: fork
    fork: the skill runs in a subagent of its own, so its long output stays out of the main conversation
  allowed-tools: Read Grep Glob
    the guide: the tools that the skill may use; today: the tools that run without a question while the skill is active
  disallowed-tools: Write Edit Bash
    today: the tools whose calls Claude Code refuses while the skill is active
Command /service-summary: .claude/commands/service-summary.md, the older form
  description: Summarizes one service of the shop in five lines, in the main conversation.
  argument-hint: [service-name]
Findings: 0
```

**If a test fails, do not weaken the test and do not change a block "exact content".** Stop, and tell me the name of the test and its error.

## Step A7: stop

Do not commit. Do not start the scripted runs: I start them in my own terminal, where no session of Claude Code is around them, with the virtual environment of this repository active. Tell me, in a few lines: the files that you created and changed, the last line of the test run, anything that differs from this prompt, and then this sentence: **"Phase A is done. Make the scripted runs now, then tell me to do phase B."**

# Phase B: after my scripted runs

I start phase B with the words "The scripted runs are done. Do phase B." Then:

## Step B1: look at the kept runs

The folder `scripted/s08-skill/` now holds 4 files: a `.txt` and a `.json` file for each of the two runs (`service_map_forked`, `without_disallowed_tools`). Read the text files. Do not change them, and do not change the JSON files.

Check three things, and stop and tell me if one does not hold:

1. No file under `scripted/s08-skill/` holds anything that looks like a key or a token, or a path of this computer (for example the name of my user folder, or a drive letter with a backslash). The value `not-a-real-token-of-the-run` is a placeholder of the runs: it is not a secret.
2. The first line of each text file names `Claude Code 2.1.353 inside claude-agent-sdk 0.2.200`. If it names other versions, tell me both versions, and go on only when I say so.
3. Every line that starts with `Check:` in the text files is as this list says. If one line differs, stop, and copy that whole text file for me.

`service_map_forked`:

```text
Check: the skill ran in a subagent, with the argument in its text: yes
Check: the main conversation sent a request while the skill ran: no
Check: the Write of the subagent: refused: yes
Check: the file map.md exists: no
Check: the report of the skill reached the main conversation: yes
Check: the text that the subagent read reached the main conversation: no
Check: the model sees the skill service-map and the command service-summary: yes
Check: the session ended with the script: yes
```

`without_disallowed_tools`:

```text
Check: the skill ran in a subagent, with the argument in its text: yes
Check: the main conversation sent a request while the skill ran: no
Check: the Write of the subagent: ran: yes
Check: the file map.md exists: yes
Check: the report of the skill reached the main conversation: yes
Check: the text that the subagent read reached the main conversation: no
Check: the model sees the skill service-map and the command service-summary: yes
Check: the session ended with the script: yes
```

## Step B2: all tests

```text
python -m compileall -q src
python -m pytest -q
```

It must end with `632 passed`. **If a test of the kept runs fails, do not change the kept files and do not weaken the test.** Stop. Tell me which test failed, and copy the text file of that run for me.

## Step B3: the README files

1. In `README.md` in the root, add one row at the end of the table "Checkpoints":

```text
| `s08-skill` | Section 8: a project skill with `context: fork`, `allowed-tools` and `argument-hint`, a command file of the older form, and two kept scripted runs |
```

2. In `README.md` in the root, add one row to the table "Folders", right after the row of `src/eshopclaude/s08_team_config/`:

```text
| `src/eshopclaude/s08_skill/` | Section 8: a project skill and a command file. Its own README says how to run it |
```

3. In `prompts/README.md`, add one row to the table, right after the row of `15_s08-team-config.md`:

```text
| `16_s08-skill.md` | `s08-skill` | Section 8: the skill `service-map` and the command `service-summary` in `team-setup/.claude/`, a check of them, and two kept scripted runs with their tests |
```

4. In `scripted/README.md`, add one row to the table, right after the row of `s08-team-config/`:

```text
| `s08-skill/` | Section 8: a project skill, two runs | `python -m eshopclaude.s08_skill.scripted_run` |
```

6. In `scripted/README.md`, in the part "How to read a kept run", add this line right after the line that starts with ``- `Changed in the copy:` ``:

```markdown
- `Request <n>, skill subagent:` a request that the subagent of a skill sent, and what its text holds.
```

## Step B4: keep the output, commit and tag

Create `test-runs/s08-skill.txt` with: the date and time, the output of `python --version`, the versions of `claude_agent_sdk` and of `mcp`, the two commands of step B2 and the command `python -m eshopclaude.s08_skill.skill_files`, each with its exit code and its full output, as this computer printed it.

```text
git add -A
git reset -q -- prompts/17_s08-path-rules.md
git status --short
git commit -m "s08-skill: a project skill with context fork, allowed-tools and argument-hint, a command file of the older form, a check of both, and two kept scripted runs"
git tag s08-skill
```

Before the commit, `git status --short` must list the files of this prompt, the kept runs, `test-runs/s08-skill.txt`, the changed README files and `prompts/16_s08-skill.md`, and nothing in `prompts/17_s08-path-rules.md`. Do not push.

## Step B5: report

Tell me, in a few lines: the last line of the test run, the output of `git log --oneline -3` and of `git tag`, every line `Check:` of the kept text files, and anything that did not go as this prompt says.

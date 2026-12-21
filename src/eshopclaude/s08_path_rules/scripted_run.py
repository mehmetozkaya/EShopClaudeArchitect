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

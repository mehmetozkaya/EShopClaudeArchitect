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

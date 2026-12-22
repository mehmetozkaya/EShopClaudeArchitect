"""Three runs of the real Claude Code with the command of the review job.

Start it with: python -m eshopclaude.s09_ci_review.scripted_run
It needs no API key and it calls no model. Each run copies the folder
team-setup into a new work folder as a git repository, puts the first
commit of the pull request on a branch, and pipes its diff into the
command of the job, flag for flag. The Claude Code that comes inside
the package claude-agent-sdk runs it, with a configuration folder of
its own. A script takes the place of the model.

  findings_as_data: the script answers twice through the tool of the
    schema. Its first answer breaks the schema, its second one holds.
  turn_limit: the script reads the same file again and again.
  budget_limit: the script reads too, and the stand-in reports many
    tokens for each answer, so the cost grows fast.

The runs are kept in scripted/s09-ci-review/.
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

from eshopclaude.s06_reviewer_subagent import stand_in_api
from eshopclaude.s06_reviewer_subagent.scripted_run import (
    NOT_REACHED,
    OTHER_PROVIDERS,
    scrub,
)
from eshopclaude.s06_reviewer_subagent.stand_in_api import (
    MAIN,
    OTHER,
    StandIn,
    last_text,
    system_text,
    tool_call,
)
from eshopclaude.s07_mcp_config.scripted_run import (
    claude_code,
    run_environment,
)
from eshopclaude.s08_team_config.scripted_run import request_text
from eshopclaude.s09_ci_review.job import (
    CHANGED_FILE,
    ROOT,
    commit,
    copy_team,
    findings_problems,
    job,
    run_claude,
    schema,
    schema_text,
)

COMMAND = "python -m eshopclaude.s09_ci_review.scripted_run"
FOLDER = ROOT / "scripted" / "s09-ci-review"
SCHEMA_TOOL = "StructuredOutput"
WRITING_TOOLS = ("Edit", "Write", "NotebookEdit", "Bash", "PowerShell")
REVIEW_HEADING = "# Review instructions"
TEAM_HEADING = "# EShopClaude: the standards of the team"
TOKENS_PER_ANSWER = 400000

FINDING = {
    "file": CHANGED_FILE,
    "line": 13,
    "severity": "important",
    "issue": "The refund is not checked against the amount that was paid.",
    "suggested_fix": "Return an error when the refund exceeds the payment.",
    "status": "new",
}
BROKEN = {key: value for key, value in FINDING.items() if key != "status"}
READ = tool_call("Read", file_path=CHANGED_FILE)

RUNS: list[dict[str, Any]] = [
    {
        "name": "findings_as_data",
        "watch": (
            "The script answers with the tool of the schema twice. Its "
            "first finding has no status, so it breaks the schema. Its "
            "second finding is complete."
        ),
        "steps": [
            tool_call(SCHEMA_TOOL, findings=[BROKEN]),
            tool_call(SCHEMA_TOOL, findings=[FINDING]),
            last_text("done"),
        ],
        "tokens": None,
    },
    {
        "name": "turn_limit",
        "watch": (
            "The script reads the changed file again and again, and "
            "never answers with the tool of the schema."
        ),
        "steps": [READ] * 20 + [last_text("done")],
        "tokens": None,
    },
    {
        "name": "budget_limit",
        "watch": (
            "The script reads the changed file again and again. The "
            f"stand-in reports {TOKENS_PER_ANSWER} input tokens for each "
            "answer, so the cost of the run grows fast."
        ),
        "steps": [READ] * 20 + [last_text("done")],
        "tokens": TOKENS_PER_ANSWER,
    },
]

EXPECTED: dict[str, dict[str, bool]] = {
    "findings_as_data": {
        "the request holds a tool that writes or runs a command": False,
        "the request holds an MCP tool": False,
        "the request holds the tool of the schema": True,
        "REVIEW.md reached the model": True,
        "the CLAUDE.md of the team reached the model": True,
        "the first finding broke the schema, and came back as an error":
            True,
        "the result holds structured_output": True,
        "the findings follow the schema of the repository": True,
        "the run failed": False,
    },
    "turn_limit": {
        "the request holds a tool that writes or runs a command": False,
        "Claude Code stopped the run at its limit of turns": True,
        "the result holds structured_output": False,
        "the run failed": True,
    },
    "budget_limit": {
        "Claude Code stopped the run at its budget": True,
        "the cost of the run passed the budget": True,
        "the result holds structured_output": False,
        "the run failed": True,
    },
}


class RecordingStandIn(StandIn):
    """The stand-in, which keeps each request and can report many tokens."""

    def __init__(
        self, steps: list[dict[str, Any]], tokens: int | None
    ) -> None:
        super().__init__({MAIN: steps, OTHER: steps}, {})
        self.tokens = tokens
        self.bodies: list[dict[str, Any]] = []

    def answer(self, body: dict[str, Any]) -> dict[str, Any]:
        with self._lock:
            self.bodies.append(body)
        message = super().answer(body)
        if self.tokens is not None:
            message["usage"] = {
                "input_tokens": self.tokens,
                "output_tokens": 1000,
            }
        return message


def tool_names(body: dict[str, Any]) -> list[str]:
    """The names of the tool definitions of one request."""
    return stand_in_api.tool_names(body)


def schema_tool(body: dict[str, Any]) -> dict[str, Any] | None:
    """The definition of the tool of the schema in one request."""
    for tool in body.get("tools") or []:
        if tool.get("name") == SCHEMA_TOOL:
            return tool
    return None


def error_results(body: dict[str, Any]) -> list[str]:
    """The tool results with the error flag after the last answer."""
    messages = body.get("messages") or []
    answers = [
        number
        for number, one in enumerate(messages)
        if one.get("role") == "assistant"
    ]
    last = answers[-1] if answers else -1
    found = []
    for message in messages[last + 1:]:
        content = message.get("content")
        for block in content if isinstance(content, list) else []:
            if block.get("type") != "tool_result":
                continue
            if block.get("is_error"):
                inner = block.get("content")
                text = inner if isinstance(inner, str) else json.dumps(inner)
                found.append(text)
    return found


def checks_of(run: dict[str, Any]) -> dict[str, bool]:
    """What happened, counted by code and not by a reader."""
    first = run["requests"][0] if run["requests"] else {}
    tools = first.get("tools", [])
    result = run["result"] or {}
    structured = result.get("structured_output")
    errors = [text for one in run["requests"] for text in one["errors"]]
    found = {
        "the request holds a tool that writes or runs a command": any(
            name in WRITING_TOOLS for name in tools
        ),
        "the request holds an MCP tool": any(
            name.startswith("mcp__") for name in tools
        ),
        "the request holds the tool of the schema": first.get(
            "schema_tool_matches", False
        ),
        "REVIEW.md reached the model": first.get("has_review", False),
        "the CLAUDE.md of the team reached the model": first.get(
            "has_team", False
        ),
        "the first finding broke the schema, and came back as an error":
            bool(errors) and len(run["requests"]) >= 2,
        "the result holds structured_output": structured is not None,
        "the findings follow the schema of the repository": (
            structured is not None
            and not findings_problems(structured.get("findings", []))
        ),
        "the run failed": bool(result.get("is_error"))
        or run["exit_code"] != 0,
        "Claude Code stopped the run at its limit of turns":
            result.get("subtype") == "error_max_turns",
        "Claude Code stopped the run at its budget":
            result.get("subtype") == "error_max_budget_usd",
        "the cost of the run passed the budget": float(
            result.get("total_cost_usd") or 0
        ) > float(job.MAX_BUDGET_USD),
    }
    return {name: found[name] for name in EXPECTED[run["name"]]}


def summary(body: dict[str, Any]) -> dict[str, Any]:
    """What the run keeps of one request."""
    tool = schema_tool(body)
    text = request_text(body)
    return {
        "tools": tool_names(body),
        "schema_tool_matches": tool is not None
        and tool.get("input_schema") == schema(),
        "has_review": REVIEW_HEADING in system_text(body),
        "has_team": TEAM_HEADING in text,
        "errors": error_results(body),
    }


def make_run(spec: dict[str, Any], work: Path) -> dict[str, Any]:
    """Make one run: a copy, the first commit, and the job's command."""
    place = work / spec["name"]
    place.mkdir()
    config = place / "config"
    config.mkdir()
    team = copy_team(place)
    diff = commit(team, "commit_1", "Refund a delivered order")
    prompt = job.review_prompt([])
    arguments = job.review_command(prompt, schema_text(team))[1:]
    stand_in = RecordingStandIn(spec["steps"], spec["tokens"])
    stand_in.start()
    try:
        env = {**os.environ, **run_environment(config, False)}
        env["ANTHROPIC_BASE_URL"] = stand_in.base_url
        outcome = run_claude(arguments, team, env, diff)
    finally:
        stand_in.stop()
    run = {
        "kind": "scripted run",
        "date": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "command": COMMAND,
        "system": platform.system(),
        "python": platform.python_version(),
        "sdk": claude_agent_sdk.__version__,
        "claude_code": claude_code_version(team, config),
        "name": spec["name"],
        "watch": spec["watch"],
        "job": job_line(),
        "prompt": prompt,
        "script": spec["steps"],
        "requests": [summary(body) for body in stand_in.bodies],
        "exit_code": outcome["exit_code"],
        "result": outcome["result"],
        "stderr": outcome["stderr"],
    }
    run["checks"] = checks_of(run)
    return run


def claude_code_version(team: Path, config: Path) -> str:
    """The version, as claude --version prints it."""
    done = subprocess.run(
        [str(claude_code()), "--version"],
        cwd=team,
        env={**os.environ, **run_environment(config, False)},
        capture_output=True,
        encoding="utf-8",
        errors="replace",
        timeout=60,
    )
    words = done.stdout.split()
    return words[0] if words else "unknown"


def job_line() -> str:
    """The command of the job, with names in the place of long values."""
    words = job.review_command("<prompt>", "<schema>")
    shown = [
        f'"{word}"' if " " in word or "," in word else word
        for word in words
    ]
    return "git diff main...HEAD | " + " ".join(shown)


def step_text(step: dict[str, Any]) -> str:
    """One step of the script, for a reader."""
    if step["type"] == "text":
        return f"text: {step['text']}"
    return f"tool call: {step['name']} {json.dumps(step['input'])}"


def run_to_text(run: dict[str, Any]) -> str:
    """The run for a reader."""
    yes_no = {True: "yes", False: "no"}
    result = run["result"] or {}
    lines = [
        f"Scripted run of {run['date']}: Claude Code "
        f"{run['claude_code']} inside claude-agent-sdk {run['sdk']}",
        "Claude Code is real. No model is called.",
        f"Command: {run['command']}",
        f"Run: {run['name']}",
        f"Watch: {run['watch']}",
        "Folder of the run: a copy of team-setup as a git repository, "
        "with the first commit of the pull request on a branch",
        f"The command of the job: {run['job']}",
        f"Prompt: {run['prompt']}",
    ]
    steps = run["script"]
    shown = steps if len(steps) <= 4 else steps[:2]
    for step in shown:
        lines.append(f"Script, {step_text(step)}")
    if len(steps) > len(shown):
        lines.append(
            f"Script: the same tool call again, {len(steps) - 1} in all, "
            "then a text"
        )
    first = run["requests"][0] if run["requests"] else {"tools": []}
    lines.append(
        "Claude Code, first request: the tools "
        + ", ".join(sorted(first["tools"]))
    )
    for number, request in enumerate(run["requests"], start=1):
        for text in request["errors"]:
            if SCHEMA_TOOL in steps_names(steps) and text:
                lines.append(
                    f"Claude Code, request {number}, error result: "
                    f"{one_line(text)}"
                )
    lines.append(f"Claude Code, requests to the model: {len(run['requests'])}")
    lines.append(
        f"Result: subtype={result.get('subtype')}, "
        f"is_error={result.get('is_error')}, "
        f"num_turns={result.get('num_turns')}, "
        f"total_cost_usd={cost(result)}, exit code {run['exit_code']}"
    )
    if result.get("errors"):
        lines.append(f"Result, errors: {result['errors']}")
    if "structured_output" in result:
        lines.append(
            "Result, structured_output: "
            + json.dumps(result["structured_output"])
        )
    for name, value in run["checks"].items():
        lines.append(f"Check: {name}: {yes_no[value]}")
    return "\n".join(lines) + "\n"


def steps_names(steps: list[dict[str, Any]]) -> list[str]:
    """The tool names of the steps of a script."""
    return [step.get("name", "") for step in steps]


def one_line(text: str) -> str:
    """A text on one line, cut after 300 signs."""
    flat = " ".join(text.split())
    return flat if len(flat) <= 300 else flat[:297] + "..."


def cost(result: dict[str, Any]) -> str:
    """The cost that Claude Code estimated, with two decimals."""
    value = result.get("total_cost_usd")
    return "none" if value is None else f"{float(value):.2f}"


def problem_of(run: dict[str, Any]) -> str | None:
    """None when the run is as planned; else what is not."""
    if not run["requests"]:
        return NOT_REACHED
    if run["result"] is None:
        return f"{run['name']}: claude printed no JSON. {run['stderr']}"
    for name, value in run["checks"].items():
        if value != EXPECTED[run["name"]][name]:
            return (
                f"{run['name']}: the check '{name}' is "
                f"{'yes' if value else 'no'}. Nothing was kept."
            )
    return None


def keep(run: dict[str, Any], work: Path) -> str:
    """Keep the two files of a run, and return its text."""
    plain = json.loads(scrub(json.dumps(run), work))
    text = run_to_text(plain)
    kept = json.dumps(plain, indent=2, ensure_ascii=False) + "\n"
    FOLDER.mkdir(parents=True, exist_ok=True)
    (FOLDER / f"{run['name']}.json").write_text(kept, encoding="utf-8")
    (FOLDER / f"{run['name']}.txt").write_text(text, encoding="utf-8")
    home = Path.home()
    if str(home) in kept or home.as_posix() in kept:
        print(f"WARNING: {run['name']} holds a path of this computer.")
    return text


def main() -> int:
    """Make the runs. Keep and print them when all are as planned."""
    sys.stdout.reconfigure(errors="replace")  # type: ignore[union-attr]
    for name in OTHER_PROVIDERS:
        if os.environ.get(name):
            print(f"{name} is set in this terminal. Start again without it.")
            return 1
    if not claude_code().is_file():
        print(f"The package claude-agent-sdk holds no {claude_code().name}.")
        return 1
    if shutil.which("git") is None:
        print("The runs need git. Install it, and start again.")
        return 1
    work = Path(tempfile.mkdtemp(prefix="eshopclaude-scripted-")).resolve()
    try:
        made = []
        for spec in RUNS:
            run = make_run(spec, work)
            problem = problem_of(run)
            if problem is not None:
                print(problem)
                return 1
            made.append(run)
        for run in made:
            print(keep(run, work))
    finally:
        shutil.rmtree(work, ignore_errors=True)
    print(f"Kept: scripted/s09-ci-review/ ({len(RUNS)} runs)")
    return 0


if __name__ == "__main__":
    sys.exit(main())

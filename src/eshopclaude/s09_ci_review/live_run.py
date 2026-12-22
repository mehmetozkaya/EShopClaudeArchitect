"""Two live runs of the review job: a real model reviews a pull request.

Start it with: python -m eshopclaude.s09_ci_review.live_run
It calls the real model with the API key of this terminal, so it costs
a little money. Each run is the command of the job, flag for flag, in
a copy of the folder team-setup as a git repository, with the Claude
Code that comes inside the package claude-agent-sdk and a configuration
folder of its own.

  first_review: the pull request has one commit. The model reviews it.
  second_review: the pull request has a second commit. The job reads
    the findings of the first run back from the review that it posted,
    and the prompt of the second run holds them.

The script plays the part of GitHub: the review that a run would post
becomes the review and the comments that the pull request gives back,
with one comment of a person beside them.

What the model finds is not planned: the kept files show it as it
came. They are kept in live/s09-ci-review/.
"""

import json
import os
import platform
import re
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import claude_agent_sdk

from eshopclaude.s03_agentic_loops.live_run import NO_KEY
from eshopclaude.s06_reviewer_subagent.scripted_run import (
    OTHER_PROVIDERS,
    all_forms,
    scrub,
)
from eshopclaude.s07_mcp_config.scripted_run import claude_code
from eshopclaude.s09_ci_review.job import (
    CHANGED_FILE,
    ROOT,
    commit,
    copy_team,
    findings_problems,
    job,
    run_claude,
    schema_text,
    tool_calls,
)

COMMAND = "python -m eshopclaude.s09_ci_review.live_run"
FOLDER = ROOT / "live" / "s09-ci-review"
COMMITS = {
    "first_review": ("commit_1", "Refund a delivered order"),
    "second_review": ("commit_2", "Check the refund against the payment"),
}


def run_environment(config: Path) -> dict[str, str]:
    """The environment of a run: the key of this terminal, and nothing
    of the configuration of this computer."""
    values = dict(os.environ)
    values.update(
        {
            "CLAUDE_CONFIG_DIR": str(config),
            "CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC": "1",
            "CLAUDE_CODE_DISABLE_AUTO_MEMORY": "1",
        }
    )
    return values


BOT = {"login": "the review job", "type": "Bot"}
PERSON = {"login": "a developer", "type": "User"}


def as_github(
    payload: dict[str, Any], review_id: int
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """The review and its comments, as the pull request gives them back,
    with one comment of a person that carries a marker of its own."""
    reviews = [{"id": review_id, "user": BOT, "body": payload["body"]}]
    comments = [
        {
            "pull_request_review_id": review_id,
            "user": BOT,
            "path": one["path"],
            "line": one["line"],
            "body": one["body"],
        }
        for one in payload["comments"]
    ]
    planted = {
        "file": CHANGED_FILE,
        "line": 1,
        "severity": "important",
        "issue": "A finding that a person wrote into a comment.",
        "suggested_fix": "None.",
        "status": "new",
    }
    comments.append(
        {
            "pull_request_review_id": review_id,
            "user": PERSON,
            "path": CHANGED_FILE,
            "line": 1,
            "body": "Looks fine to me. " + job.marked(planted),
        }
    )
    return reviews, comments


def payload_of(
    findings: list[dict[str, Any]], diff: str
) -> dict[str, Any] | None:
    """The review that the job would post, or None for broken findings."""
    if findings_problems(findings):
        return None
    return job.review_payload(findings, diff)


def model_of(result: dict[str, Any] | None) -> str:
    """The model that the run reports in its usage."""
    usage = (result or {}).get("modelUsage") or {}
    return ", ".join(sorted(usage)) or "unknown"


def make_run(
    name: str,
    team: Path,
    config: Path,
    earlier: list[dict[str, Any]],
    posted: list[dict[str, Any]],
) -> dict[str, Any]:
    """One run of the job on the next commit of the pull request.

    posted: the findings that the run before posted as comments.
    earlier: the findings that the job read back from those comments.
    """
    step, message = COMMITS[name]
    diff = commit(team, step, message)
    prompt = job.review_prompt(earlier)
    arguments = job.review_command(prompt, schema_text(team))[1:]
    outcome = run_claude(arguments, team, run_environment(config), diff)
    result = outcome["result"]
    findings = []
    if result is not None and "structured_output" in result:
        findings = list(result["structured_output"].get("findings") or [])
    run = {
        "kind": "live run",
        "date": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "command": COMMAND,
        "system": platform.system(),
        "python": platform.python_version(),
        "sdk": claude_agent_sdk.__version__,
        "claude_code": claude_code_version(team, config),
        "model": model_of(result),
        "name": name,
        "commit": message,
        "diff": diff,
        "job": job_line(),
        "posted": posted,
        "earlier": earlier,
        "prompt": prompt,
        "tool_calls": tool_calls(config),
        "exit_code": outcome["exit_code"],
        "result": result,
        "stdout": outcome["stdout"],
        "stderr": outcome["stderr"],
        "findings": findings,
        "payload": payload_of(findings, diff),
    }
    run["checks"] = checks_of(run)
    return run


def claude_code_version(team: Path, config: Path) -> str:
    """The version, as claude --version prints it."""
    done = subprocess.run(
        [str(claude_code()), "--version"],
        cwd=team,
        env=run_environment(config),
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


def checks_of(run: dict[str, Any]) -> dict[str, Any]:
    """What happened, counted by code and not by a reader."""
    result = run["result"] or {}
    findings = run["findings"]
    statuses = [one.get("status") for one in findings]
    checks: dict[str, Any] = {
        "the run ended with structured output": "structured_output"
        in result,
        "the run stayed inside its limits": not result.get("is_error"),
        "the findings follow the schema of the repository": not (
            findings_problems(findings)
        ),
        "findings": len(findings),
        "every finding names the changed file": all(
            one.get("file") == CHANGED_FILE for one in findings
        ),
    }
    payload = run["payload"] or {"body": "", "comments": []}
    inline = payload["comments"]
    checks["inline comments, each on a line of the diff"] = len(inline)
    checks["a finding that is still open is posted again as a comment"] = (
        any("(still open)" in one["body"] for one in inline)
    )
    if run["posted"]:
        checks["the review gave back every finding of the first run"] = (
            run["earlier"] == run["posted"]
        )
        checks["a finding of the comment of a person came back"] = any(
            "a person wrote" in one["issue"] for one in run["earlier"]
        )
        lines = [
            job.finding_line(number, one)
            for number, one in enumerate(run["earlier"], start=1)
        ]
        checks["the prompt holds every finding of the first run"] = all(
            line in run["prompt"] for line in lines
        )
        checks["findings with the status still open"] = statuses.count(
            "still open"
        )
        checks["findings with the status new"] = statuses.count("new")
    return checks


def numbered(diff: str) -> list[str]:
    """The added lines of the diff, with their line in the new file."""
    lines = []
    number = 0
    for line in diff.splitlines():
        if line.startswith("@@"):
            start = line.split("+")[1].split(" ")[0].split(",")[0]
            number = int(start)
        elif line.startswith("+") and not line.startswith("+++"):
            lines.append(f"  {number:3d} + {line[1:]}".rstrip())
            number += 1
        elif line.startswith(" "):
            number += 1
    return lines


def without_markers(text: str) -> str:
    """A text as GitHub shows it: the hidden markers left out."""
    return re.sub(r"\s*<!--.*?-->", "", text, flags=re.S)


def run_to_text(run: dict[str, Any]) -> str:
    """The run for a reader."""
    yes_no = {True: "yes", False: "no"}
    result = run["result"] or {}
    lines = [
        f"Live run of {run['date']}: Claude Code {run['claude_code']} "
        f"inside claude-agent-sdk {run['sdk']}, model {run['model']}",
        "A real model reviewed the pull request. Kept as it came.",
        f"Command: {run['command']}",
        f"Run: {run['name']}",
        f"The commit of the pull request: {run['commit']}",
        f"The added lines of {CHANGED_FILE}, with their numbers:",
        *numbered(run["diff"]),
        f"The command of the job: {run['job']}",
    ]
    if run["earlier"]:
        lines.append("The earlier findings, read back from the last review:")
        lines.extend(
            "  " + job.finding_line(number, one)
            for number, one in enumerate(run["earlier"], start=1)
        )
    lines.append("Prompt:")
    lines.extend(f"  {line}".rstrip() for line in run["prompt"].splitlines())
    for call in run["tool_calls"]:
        if call["tool"] == job.SCHEMA_TOOL:
            continue  # the findings below
        values = json.dumps(call["input"], ensure_ascii=False)
        lines.append(f"Claude Code, tool call: {call['tool']} {values}")
    cost = result.get("total_cost_usd")
    cost_text = "none" if cost is None else f"{float(cost):.2f}"
    lines.append(
        f"Result: subtype={result.get('subtype')}, "
        f"is_error={result.get('is_error')}, "
        f"num_turns={result.get('num_turns')}, "
        f"total_cost_usd={cost_text}, exit code {run['exit_code']}"
    )
    for number, one in enumerate(run["findings"], start=1):
        lines.extend(
            [
                f"Finding {number}: {one.get('file')}, line "
                f"{one.get('line')}, {one.get('severity')}, "
                f"{one.get('status')}",
                f"  Issue: {one.get('issue')}",
                f"  Suggested fix: {one.get('suggested_fix')}",
            ]
        )
    if not run["findings"] and result.get("result"):
        lines.append(f"Result text: {result['result']}")
    if run["payload"] is not None:
        lines.append("The review that the job posts, as GitHub shows it:")
        for line in without_markers(run["payload"]["body"]).splitlines():
            lines.append(f"  Body: {line}".rstrip())
        for one in run["payload"]["comments"]:
            text = without_markers(one["body"]).splitlines()[0]
            lines.append(
                f"  Inline comment, line {one['line']} of {one['path']}: "
                f"{text}"
            )
    for name, value in run["checks"].items():
        shown = yes_no[value] if isinstance(value, bool) else value
        lines.append(f"Check: {name}: {shown}")
    return "\n".join(lines) + "\n"


def keep(run: dict[str, Any], work: Path, team: Path) -> str:
    """Keep the two files of a run, and return its text."""
    text = json.dumps(run)
    for form in all_forms(team):
        text = text.replace(form, "<copy>")
    plain = json.loads(scrub(text, work))
    shown = run_to_text(plain)
    kept = json.dumps(plain, indent=2, ensure_ascii=False) + "\n"
    FOLDER.mkdir(parents=True, exist_ok=True)
    (FOLDER / f"{run['name']}.json").write_text(kept, encoding="utf-8")
    (FOLDER / f"{run['name']}.txt").write_text(shown, encoding="utf-8")
    home = Path.home()
    if str(home) in kept or home.as_posix() in kept:
        print(f"WARNING: {run['name']} holds a path of this computer.")
    return shown


def problem_before(environ: dict[str, str]) -> str | None:
    """What stops the runs before they start, or None."""
    if not environ.get("ANTHROPIC_API_KEY"):
        return NO_KEY
    for name in (*OTHER_PROVIDERS, "ANTHROPIC_BASE_URL"):
        if environ.get(name):
            return f"{name} is set in this terminal. Start again without it."
    if not claude_code().is_file():
        return f"The package claude-agent-sdk holds no {claude_code().name}."
    if shutil.which("git") is None:
        return "The runs need git. Install it, and start again."
    return None


def main() -> int:
    """Make the two runs, and keep them."""
    sys.stdout.reconfigure(errors="replace")  # type: ignore[union-attr]
    problem = problem_before(dict(os.environ))
    if problem is not None:
        print(problem)
        return 1
    work = Path(tempfile.mkdtemp(prefix="eshopclaude-live-")).resolve()
    try:
        team = copy_team(work)
        posted: list[dict[str, Any]] = []
        earlier: list[dict[str, Any]] = []
        for name in COMMITS:
            config = work / f"config-{name}"
            config.mkdir()
            run = make_run(name, team, config, earlier, posted)
            print(keep(run, work, team))
            if run["payload"] is None:
                print(f"{name} ended without valid findings. Stop here.")
                return 1
            posted = run["findings"]
            earlier = job.earlier_findings(*as_github(run["payload"], 1))
    finally:
        shutil.rmtree(work, ignore_errors=True)
    print(f"Kept: live/s09-ci-review/ ({len(COMMITS)} runs)")
    return 0


if __name__ == "__main__":
    sys.exit(main())

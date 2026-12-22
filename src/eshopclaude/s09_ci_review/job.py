"""The review job of the team, as the examples of this section run it.

The job itself is a file of the team: team-setup/.github/workflows/
claude-review.yml, with its helper team-setup/ci/review_job.py. This
module loads that helper, and runs the command of the job the way the
pipeline runs it: in a copy of the folder team-setup, with git, the
diff of the pull request on standard input, and the Claude Code that
comes inside the package claude-agent-sdk.
"""

import importlib.util
import json
import shutil
import subprocess
from pathlib import Path
from types import ModuleType
from typing import Any

from eshopclaude.s07_mcp_config.scripted_run import claude_code

ROOT = Path(__file__).resolve().parents[3]
TEAM_FOLDER = ROOT / "team-setup"
HELPER = TEAM_FOLDER / "ci" / "review_job.py"
WORKFLOW = TEAM_FOLDER / ".github" / "workflows" / "claude-review.yml"
PULL_REQUEST = Path(__file__).with_name("pull_request")
CHANGED_FILE = "services/ordering/tools/refund_tool.py"
TIMEOUT_SECONDS = 600


def load_helper() -> ModuleType:
    """The helper of the job, ci/review_job.py of the team."""
    spec = importlib.util.spec_from_file_location("review_job", HELPER)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


job = load_helper()


def schema_text(team: Path = TEAM_FOLDER) -> str:
    """The schema of a finding, as the job reads it."""
    return (team / job.SCHEMA_FILE).read_text(encoding="utf-8")


def schema() -> dict[str, Any]:
    """The schema of a finding, as data."""
    return json.loads(schema_text())


def git(arguments: list[str], cwd: Path) -> str:
    """One git command in the copy of a run."""
    done = subprocess.run(
        ["git", *arguments],
        cwd=cwd,
        capture_output=True,
        encoding="utf-8",
        errors="replace",
        check=True,
    )
    return done.stdout


def copy_team(work: Path) -> Path:
    """A copy of team-setup as a git repository, on the branch main."""
    team = work / "team"
    shutil.copytree(
        TEAM_FOLDER,
        team,
        ignore=shutil.ignore_patterns(
            "__pycache__", "settings.local.json", "CLAUDE.local.md"
        ),
    )
    git(["init", "-q", "-b", "main"], team)
    git(["config", "user.name", "EShopClaude example"], team)
    git(["config", "user.email", "example@eshopclaude.invalid"], team)
    git(["config", "core.autocrlf", "false"], team)
    git(["add", "-A"], team)
    git(["commit", "-q", "-m", "The team repository"], team)
    git(["switch", "-q", "-c", "refund-tool"], team)
    return team


def commit(team: Path, step: str, message: str) -> str:
    """Put one commit of the pull request into the copy."""
    source = PULL_REQUEST / step / "refund_tool.py"
    target = team / CHANGED_FILE
    target.write_bytes(source.read_bytes())
    git(["add", "-A"], team)
    git(["commit", "-q", "-m", message], team)
    return git(["diff", "main...HEAD"], team)


def run_claude(
    arguments: list[str], team: Path, env: dict[str, str], diff: str
) -> dict[str, Any]:
    """Run claude with the diff on standard input, as the job does."""
    done = subprocess.run(
        [str(claude_code()), *arguments],
        cwd=team,
        env=env,
        input=diff,
        capture_output=True,
        encoding="utf-8",
        errors="replace",
        timeout=TIMEOUT_SECONDS,
    )
    try:
        result = json.loads(done.stdout)
    except ValueError:
        result = None
    return {
        "exit_code": done.returncode,
        "result": result,
        "stdout": done.stdout if result is None else "",
        "stderr": done.stderr.strip(),
    }


def tool_calls(config: Path) -> list[dict[str, Any]]:
    """The tool calls of the session, from its transcript, in order.

    Claude Code keeps a transcript of each session in the
    configuration folder of the run. The json output of claude -p
    does not list the tool calls, so the kept run reads them here.
    """
    calls = []
    for path in sorted(config.glob("projects/*/*.jsonl")):
        for line in path.read_text(encoding="utf-8").splitlines():
            try:
                entry = json.loads(line)
            except ValueError:
                continue
            if entry.get("type") != "assistant":
                continue
            message = entry.get("message") or {}
            for block in message.get("content") or []:
                if not isinstance(block, dict):
                    continue
                if block.get("type") == "tool_use":
                    name, values = block.get("name"), block.get("input")
                    calls.append({"tool": name, "input": values})
    return calls


def findings_problems(findings: list[dict[str, Any]]) -> list[str]:
    """Where the findings break the schema of the repository."""
    return job.problems({"findings": findings}, schema())

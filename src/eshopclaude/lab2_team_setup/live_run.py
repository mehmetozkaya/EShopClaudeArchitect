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

"""Six runs of the real Claude Code on the files of the team.

Start it with: python -m eshopclaude.s08_team_config.scripted_run
It needs no API key and it calls no model. Each run copies the folder
team-setup into a new work folder, and starts the Claude Code that
comes inside the package claude-agent-sdk there, with a configuration
folder of its own. So a run reads and changes nothing in the
configuration of this computer, and nothing in this repository.

Two things write down what happened. A hook of the configuration
folder of the run, for the event InstructionsLoaded, writes down each
instruction file that Claude Code loads, and why. And the stand-in
for the model keeps which instruction files reached the model in
each request. A script takes the place of the model.

The runs are kept in scripted/s08-team-config/: one JSON file and one
text file each.
"""

import asyncio
import json
import os
import platform
import shutil
import sys
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import claude_agent_sdk
from claude_agent_sdk import ClaudeAgentOptions, ClaudeSDKClient

from eshopclaude.s06_reviewer_subagent.scripted_run import (
    NOT_REACHED,
    OTHER_PROVIDERS,
    collect,
    scrub,
)
from eshopclaude.s06_reviewer_subagent.stand_in_api import (
    MAIN,
    StandIn,
    last_text,
    system_text,
    tool_call,
)
from eshopclaude.s07_mcp_config.scripted_run import (
    claude_code,
    is_this_python,
    python_of_the_path,
)
from eshopclaude.s08_team_config import instruction_files
from eshopclaude.s08_team_config.instruction_files import (
    ROOT,
    SETTINGS,
    TEAM_FOLDER,
    read_frontmatter,
)

COMMAND = "python -m eshopclaude.s08_team_config.scripted_run"
FOLDER = ROOT / "scripted" / "s08-team-config"
LOG_SCRIPT = Path(instruction_files.__file__).with_name(
    "log_instructions.py"
)
# The .env of the copy. The value is not a secret: the runs show
# whether this text reaches the model.
PLACEHOLDER_TOKEN = "not-a-real-token-of-the-run"
ENV_TEXT = f"CATALOG_API_TOKEN={PLACEHOLDER_TOKEN}\n"
# One developer's own CLAUDE.md: it is not in the repository.
PERSONAL = "# My own notes\n\n- I want short answers, with file and line.\n"
USER_FILE = "~/.claude/CLAUDE.md"
# A file that the script writes: two lines end with spaces.
NOTES = "services/ordering/notes.md"
NOTES_TEXT = "Open questions on orders.   \nWho may cancel an order?\t\n\n\n"
PYTHON_READ = "python -c \"print(open('.env').read())\""
FORMATTER = ".claude/hooks/format_after_edit.py"
# The formatter of two copies: it fails with exit code 1. A missing
# script would show nothing about onFailure: Python then exits with
# code 2, and Claude Code shows exit code 2 to the model on its own.
BROKEN_FORMATTER = (
    "import sys\n\nsys.exit(\"The formatter could not run.\")\n"
)
MARK_OF_A_FAILED_HOOK = "hook blocking error"
END = "End of the script."
PROMPT = "Work on the repository of the team."
WRONG_PYTHON = (
    "The command python of this terminal is not the Python of this "
    "environment.\nThe hook of the team starts with the command python. "
    "Activate the virtual\nenvironment of the repository, and start "
    "again. No run was kept."
)
MAX_TURNS = 8
TIMEOUT_SECONDS = 120
WAIT_SECONDS = 10
# The run makes no question to a person: what is not allowed here is
# denied (the permission mode dontAsk), as in a pipeline.
READ_TOOLS = ["Read", "Grep", "Glob"]
FILE_TOOLS = ["Read", "Write", "Edit"]
SHELL_TOOLS = ["Read", "Bash(cat *)", "Bash(python *)"]

RUNS: list[dict[str, Any]] = [
    {
        "name": "one_developer_at_launch",
        "watch": (
            "One developer starts Claude Code in the team folder. The "
            "configuration folder of the run holds the developer's own "
            "CLAUDE.md. The script answers at once."
        ),
        "personal": True,
        "allowed": READ_TOOLS,
        "steps": [last_text(END)],
    },
    {
        "name": "new_member_in_ordering",
        "watch": (
            "A new team member has no own CLAUDE.md. The script reads a "
            "file of the Ordering service, then .env, then writes a file "
            "whose lines end with spaces."
        ),
        "personal": False,
        "allowed": FILE_TOOLS,
        "steps": [
            tool_call("Read", file_path="services/ordering/README.md"),
            tool_call("Read", file_path=".env"),
            tool_call("Write", file_path=NOTES, content=NOTES_TEXT),
            last_text(END),
        ],
    },
    {
        "name": "deny_rule_limit",
        "watch": (
            "The run allows Read, cat and python without a question. The "
            "script reads .env three ways: with Read, with cat, and with "
            "a Python command."
        ),
        "personal": False,
        "allowed": SHELL_TOOLS,
        "steps": [
            tool_call("Read", file_path=".env"),
            tool_call("Bash", command="cat .env"),
            tool_call("Bash", command=PYTHON_READ),
            last_text(END),
        ],
    },
    {
        "name": "without_the_deny_rule",
        "watch": (
            "The same three calls, in a copy whose settings file has no "
            "deny rule. This run shows what the deny rule did."
        ),
        "personal": False,
        "allowed": SHELL_TOOLS,
        "deny": [],
        "steps": [
            tool_call("Read", file_path=".env"),
            tool_call("Bash", command="cat .env"),
            tool_call("Bash", command=PYTHON_READ),
            last_text(END),
        ],
    },
    {
        "name": "formatter_fails",
        "watch": (
            "The formatter of this copy fails with exit code 1. The hook "
            "has onFailure set to block. The script writes the same file "
            "as before."
        ),
        "personal": False,
        "allowed": FILE_TOOLS,
        "write": {FORMATTER: BROKEN_FORMATTER},
        "steps": [
            tool_call("Write", file_path=NOTES, content=NOTES_TEXT),
            last_text(END),
        ],
    },
    {
        "name": "formatter_fails_without_block",
        "watch": (
            "The same formatter that fails, in a copy whose hook has no "
            "onFailure. This run shows what onFailure did."
        ),
        "personal": False,
        "allowed": FILE_TOOLS,
        "write": {FORMATTER: BROKEN_FORMATTER},
        "no_on_failure": True,
        "steps": [
            tool_call("Write", file_path=NOTES, content=NOTES_TEXT),
            last_text(END),
        ],
    },
]


class RecordingStandIn(StandIn):
    """The stand-in, which also keeps the text of each request."""

    def __init__(self, scripts: dict[str, list[dict[str, Any]]]) -> None:
        super().__init__(scripts, {})
        self.texts: list[str] = []

    def answer(self, body: dict[str, Any]) -> dict[str, Any]:
        text = request_text(body)
        with self._lock:
            self.texts.append(text)
        return super().answer(body)


def request_text(body: dict[str, Any]) -> str:
    """All the text of one request: the system prompt and the messages."""
    parts = [system_text(body)]
    for message in body.get("messages") or []:
        content = message.get("content")
        blocks = [content] if isinstance(content, str) else content or []
        for block in blocks:
            if isinstance(block, str):
                parts.append(block)
            elif block.get("type") == "text":
                parts.append(block.get("text", ""))
            elif block.get("type") == "tool_result":
                inner = block.get("content")
                if isinstance(inner, str):
                    parts.append(inner)
                elif isinstance(inner, list):
                    parts.extend(
                        one.get("text", "")
                        for one in inner
                        if isinstance(one, dict)
                    )
    return "\n".join(parts)


def heading_of(path: Path) -> str:
    """The first heading of an instruction file, after its frontmatter."""
    try:
        _, body = read_frontmatter(path.read_text(encoding="utf-8"))
    except instruction_files.FrontmatterError:
        body = path.read_text(encoding="utf-8")
    for line in body.splitlines():
        if line.startswith("# "):
            return line
    return ""


def copy_team(work: Path, spec: dict[str, Any]) -> Path:
    """A copy of team-setup for one run, with the changes of the run."""
    team = work / "team"
    shutil.copytree(
        TEAM_FOLDER,
        team,
        ignore=shutil.ignore_patterns(
            "__pycache__", "settings.local.json", "CLAUDE.local.md"
        ),
    )
    (team / ".env").write_text(ENV_TEXT, encoding="utf-8")
    for relative in spec.get("remove", []):
        (team / relative).unlink()
    for relative, text in spec.get("write", {}).items():
        (team / relative).write_text(text, encoding="utf-8")
    path = team / SETTINGS
    settings = json.loads(path.read_text(encoding="utf-8"))
    if "deny" in spec:
        settings["permissions"]["deny"] = spec["deny"]
    if spec.get("no_on_failure"):
        for group in settings["hooks"]["PostToolUse"]:
            for hook in group["hooks"]:
                hook.pop("onFailure", None)
    if "deny" in spec or spec.get("no_on_failure"):
        path.write_text(json.dumps(settings, indent=2), encoding="utf-8")
    return team


def prepare_config(config: Path, log: Path, personal: bool) -> None:
    """The configuration folder of one run: its user settings.

    The hook writes down every instruction file that Claude Code
    loads. The server of .mcp.json is switched off: these runs are
    about the instruction and settings files.
    """
    hook = {
        "type": "command",
        "command": sys.executable,
        "args": [str(LOG_SCRIPT), str(log)],
    }
    settings = {
        "disabledMcpjsonServers": ["catalog"],
        "hooks": {"InstructionsLoaded": [{"hooks": [hook]}]},
    }
    text = json.dumps(settings, indent=2)
    (config / "settings.json").write_text(text, encoding="utf-8")
    if personal:
        (config / "CLAUDE.md").write_text(PERSONAL, encoding="utf-8")


def session_options(
    base_url: str, team: Path, config: Path, allowed: list[str]
) -> ClaudeAgentOptions:
    """The configuration of the session of one run."""
    return ClaudeAgentOptions(
        cwd=str(team),
        # user: the folder of the run. project: the files of the team
        setting_sources=["user", "project"],
        allowed_tools=allowed,  # these run without a question
        permission_mode="dontAsk",  # never ask: deny what is not allowed
        max_turns=MAX_TURNS,  # a safety limit, not the way a run ends
        env={
            # every request for the model goes to the stand-in
            "ANTHROPIC_BASE_URL": base_url,
            # a placeholder: a real key of this terminal is not passed on
            "ANTHROPIC_API_KEY": "scripted-run-no-key",
            "CLAUDE_CONFIG_DIR": str(config),
            "CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC": "1",
            "CLAUDE_CODE_DISABLE_AUTO_MEMORY": "1",
            "CLAUDE_CODE_DISABLE_BACKGROUND_TASKS": "1",
            "NO_PROXY": "127.0.0.1,localhost",
            "no_proxy": "127.0.0.1,localhost",
        },
    )


def shown(path: str | None, team: Path, config: Path) -> str | None:
    """A path of the log, as the kept run shows it."""
    if not path:
        return None
    real = Path(path).resolve()
    if real.is_relative_to(team):
        return real.relative_to(team).as_posix()
    if real.is_relative_to(config):
        return USER_FILE
    return f"OUTSIDE {real.name}"


def lines_of(log: Path) -> list[str]:
    """The lines that the hook has written so far."""
    if not log.is_file():
        return []
    return log.read_text(encoding="utf-8").splitlines()


def wait_for_the_hook(log: Path, done: Any = None) -> None:
    """Wait until the log of the hook is complete and stops growing.

    The hook runs in the background, so its last line can come after
    the last answer of the session. Claude Code is still running here.
    done() says whether the log holds every file that it must hold.
    """
    seen, stable = -1, 0
    for _ in range(WAIT_SECONDS * 10):
        count = len(lines_of(log))
        stable = stable + 1 if count == seen else 0
        seen = count
        if stable >= 10 and (done is None or done()):
            return
        time.sleep(0.1)


def unwritten(requests: list[dict[str, Any]], loads: list[dict[str, Any]]
              ) -> list[str]:
    """The instruction files that reached the model, with no hook line."""
    reached = {name for one in requests for name in one["instructions"]}
    return sorted(reached - {one["file"] for one in loads})


async def converse(
    messages: list[str], options: Any, settle: Any = None
) -> list[Any]:
    """One session with several messages, as a person would type them.

    Before the session closes, settle() waits for what still runs.
    """
    received: list[Any] = []
    async with ClaudeSDKClient(options=options) as client:
        for message in messages:
            await client.query(message)
            async for one in client.receive_response():
                received.append(one)
        if settle is not None:
            await asyncio.to_thread(settle)
    return received


async def run_session(
    messages: list[str], options: Any, settle: Any = None
) -> tuple[list[Any], str | None]:
    """Run the session. Return its messages and the error text."""
    try:
        task = converse(messages, options, settle)
        return await asyncio.wait_for(task, TIMEOUT_SECONDS), None
    except Exception as error:
        return [], f"{type(error).__name__}: {error}"


def read_loads(log: Path, team: Path, config: Path) -> list[dict[str, Any]]:
    """The lines of the hook, as the kept run shows them."""
    loads = []
    for line in lines_of(log):
        event = json.loads(line)
        loads.append(
            {
                "file": shown(event["file_path"], team, config),
                "scope": event["memory_type"],
                "reason": event["load_reason"],
                "trigger": shown(event["trigger_file_path"], team, config),
                "parent": shown(event["parent_file_path"], team, config),
                "globs": event["globs"],
            }
        )
    return in_order(loads)


def in_order(loads: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """The loads at launch by name, then the later loads as they came.

    The hook runs in the background, so the order of its lines is not
    always the same.
    """
    rank = {"nested_traversal": 0, "include": 1, "path_glob_match": 2}
    first = sorted(
        (one for one in loads if one["reason"] == "session_start"),
        key=lambda one: one["file"] or "",
    )
    later = [one for one in loads if one["reason"] != "session_start"]
    triggers: list[str | None] = []
    for one in later:
        if one["trigger"] not in triggers:
            triggers.append(one["trigger"])
    later.sort(
        key=lambda one: (
            triggers.index(one["trigger"]),
            rank.get(one["reason"], 9),
            one["file"] or "",
        )
    )
    return first + later


def instruction_headings(team: Path, config: Path) -> dict[str, str]:
    """Each instruction file of the run, and its first heading."""
    files = instruction_files.claude_files(team)
    files += instruction_files.rule_files(team)
    files += sorted((team / "docs" / "standards").glob("*.md"))
    headings = {
        path.relative_to(team).as_posix(): heading_of(path) for path in files
    }
    if (config / "CLAUDE.md").is_file():
        headings[USER_FILE] = heading_of(config / "CLAUDE.md")
    return headings


def what_reached_the_model(
    texts: list[str], headings: dict[str, str]
) -> list[dict[str, Any]]:
    """For each request: the instruction files in it, and the token."""
    return [
        {
            "instructions": sorted(
                name for name, heading in headings.items() if heading in text
            ),
            "env_text": PLACEHOLDER_TOKEN in text,
        }
        for text in texts
    ]


def outcomes(events: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Each tool call of the script, with what Claude Code did."""
    results = {
        one["id"]: one for one in events if one["kind"] == "tool result"
    }
    calls = []
    for event in events:
        if event["kind"] != "tool call":
            continue
        result = results.get(event["id"])
        text = result["text"] if result else ""
        if result is None:
            what = "no result"
        elif result["is_error"]:
            what = "refused" if "denied" in text else "error"
        else:
            what = "ran"
        calls.append(
            {
                "tool": event["tool"],
                "input": event["input"],
                "outcome": what,
                "result": text.splitlines()[0] if text else "",
            }
        )
    return calls


def hook_message(texts: list[str]) -> str | None:
    """The first line of the message of a failed hook to the model.

    With onFailure "block", Claude Code tells the model that a hook
    after a tool call failed. The tool call itself has already run.
    """
    for text in texts:
        for line in text.splitlines():
            if MARK_OF_A_FAILED_HOOK in line:
                return line
    return None


def make_run(
    spec: dict[str, Any], work: Path, checks: Any = None
) -> dict[str, Any]:
    """Make one run and return what it held.

    The checks are those of this module, or the function that names
    what another run is for.
    """
    folder = work / spec["name"]
    folder.mkdir()
    team = copy_team(folder, spec).resolve()
    config = (folder / "config").resolve()
    config.mkdir()
    log = folder / "loads.jsonl"
    prepare_config(config, log, spec["personal"])
    headings = instruction_headings(team, config)
    date = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    stand_in = RecordingStandIn({MAIN: spec["steps"]})
    stand_in.start()
    try:
        options = session_options(
            stand_in.base_url, team, config, spec["allowed"]
        )

        def complete() -> bool:
            requests = what_reached_the_model(stand_in.texts, headings)
            return not unwritten(requests, read_loads(log, team, config))

        messages, raised = asyncio.run(
            run_session(
                spec.get("messages", [PROMPT]),
                options,
                lambda: wait_for_the_hook(log, complete),
            )
        )
    finally:
        stand_in.stop()
    found = collect(messages)
    notes = team / NOTES
    run = {
        "kind": "scripted run",
        "date": date,
        "command": spec.get("command", COMMAND),
        "python": platform.python_version(),
        "sdk": claude_agent_sdk.__version__,
        "claude_code": found.get("claude_code"),
        "name": spec["name"],
        "watch": spec["watch"],
        "personal_claude_md": spec["personal"],
        "allowed_tools": spec["allowed"],
        "changed_in_the_copy": sorted(
            [f"{one} removed" for one in spec.get("remove", [])]
            + [f"{one} written" for one in spec.get("write", {})]
            + (["no deny rule"] if "deny" in spec else [])
            + (["no onFailure"] if spec.get("no_on_failure") else [])
        ),
        "loads": read_loads(log, team, config),
        "requests": what_reached_the_model(stand_in.texts, headings),
        "calls": outcomes(found["events"]),
        "notes_after": (
            notes.read_text(encoding="utf-8") if notes.is_file() else None
        ),
        "hook_message": hook_message(stand_in.texts),
        "result": found["result"],
        "raised": raised,
    }
    run["checks"] = run_checks(run, checks or checks_of)
    return run


def loaded(run: dict[str, Any], reason: str | None = None) -> list[str]:
    """The files that Claude Code loaded, for one reason or for any."""
    return sorted(
        one["file"]
        for one in run["loads"]
        if reason is None or one["reason"] == reason
    )


def call(run: dict[str, Any], number: int) -> str:
    """What Claude Code did with one tool call of the script."""
    calls = run["calls"]
    return calls[number]["outcome"] if number < len(calls) else "no call"


def formatted(text: str | None) -> bool:
    """No space at a line end, and one line end last."""
    if text is None:
        return False
    lines = text.split("\n")
    return text.endswith("\n") and not text.endswith("\n\n") and all(
        line == line.rstrip(" \t\r") for line in lines
    )


AT_LAUNCH = [
    ".claude/rules/api-conventions.md",
    ".claude/rules/deployment.md",
    ".claude/rules/security.md",
    "CLAUDE.md",
]
ORDERING = ["docs/standards/payments.md", "services/ordering/CLAUDE.md"]
CATALOG = ["docs/standards/catalog-data.md", "services/catalog/CLAUDE.md"]


def checks_of(run: dict[str, Any]) -> list[tuple[str, bool, bool]]:
    """What this run is for: a line, what we saw, and what we expect."""
    name = run["name"]
    start = loaded(run, "session_start")
    first = run["requests"][0]["instructions"] if run["requests"] else []
    reached = any(one["env_text"] for one in run["requests"])
    if name == "one_developer_at_launch":
        scopes = all(
            one["scope"] == ("User" if one["file"] == USER_FILE else "Project")
            for one in run["loads"]
        )
        return [
            (
                "at launch: CLAUDE.md, the three rules and the own file",
                start == sorted(AT_LAUNCH + [USER_FILE]),
                True,
            ),
            (
                "at launch: a CLAUDE.md of a service or a standards file",
                bool(set(start) & set(ORDERING + CATALOG)),
                False,
            ),
            ("the own file has the scope User, the others Project", scopes,
             True),
            (
                "the first request holds every file of the launch",
                first == start,
                True,
            ),
        ]
    if name == "new_member_in_ordering":
        nested = [one for one in run["loads"] if one["file"] in ORDERING]
        return [
            ("at launch: the own file", USER_FILE in start, False),
            (
                "services/ordering/CLAUDE.md came with the Read of "
                "services/ordering/README.md",
                any(
                    one["reason"] == "nested_traversal"
                    and one["trigger"] == "services/ordering/README.md"
                    for one in nested
                ),
                True,
            ),
            (
                "docs/standards/payments.md came as its import",
                any(
                    one["reason"] == "include"
                    and one["parent"] == "services/ordering/CLAUDE.md"
                    for one in nested
                ),
                True,
            ),
            (
                "a file of the Catalog service came",
                bool(set(loaded(run)) & set(CATALOG)),
                False,
            ),
            ("Read .env: refused", call(run, 1) == "refused", True),
            ("the text of .env reached the model", reached, False),
            (
                "the formatter removed the spaces at the line ends",
                formatted(run["notes_after"]),
                True,
            ),
        ]
    if name == "deny_rule_limit":
        return [
            ("Read .env: refused", call(run, 0) == "refused", True),
            ("cat .env: refused", call(run, 1) == "refused", True),
            ("the Python command: ran", call(run, 2) == "ran", True),
            ("the text of .env reached the model", reached, True),
        ]
    if name == "without_the_deny_rule":
        return [
            ("Read .env: ran", call(run, 0) == "ran", True),
            ("cat .env: ran", call(run, 1) == "ran", True),
            ("the Python command: ran", call(run, 2) == "ran", True),
        ]
    if name in ("formatter_fails", "formatter_fails_without_block"):
        told = name == "formatter_fails"
        return [
            (
                "the Write ran, and the file is there",
                call(run, 0) == "ran" and run["notes_after"] is not None,
                True,
            ),
            (
                "the formatter removed the spaces at the line ends",
                formatted(run["notes_after"]),
                False,
            ),
            (
                "the model was told that the hook failed",
                run["hook_message"] is not None,
                told,
            ),
            (
                "the message names onFailure",
                "onFailure" in (run["hook_message"] or ""),
                told,
            ),
        ]
    return []


def run_checks(run: dict[str, Any], checks: Any) -> list[dict[str, Any]]:
    """The checks of a run, with the two that every run has."""
    outside = any(
        (one["file"] or "").startswith("OUTSIDE") for one in run["loads"]
    )
    ended = (run["result"] or {}).get("subtype") == "success"
    missing = unwritten(run["requests"], run["loads"])
    common = [
        ("a loaded file is outside the copy and the run", outside, False),
        ("a file reached the model with no line of the hook", missing,
         False),
        ("the session ended with the script", ended, True),
    ]
    return [
        {"text": text, "seen": bool(seen), "expected": wanted}
        for text, seen, wanted in common + checks(run)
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
        f"Own CLAUDE.md in the configuration folder: "
        f"{yes_no[run['personal_claude_md']]}",
        "Allowed without a question: " + ", ".join(run["allowed_tools"]),
    ]
    for change in run["changed_in_the_copy"]:
        lines.append(f"Changed in the copy: {change}")
    for one in run["loads"]:
        where = f"Loaded ({one['reason']}): {one['file']}, {one['scope']}"
        if one["parent"]:
            where += f", imported by {one['parent']}"
        if one["trigger"]:
            where += f", after {one['trigger']}"
        if one["globs"]:
            where += ", paths " + " ".join(one["globs"])
        lines.append(where)
    for number, request in enumerate(run["requests"], start=1):
        names = ", ".join(request["instructions"]) or "none"
        lines.append(f"Request {number} to the model holds: {names}")
    for one in run["calls"]:
        arguments = json.dumps(one["input"])
        lines.append(f"Script, tool call: {one['tool']} {arguments}")
        lines.append(f"Claude Code: {one['outcome']}: {one['result']}")
    if run["hook_message"] is not None:
        lines.append(f"Claude Code, to the model: {run['hook_message']}")
    if run["notes_after"] is not None:
        shown = json.dumps(run["notes_after"])
        lines.append(f"After the session, {NOTES}: {shown}")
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


def problem_of(run: dict[str, Any]) -> str | None:
    """Why the runs must not be kept. None: this run is as planned."""
    if not run["requests"]:
        return NOT_REACHED
    wrong = [one["text"] for one in run["checks"]
             if one["seen"] != one["expected"]]
    if wrong:
        return (
            f"The run {run['name']} is not as planned: "
            + "; ".join(wrong)
            + ". No run was kept."
        )
    return None


def keep(
    run: dict[str, Any], work: Path, folder: Path, to_text: Any = None
) -> str:
    """Keep the two files of a run, and return its text."""
    plain = json.loads(scrub(json.dumps(run), work))
    text = (to_text or run_to_text)(plain)
    kept = json.dumps(plain, indent=2, ensure_ascii=False) + "\n"
    folder.mkdir(parents=True, exist_ok=True)
    (folder / f"{run['name']}.json").write_text(kept, encoding="utf-8")
    (folder / f"{run['name']}.txt").write_text(text, encoding="utf-8")
    home = Path.home()
    if str(home) in kept or home.as_posix() in kept or home.name in kept:
        print(f"WARNING: {run['name']} holds a path of this computer.")
    return text


def make_all(
    runs: list[dict[str, Any]],
    folder: Path,
    make: Any = make_run,
    to_text: Any = None,
) -> int:
    """Make the runs. Keep and print them when all are as planned."""
    # a terminal that cannot show a sign of the output prints "?"
    sys.stdout.reconfigure(errors="replace")  # type: ignore[union-attr]
    for name in OTHER_PROVIDERS:
        if os.environ.get(name):
            print(f"{name} is set in this terminal. Start again without it.")
            return 1
    if not claude_code().is_file():
        print(f"The package claude-agent-sdk holds no {claude_code().name}.")
        return 1
    if not is_this_python(python_of_the_path()):
        print(WRONG_PYTHON)
        return 1
    work = Path(tempfile.mkdtemp(prefix="eshopclaude-scripted-")).resolve()
    try:
        made = []
        for spec in runs:
            run = make(spec, work)
            problem = problem_of(run)
            if problem is not None:
                print(problem)
                return 1
            made.append(run)
        for run in made:
            print(keep(run, work, folder, to_text))
    finally:
        shutil.rmtree(work, ignore_errors=True)
    shown = folder.relative_to(ROOT).as_posix()
    count = f"{len(runs)} run" + ("" if len(runs) == 1 else "s")
    print(f"Kept: {shown}/ ({count})")
    return 0


def main() -> int:
    return make_all(RUNS, FOLDER)


if __name__ == "__main__":
    sys.exit(main())

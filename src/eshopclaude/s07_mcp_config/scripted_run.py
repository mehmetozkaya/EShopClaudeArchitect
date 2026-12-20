"""Four runs of the real Claude Code on the MCP setup of the team.

Start it with: python -m eshopclaude.s07_mcp_config.scripted_run
It needs no API key and it calls no model. It starts the Claude Code
that comes inside the package claude-agent-sdk, in the folder
team-setup, with a configuration folder of its own for each run.
So it reads and changes nothing in the configuration of this
computer: a personal server goes into the folder of the run.

Where a person would answer a question of Claude Code, the script
writes the answer into the folder of the run: yes, use the server
of .mcp.json, and yes, trust this folder. Each kept run says which
answers it got.

A run holds commands of Claude Code, such as claude mcp list. Three
runs also hold one session, in which a script takes the place of the
model. The runs are kept in scripted/s07-mcp-config/: one JSON file
and one text file each.
"""

import asyncio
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
from claude_agent_sdk import (
    AssistantMessage,
    ClaudeAgentOptions,
    ResultMessage,
    SystemMessage,
    TextBlock,
    ToolResultBlock,
    ToolUseBlock,
    UserMessage,
)

from eshopclaude.s03_agentic_loops.live_run import result_text
from eshopclaude.s06_reviewer_subagent.scripted_run import (
    NOT_REACHED,
    OTHER_PROVIDERS,
    run_claude_code,
    scrub,
)
from eshopclaude.s06_reviewer_subagent.stand_in_api import (
    MAIN,
    StandIn,
    last_text,
    tool_call,
)
from eshopclaude.s07_mcp_config import catalog_server, notes_server
from eshopclaude.s07_mcp_config.mcp_config import ROOT, TEAM_FOLDER

COMMAND = "python -m eshopclaude.s07_mcp_config.scripted_run"
FOLDER = ROOT / "scripted" / "s07-mcp-config"
CATALOG = catalog_server.SERVER_NAME
NOTES = notes_server.SERVER_NAME
TOKEN_VARIABLE = catalog_server.TOKEN_VARIABLE
DATA_VARIABLE = catalog_server.DATA_VARIABLE
CATALOG_TOOL = f"mcp__{CATALOG}__search_products"
NOTES_TOOL = f"mcp__{NOTES}__search_notes"
RESOURCE_TOOL = "ReadMcpResourceTool"
# A value for the runs with a token. It is not a secret.
PLACEHOLDER_TOKEN = "not-a-real-token"
# No model is called. So no real key of this terminal is passed on.
PLACEHOLDER_KEY = "scripted-run-no-key"
END = "End of the script."
MAX_TURNS = 6
TIMEOUT_SECONDS = 120
TRUST_KEY = "hasTrustDialogAccepted"
APPROVAL_KEY = "enabledMcpjsonServers"
PROBE = "trust-probe"
# These run without a question, as in a pipeline with no person.
ALLOWED_TOOLS = [f"mcp__{CATALOG}__*", f"mcp__{NOTES}__*", RESOURCE_TOOL]

LIST = ["mcp", "list"]
# How one developer adds a personal server: the user scope.
ADD_PERSONAL = [
    "mcp",
    "add",
    "--transport",
    "stdio",
    "--scope",
    "user",
    NOTES,
    "--",
    "python",
    "-m",
    "eshopclaude.s07_mcp_config.notes_server",
]
# The words of a status line of claude mcp list, and our name for it.
STATUS_WORDS = (
    ("Pending approval", "pending approval"),
    ("Failed to connect", "failed to connect"),
    ("Not checked", "not checked"),
    ("Needs authentication", "needs authentication"),
    ("Connected", "connected"),
)
MISSING = re.compile(r"Missing environment variables?: ([A-Za-z0-9_, ]+)")
COLOUR = re.compile(r"\x1b\[[0-9;]*[A-Za-z]")
WRONG_PYTHON = (
    "The command python of this terminal is not the Python of this "
    "environment.\nThe two servers start with the command python. "
    "Activate the virtual\nenvironment of the repository, and start "
    "again. No run was kept."
)
NOT_CONNECTED = (
    "In the run {run}, the server {server} is not connected: its "
    "status is\n{status}. No run was kept."
)

RUNS: list[dict[str, Any]] = [
    {
        "name": "new_clone",
        "watch": (
            "A new clone of the repository: nobody has approved the "
            "server of .mcp.json, and the token is not set."
        ),
        "approved": False,
        "trusted": False,
        "token": False,
        "commands": [LIST],
        "session": None,
    },
    {
        "name": "token_not_set",
        "watch": (
            "The server of .mcp.json is approved, and the token is "
            "still not set. The script calls the tool of the server."
        ),
        "approved": True,
        "trusted": False,
        "token": False,
        "commands": [LIST],
        "session": {
            "tool_search": False,
            "connects": [CATALOG],
            "steps": [
                tool_call(CATALOG_TOOL, query="keyboard"),
                last_text(END),
            ],
        },
    },
    {
        "name": "both_servers",
        "watch": (
            "The token is set. One developer adds a personal server "
            "to the user scope. The script calls a tool of each "
            "server, and it reads the resource of the catalog."
        ),
        "approved": True,
        "trusted": True,
        "token": True,
        "commands": [ADD_PERSONAL, LIST],
        "session": {
            "tool_search": False,
            "connects": [CATALOG, NOTES],
            "steps": [
                tool_call(CATALOG_TOOL, query="keyboard"),
                tool_call(NOTES_TOOL, word="lead time"),
                tool_call(
                    RESOURCE_TOOL,
                    server=CATALOG,
                    uri=catalog_server.SCHEMA_URI,
                ),
                last_text(END),
            ],
        },
    },
    {
        "name": "tool_search_default",
        "watch": (
            "The same two servers, with the default of Claude Code: "
            "tool search is on. The script calls no tool."
        ),
        "approved": True,
        "trusted": True,
        "token": True,
        "commands": [ADD_PERSONAL],
        "session": {
            "tool_search": True,
            "connects": [CATALOG, NOTES],
            "steps": [last_text(END)],
        },
    },
]


def claude_code() -> Path:
    """The Claude Code that comes inside the package claude-agent-sdk."""
    name = "claude.exe" if platform.system() == "Windows" else "claude"
    return Path(claude_agent_sdk.__file__).parent / "_bundled" / name


def run_environment(config: Path, token: bool) -> dict[str, str]:
    """What a run sets, so that it uses nothing of this computer."""
    values = {
        # the configuration folder of the run, and not the one of
        # this computer: no login, and no server of the user
        "CLAUDE_CONFIG_DIR": str(config),
        "ANTHROPIC_API_KEY": PLACEHOLDER_KEY,
        "CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC": "1",
        "CLAUDE_CODE_DISABLE_AUTO_MEMORY": "1",
        "NO_PROXY": "127.0.0.1,localhost",
        "no_proxy": "127.0.0.1,localhost",
    }
    if token:
        values[TOKEN_VARIABLE] = PLACEHOLDER_TOKEN
    return values


def run_command(
    arguments: list[str], config: Path, token: bool
) -> dict[str, Any]:
    """Run one command of Claude Code in the folder team-setup."""
    done = subprocess.run(
        [str(claude_code()), *arguments],
        cwd=TEAM_FOLDER,
        env={**os.environ, **run_environment(config, token)},
        capture_output=True,
        encoding="utf-8",
        errors="replace",
        timeout=TIMEOUT_SECONDS,
    )
    output = COLOUR.sub("", done.stdout + done.stderr)
    return {
        "command": "claude " + " ".join(arguments),
        "exit_code": done.returncode,
        # one kind of line end on every system, and no empty end
        "output": "\n".join(output.splitlines()).strip(),
    }


def trust_the_folder(config: Path) -> None:
    """Say in the folder of the run: this folder is trusted.

    Claude Code keeps what it knows about a project under the path
    of the project, in its own spelling. A server of the local scope
    makes it write that path. So the run adds one and removes it
    again, and then it sets the answer yes to the trust question.
    """
    add = ["mcp", "add", "--scope", "local", PROBE, "--", "python"]
    run_command(add, config, False)
    run_command(["mcp", "remove", PROBE, "--scope", "local"], config, False)
    path = config / ".claude.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    for project in data["projects"].values():
        project[TRUST_KEY] = True
    path.write_text(json.dumps(data, indent=2), encoding="utf-8")


def prepare(config: Path, spec: dict[str, Any]) -> None:
    """Write into the folder of the run what a person would answer.

    Approved: the answer yes to the question of Claude Code about a
    server of .mcp.json, as the user settings keep it. Trusted: the
    answer yes to its trust question about the folder.
    """
    if spec["approved"]:
        settings = {APPROVAL_KEY: [CATALOG]}
        text = json.dumps(settings, indent=2)
        (config / "settings.json").write_text(text, encoding="utf-8")
    if spec["trusted"]:
        trust_the_folder(config)


def claude_code_version(config: Path) -> str:
    """The version, as claude --version prints it."""
    output = run_command(["--version"], config, False)["output"]
    return output.split()[0] if output else "unknown"


def status_in_list(output: str, server: str) -> str:
    """The status of one server in the output of claude mcp list."""
    for line in output.splitlines():
        if line.startswith(f"{server}:"):
            for words, status in STATUS_WORDS:
                if words in line:
                    return status
            return "another status"
    return "not listed"


def missing_variables(output: str) -> list[str]:
    """The variables that Claude Code names as missing."""
    found: list[str] = []
    for match in MISSING.finditer(output):
        found.extend(name.strip() for name in match.group(1).split(","))
    return sorted(name for name in set(found) if name)


def session_options(
    base_url: str, config: Path, spec: dict[str, Any]
) -> ClaudeAgentOptions:
    """The configuration of the session of one run."""
    env = run_environment(config, spec["token"])
    # every request for the model goes to the stand-in
    env["ANTHROPIC_BASE_URL"] = base_url
    # wait for the servers before the session starts, so that the
    # first message of the session holds their real status
    env["MCP_CONNECTION_NONBLOCKING"] = "0"
    env["MCP_CONNECT_TIMEOUT_MS"] = "30000"
    if not spec["session"]["tool_search"]:
        # two tools: send every tool definition with each request
        env["ENABLE_TOOL_SEARCH"] = "false"
    return ClaudeAgentOptions(
        cwd=str(TEAM_FOLDER),
        # user: the personal server. project: the file .mcp.json
        setting_sources=["user", "project"],
        allowed_tools=ALLOWED_TOOLS,
        permission_mode="dontAsk",  # never ask: deny what is not allowed
        max_turns=MAX_TURNS,  # a safety limit, not the way a run ends
        env=env,
    )


def collect(messages: list[Any]) -> dict[str, Any]:
    """The first message of a session, its events and its result."""
    events: list[dict[str, Any]] = []
    found: dict[str, Any] = {
        "servers": None,
        "mcp_tools": None,
        "claude_code": None,
        "events": events,
        "result": None,
    }
    for message in messages:
        if isinstance(message, SystemMessage):
            if message.subtype == "init":
                data = message.data
                found["claude_code"] = data.get("claude_code_version")
                found["servers"] = data.get("mcp_servers")
                found["mcp_tools"] = [
                    name
                    for name in data.get("tools") or []
                    if name.startswith("mcp__")
                ]
        elif isinstance(message, AssistantMessage):
            for block in message.content:
                if isinstance(block, ToolUseBlock):
                    events.append(
                        {
                            "kind": "tool call",
                            "id": block.id,
                            "tool": block.name,
                            "input": block.input,
                        }
                    )
                elif isinstance(block, TextBlock):
                    events.append({"kind": "text", "text": block.text})
        elif isinstance(message, UserMessage):
            if not isinstance(message.content, list):
                continue
            for block in message.content:
                if isinstance(block, ToolResultBlock):
                    text = result_text(block.content)
                    events.append(
                        {
                            "kind": "tool result",
                            "id": block.tool_use_id,
                            "is_error": bool(block.is_error),
                            "text": "\n".join(text.splitlines()),
                        }
                    )
        elif isinstance(message, ResultMessage):
            found["result"] = {
                "subtype": message.subtype,
                "num_turns": message.num_turns,
                "stop_reason": message.stop_reason,
            }
    return found


def make_session(spec: dict[str, Any], config: Path) -> dict[str, Any]:
    """One session of Claude Code, with a script as the model."""
    steps = spec["session"]["steps"]
    stand_in = StandIn(scripts={MAIN: steps}, markers={})
    stand_in.start()
    try:
        options = session_options(stand_in.base_url, config, spec)
        prompt = "Follow your script."
        messages, raised = asyncio.run(run_claude_code(prompt, options))
    finally:
        stand_in.stop()
    session = {
        "tool_search": spec["session"]["tool_search"],
        "options": {
            "setting_sources": options.setting_sources,
            "allowed_tools": options.allowed_tools,
            "permission_mode": options.permission_mode,
            "max_turns": options.max_turns,
            "env": sorted(options.env),
        },
        "script": steps,
        # the names of the tool definitions of each request
        "requests": [one["tools"] for one in stand_in.requests],
        "raised": raised,
    }
    session.update(collect(messages))
    return session


def call_outcomes(session: dict[str, Any]) -> list[dict[str, Any]]:
    """Each call of the script, and what came back."""
    results = {
        event["id"]: event
        for event in session["events"]
        if event["kind"] == "tool result"
    }
    calls = []
    for event in session["events"]:
        if event["kind"] != "tool call":
            continue
        result = results.get(event["id"])
        if result is None:
            outcome = "no result"
        elif result["is_error"]:
            outcome = "error"
        else:
            outcome = "ran"
        values = event["input"]
        what = values.get("query") or values.get("word") or values.get("uri")
        calls.append(
            {"tool": event["tool"], "what": what or "", "outcome": outcome}
        )
    return calls


def run_checks(run: dict[str, Any]) -> dict[str, Any]:
    """What happened, counted by code and not by a reader."""
    listed = None
    missing: list[str] = []
    for command in run["commands"]:
        if command["command"] == "claude " + " ".join(LIST):
            listed = {
                server: status_in_list(command["output"], server)
                for server in (CATALOG, NOTES)
            }
            missing = missing_variables(command["output"])
    checks: dict[str, Any] = {
        "listed": listed,
        "missing_variables": missing,
        "session": None,
    }
    session = run["session"]
    if session is not None:
        first = session["requests"][0] if session["requests"] else []
        calls = call_outcomes(session)
        errors = [
            event["text"]
            for event in session["events"]
            if event["kind"] == "tool result" and event["is_error"]
        ]
        reference = "${" + TOKEN_VARIABLE + "}"
        checks["session"] = {
            "servers": {
                one["name"]: [one.get("status"), one.get("source")]
                for one in session["servers"] or []
            },
            "mcp_tools": session["mcp_tools"],
            "first_request_tools": len(first),
            "first_request_mcp_tools": [
                name for name in first if name.startswith("mcp__")
            ],
            "first_request_has_tool_search": "ToolSearch" in first,
            "calls": calls,
            "reference_reached_the_server": any(
                reference in text for text in errors
            ),
        }
    return checks


def run_to_text(run: dict[str, Any]) -> str:
    """The run for a reader."""
    yes_no = {True: "yes", False: "no"}
    answer = {True: "yes", False: "not answered"}
    token = "a placeholder value" if run["token"] else "not set"
    lines = [
        f"Scripted run of {run['date']}: Claude Code "
        f"{run['claude_code']} inside claude-agent-sdk {run['sdk']}",
        "Claude Code is real. No model is called.",
        f"Command: {run['command']}",
        f"Run: {run['name']}",
        f"Watch: {run['watch']}",
        "Folder of the run: team-setup, with a configuration folder "
        "of its own",
        "Answers that the script wrote in the place of a person:",
        f"  use the server of .mcp.json: {answer[run['approved']]}",
        f"  trust this folder: {answer[run['trusted']]}",
        f"{TOKEN_VARIABLE} in the environment: {token}",
    ]
    for command in run["commands"]:
        lines.append(f"$ {command['command']}")
        lines.extend(
            f"  {line}".rstrip() for line in command["output"].splitlines()
        )
        lines.append(f"  (exit code {command['exit_code']})")
    if run["user_scope"] is not None:
        entry = json.dumps(run["user_scope"])
        lines.append(f"User scope, the entry that Claude Code wrote: {entry}")
    session = run["session"]
    checks = run["checks"]
    if session is not None:
        search = "on, the default" if session["tool_search"] else "off"
        lines.append(
            "Session: the model is a script. Tool search: " + search
        )
        for one in session["servers"] or []:
            lines.append(
                f"Session, first message: server {one['name']}, "
                f"status {one.get('status')}, source {one.get('source')}"
            )
        lines.append(
            f"Session, first message: MCP tools {session['mcp_tools']}"
        )
        inside = checks["session"]
        lines.append(
            f"Claude Code, first request: "
            f"{inside['first_request_tools']} tool definitions. Of MCP "
            f"servers: {inside['first_request_mcp_tools']}"
        )
        for event in session["events"]:
            if event["kind"] == "tool call":
                arguments = json.dumps(event["input"])
                lines.append(f"Script, tool call: {event['tool']} {arguments}")
            elif event["kind"] == "tool result":
                mark = ", error" if event["is_error"] else ""
                text = event["text"].rstrip()
                lines.append(f"Claude Code, tool result{mark}: {text}")
            else:
                lines.append(f"Script, text: {event['text']}")
        result = session["result"]
        if result is not None:
            lines.append(
                f"Result: subtype={result['subtype']}, "
                f"num_turns={result['num_turns']}, "
                f"stop_reason={result['stop_reason']}"
            )
        if session["raised"] is not None:
            lines.append(f"Raised: {session['raised']}")
    if checks["listed"] is not None:
        for server, status in checks["listed"].items():
            if status != "not listed":
                lines.append(f"Check: claude mcp list, {server}: {status}")
        missing = ", ".join(checks["missing_variables"]) or "none"
        lines.append(
            f"Check: variables that Claude Code names as missing: {missing}"
        )
    if session is not None:
        inside = checks["session"]
        for server, (status, source) in inside["servers"].items():
            lines.append(
                f"Check: session, {server}: {status}, source {source}"
            )
        has = yes_no[inside["first_request_has_tool_search"]]
        lines.extend(
            [
                "Check: MCP tool definitions in the first request: "
                f"{len(inside['first_request_mcp_tools'])}",
                f"Check: ToolSearch in the first request: {has}",
            ]
        )
        for call in inside["calls"]:
            lines.append(
                f"Check: {call['tool']}, {call['what']}: {call['outcome']}"
            )
        if not run["token"]:
            reached = yes_no[inside["reference_reached_the_server"]]
            lines.append(
                "Check: the text ${" + TOKEN_VARIABLE + "} reached "
                f"the server: {reached}"
            )
    return "\n".join(lines) + "\n"


def make_run(spec: dict[str, Any], work: Path) -> dict[str, Any]:
    """Make one run and return what it held."""
    config = work / f"config-{spec['name']}"
    config.mkdir()
    prepare(config, spec)
    date = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    commands = [
        run_command(arguments, config, spec["token"])
        for arguments in spec["commands"]
    ]
    user_scope = None
    if ADD_PERSONAL in spec["commands"]:
        text = (config / ".claude.json").read_text(encoding="utf-8")
        user_scope = json.loads(text).get("mcpServers")
    session = None
    if spec["session"] is not None:
        session = make_session(spec, config)
    run = {
        "kind": "scripted run",
        "date": date,
        "command": COMMAND,
        "python": platform.python_version(),
        "sdk": claude_agent_sdk.__version__,
        "claude_code": claude_code_version(config),
        "name": spec["name"],
        "watch": spec["watch"],
        "approved": spec["approved"],
        "trusted": spec["trusted"],
        "token": spec["token"],
        "commands": commands,
        "user_scope": user_scope,
        "session": session,
    }
    run["checks"] = run_checks(run)
    return run


def keep(run: dict[str, Any], work: Path) -> str:
    """Keep the two files of a run, and return its text."""
    plain = json.loads(scrub(json.dumps(run), work))
    text = run_to_text(plain)
    kept = json.dumps(plain, indent=2, ensure_ascii=False) + "\n"
    FOLDER.mkdir(parents=True, exist_ok=True)
    (FOLDER / f"{run['name']}.json").write_text(kept, encoding="utf-8")
    (FOLDER / f"{run['name']}.txt").write_text(text, encoding="utf-8")
    home = Path.home()
    if str(home) in kept or home.as_posix() in kept or home.name in kept:
        print(f"WARNING: {run['name']} holds a path of this computer.")
    return text


def python_of_the_path() -> str | None:
    """The environment of the command python of this terminal.

    Claude Code starts the two servers with the command python, as
    .mcp.json says. None: the terminal has no such command.
    """
    command = shutil.which("python")
    if command is None:
        return None
    try:
        done = subprocess.run(
            [command, "-c", "import sys; print(sys.prefix)"],
            capture_output=True,
            encoding="utf-8",
            errors="replace",
            timeout=TIMEOUT_SECONDS,
        )
    except OSError:
        return None
    return done.stdout.strip() if done.returncode == 0 else None


def is_this_python(prefix: str | None) -> bool:
    """Is that the environment in which this script runs?"""
    return (
        prefix is not None
        and os.path.isdir(prefix)
        and os.path.samefile(prefix, sys.prefix)
    )


def problem_of(run: dict[str, Any], spec: dict[str, Any]) -> str | None:
    """Why the runs must not be kept. None: this run is as planned."""
    session = run["session"]
    if session is None:
        return None
    if not session["requests"]:
        return NOT_REACHED
    servers = run["checks"]["session"]["servers"]
    for server in spec["session"]["connects"]:
        status = servers.get(server, [None])[0]
        if status != "connected":
            return NOT_CONNECTED.format(
                run=run["name"], server=server, status=status
            )
    return None


def main() -> int:
    """Make the four runs. Keep and print them when all are as planned."""
    # a terminal that cannot show a sign of the output prints "?"
    sys.stdout.reconfigure(errors="replace")
    for name in (*OTHER_PROVIDERS, TOKEN_VARIABLE, DATA_VARIABLE):
        if os.environ.get(name):
            print(f"{name} is set in this terminal. Start again without it.")
            return 1
    if not claude_code().is_file():
        print(f"The package claude-agent-sdk holds no {claude_code().name}.")
        return 1
    if not is_this_python(python_of_the_path()):
        print(WRONG_PYTHON)
        return 1
    work = Path(tempfile.mkdtemp(prefix="eshopclaude-scripted-"))
    try:
        runs = []
        for spec in RUNS:
            run = make_run(spec, work)
            problem = problem_of(run, spec)
            if problem is not None:
                print(problem)
                return 1
            runs.append(run)
        for run in runs:
            print(keep(run, work))
    finally:
        shutil.rmtree(work, ignore_errors=True)
    print(f"Kept: scripted/s07-mcp-config/ ({len(RUNS)} runs)")
    return 0


if __name__ == "__main__":
    sys.exit(main())

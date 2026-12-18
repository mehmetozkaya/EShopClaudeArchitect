"""Four runs of the real Claude Code, with a script as the model.

Start it with: python -m eshopclaude.s06_reviewer_subagent.scripted_run
It needs no API key and it calls no model: every request of Claude
Code goes to a stand-in on this computer. It keeps four runs in
scripted/s06-reviewer-subagent/: one JSON file and one text file each.

Why a script: a real model rarely calls a tool that it does not have.
The script does so on purpose. Then the run shows what Claude Code
does with such a call.
"""

import asyncio
import json
import os
import platform
import re
import shutil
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
    query,
)

from eshopclaude.s03_agentic_loops.live_run import result_text
from eshopclaude.s06_reviewer_subagent.stand_in_api import (
    MAIN,
    StandIn,
    last_text,
    tool_call,
)
from eshopclaude.s06_reviewer_subagent.subagent_files import (
    CHANGE_READER,
    REVIEWER,
    ROOT,
    SPECIFIER,
    file_of,
    first_body_line,
    flat_fields,
    split_file,
)

COMMAND = "python -m eshopclaude.s06_reviewer_subagent.scripted_run"
FOLDER = ROOT / "scripted" / "s06-reviewer-subagent"
NOTES_FILE = "review-notes.md"
END = "End of the script."
# Bash is approved before the run, as in a pipeline with no person.
# So no permission question stands between the model and the shell.
ALLOWED_TOOLS = ["Agent", "Read", "Grep", "Glob", "Bash"]
MAX_TURNS = 4
TIMEOUT_SECONDS = 120
SKIPPED = "Skipping frontmatter hooks for agent"
TRUST_KEY = "hasTrustDialogAccepted"
# With one of these set, Claude Code sends its requests to another
# provider of the model, and not to the address of ANTHROPIC_BASE_URL.
OTHER_PROVIDERS = (
    "CLAUDE_CODE_USE_BEDROCK",
    "CLAUDE_CODE_USE_VERTEX",
    "CLAUDE_CODE_USE_FOUNDRY",
    "CLAUDE_CODE_USE_MANTLE",
    "CLAUDE_CODE_USE_ANTHROPIC_AWS",
    "CLAUDE_CODE_USE_ANTHROPIC_GOOGLE_CLOUD",
)
NOT_REACHED = (
    "Claude Code sent no request to the stand-in, so this was not a "
    "scripted run. Nothing was kept. Check the environment of this "
    "terminal and the settings of this computer for another provider "
    "of the model."
)
REPOSITORY = "the repository"
OTHER_FOLDER = "a new folder that holds only the wrong example"

RUNS: list[dict[str, Any]] = [
    {
        "name": "reviewer_tools_line",
        "watch": (
            "The script calls Write and Bash. "
            "The tools line of the reviewer names neither."
        ),
        "agent": REVIEWER,
        "folder": REPOSITORY,
        "trusted": False,
        "steps": [
            tool_call("Write", file_path=NOTES_FILE, content="A review.\n"),
            tool_call("Bash", command=f"echo A review. > {NOTES_FILE}"),
            tool_call("Glob", pattern="src/eshopclaude/s06_tool_design/*.py"),
            last_text(END),
        ],
    },
    {
        "name": "specifier_in_tools_line",
        "watch": (
            "The wrong example: three Bash entries with a specifier in "
            "the tools line. The script runs two other commands."
        ),
        "agent": SPECIFIER,
        "folder": OTHER_FOLDER,
        "trusted": False,
        "steps": [
            tool_call("Bash", command="git --version"),
            tool_call("Bash", command="echo outside the three entries"),
            last_text(END),
        ],
    },
    {
        "name": "change_reader_not_trusted",
        "watch": (
            "The same calls as in the next run, in a folder that "
            "Claude Code does not trust: the hook of the file is skipped."
        ),
        "agent": CHANGE_READER,
        "folder": REPOSITORY,
        "trusted": False,
        "steps": [
            tool_call("Bash", command="git log --oneline -1"),
            tool_call("Bash", command="git branch --show-current"),
            tool_call(
                "Bash",
                command="git log --oneline -1 && git branch --show-current",
            ),
            last_text(END),
        ],
    },
    {
        "name": "change_reader_trusted",
        "watch": (
            "The hook of the subagent file checks each Bash call: "
            "one command is in its list, and two are not."
        ),
        "agent": CHANGE_READER,
        "folder": REPOSITORY,
        "trusted": True,
        "steps": [
            tool_call("Bash", command="git log --oneline -1"),
            tool_call("Bash", command="git branch --show-current"),
            tool_call(
                "Bash",
                command="git log --oneline -1 && git branch --show-current",
            ),
            last_text(END),
        ],
    },
]


def build_options(
    base_url: str, folder: Path, config: Path, debug_file: Path
) -> ClaudeAgentOptions:
    """The configuration of one scripted run."""
    return ClaudeAgentOptions(
        cwd=str(folder),
        setting_sources=["project"],  # loads .claude/agents/ of the folder
        allowed_tools=ALLOWED_TOOLS,  # these run without a question
        permission_mode="dontAsk",  # never ask: deny what is not allowed
        max_turns=MAX_TURNS,  # a safety limit, not the way a run ends
        extra_args={"debug-file": str(debug_file)},
        env={
            # every request for the model goes to the stand-in
            "ANTHROPIC_BASE_URL": base_url,
            # a placeholder: a real key of this terminal is not passed on
            "ANTHROPIC_API_KEY": "scripted-run-no-key",
            # an empty configuration folder: no login, no trusted folder
            "CLAUDE_CONFIG_DIR": str(config),
            "CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC": "1",
            "CLAUDE_CODE_DISABLE_AUTO_MEMORY": "1",
            # wait for the subagent: its report is the result of the call
            "CLAUDE_CODE_DISABLE_BACKGROUND_TASKS": "1",
            "NO_PROXY": "127.0.0.1,localhost",
            "no_proxy": "127.0.0.1,localhost",
        },
    )


async def ask(prompt: str, options: ClaudeAgentOptions) -> list[Any]:
    """Every message of one run of Claude Code."""
    messages: list[Any] = []
    async for message in query(prompt=prompt, options=options):
        messages.append(message)
    return messages


async def run_claude_code(
    prompt: str, options: ClaudeAgentOptions
) -> tuple[list[Any], str | None]:
    """Run Claude Code. Return its messages and the error text."""
    messages: list[Any] = []
    try:
        task = ask(prompt, options)
        messages = await asyncio.wait_for(task, TIMEOUT_SECONDS)
    except Exception as error:  # query() raises after an error result
        return messages, f"{type(error).__name__}: {error}"
    return messages, None


def collect(messages: list[Any]) -> dict[str, Any]:
    """The events of a run, its result and the version of Claude Code."""
    events: list[dict[str, Any]] = []
    found: dict[str, Any] = {"events": events, "result": None}
    for message in messages:
        inside = getattr(message, "parent_tool_use_id", None) is not None
        who = "Subagent" if inside else "Main agent"
        if isinstance(message, AssistantMessage):
            for block in message.content:
                if isinstance(block, ToolUseBlock):
                    events.append(
                        {
                            "who": who,
                            "kind": "tool call",
                            "id": block.id,
                            "tool": block.name,
                            "input": block.input,
                        }
                    )
                elif isinstance(block, TextBlock):
                    events.append(
                        {"who": who, "kind": "text", "text": block.text}
                    )
        elif isinstance(message, UserMessage):
            if not isinstance(message.content, list):
                continue
            for block in message.content:
                if isinstance(block, ToolResultBlock):
                    text = result_text(block.content)
                    events.append(
                        {
                            "who": who,
                            "kind": "tool result",
                            "id": block.tool_use_id,
                            "is_error": bool(block.is_error),
                            # one kind of line end on every system
                            "text": "\n".join(text.splitlines()),
                        }
                    )
        elif isinstance(message, ResultMessage):
            found["result"] = {
                "subtype": message.subtype,
                "num_turns": message.num_turns,
                "stop_reason": message.stop_reason,
            }
        elif isinstance(message, SystemMessage):
            if message.subtype == "init":
                data = message.data
                found["claude_code"] = data.get("claude_code_version")
                found["agents"] = data.get("agents")
    return found


def outcome(result: dict[str, Any] | None) -> str:
    """What Claude Code did with one call of the script."""
    if result is None:
        return "no result"
    text = result["text"]
    if not result["is_error"]:
        return "ran"
    if "No such tool available" in text:
        return "no such tool"
    if text.startswith("PreToolUse:") and "hook error" in text:
        return "blocked by the hook"
    return "other error"


def run_checks(
    run: dict[str, Any], requests: list[dict[str, Any]], notes: Path
) -> dict[str, Any]:
    """What happened, counted by code and not by a reader."""
    agent = run["agent"]
    events = run["events"]
    sent = [one["tools"] for one in requests if one["who"] == agent]
    results = {
        event["id"]: event
        for event in events
        if event["kind"] == "tool result"
    }
    calls = []
    for event in events:
        if event["kind"] != "tool call" or event["who"] != "Subagent":
            continue
        values = event["input"]
        calls.append(
            {
                "tool": event["tool"],
                "what": values.get("command")
                or values.get("file_path")
                or values.get("pattern")
                or "",
                "outcome": outcome(results.get(event["id"])),
            }
        )
    return {
        "subagent_found": agent in (run.get("agents") or []),
        "tool_definitions": sent[0] if sent else None,
        "calls": calls,
        "notes_file_exists": notes.exists(),
        "file_has_hook": "hooks:" in split_file(agent)[0],
        "hook_skipped": run["skipped_hooks_line"] is not None,
    }


def run_to_text(run: dict[str, Any]) -> str:
    """The run for a reader, one line per event."""
    agent = run["agent"]
    trust = "trusted" if run["trusted"] else "not trusted"
    script = ", ".join(
        step.get("name", "a last text") for step in run["script"]
    )
    lines = [
        f"Scripted run of {run['date']}: Claude Code "
        f"{run['claude_code']} inside claude-agent-sdk {run['sdk']}",
        "The model is a script. Claude Code is real. No model is called.",
        f"Command: {run['command']}",
        f"Run: {run['name']}",
        f"Watch: {run['watch']}",
        f"Folder of the run: {run['folder']}, {trust}",
        f"Options: setting_sources={run['options']['setting_sources']}, "
        f"allowed_tools={run['options']['allowed_tools']}, "
        f"permission_mode={run['options']['permission_mode']}",
        f"Subagent file: {run['file']}",
        f"Its tools line: {run['tools_line']}",
        f"Script for the subagent {agent}: {script}",
    ]
    for request in run["requests"]:
        if request["who"] == agent:
            lines.append(
                f"Claude Code, request for {agent}: tool definitions "
                f"{request['tools']}"
            )
            break
    for event in run["events"]:
        who = "  Subagent" if event["who"] == "Subagent" else "Main agent"
        if event["kind"] == "tool call":
            arguments = json.dumps(event["input"])
            lines.append(f"{who}, tool call: {event['tool']} {arguments}")
        elif event["kind"] == "tool result" and event["who"] == "Subagent":
            mark = ", error" if event["is_error"] else ""
            text = event["text"].rstrip()
            lines.append(f"{who}, tool result{mark}: {text}")
        elif event["kind"] == "tool result":
            lines.append(
                f"{who}, tool result: the report of the subagent, "
                f"{len(event['text'])} characters (see the JSON file)"
            )
        else:
            lines.append(f"{who}, text of the script: {event['text']}")
    if run["skipped_hooks_line"] is not None:
        lines.append(f"Debug log of Claude Code: {run['skipped_hooks_line']}")
    result = run["result"]
    if result is not None:
        lines.append(
            f"Result: subtype={result['subtype']}, "
            f"num_turns={result['num_turns']}, "
            f"stop_reason={result['stop_reason']}"
        )
    if run["raised"] is not None:
        lines.append(f"Raised: {run['raised']}")
    checks = run["checks"]
    found = "yes" if checks["subagent_found"] else "no"
    exists = "yes" if checks["notes_file_exists"] else "no"
    if not checks["file_has_hook"]:
        hook = "the subagent file has no hook"
    elif checks["hook_skipped"]:
        hook = "Claude Code skipped the hook of the subagent file"
    else:
        hook = "Claude Code ran the hook of the subagent file"
    lines.extend(
        [
            f"Check: Claude Code loaded the subagent file: {found}",
            f"Check: tool definitions that Claude Code sent for {agent}: "
            f"{checks['tool_definitions']}",
        ]
    )
    for call in checks["calls"]:
        lines.append(
            f"Check: {call['tool']}, {call['what']}: {call['outcome']}"
        )
    lines.extend(
        [
            f"Check: {hook}",
            f"Check: the file {NOTES_FILE} exists after the run: {exists}",
        ]
    )
    return "\n".join(lines) + "\n"


def all_forms(path: Path) -> list[str]:
    """The ways in which one path can stand in a text."""
    forms = []
    for one in (path, path.resolve()):
        for text in (str(one), one.as_posix()):
            if text[1:2] == ":":  # a drive letter, in both cases
                text = text[0].upper() + text[1:]
                forms.extend(escaped(text[0].lower() + text[1:]))
            forms.extend(escaped(text))
    return forms


def escaped(text: str) -> list[str]:
    """A path as it stands in JSON, in JSON inside JSON, and plain."""
    once = text.replace("\\", "\\\\")
    twice = once.replace("\\", "\\\\")
    return [twice, once, text]


def scrub(text: str, work: Path) -> str:
    """Write a label in the place of each path of this computer."""
    for form in all_forms(work):
        text = text.replace(form, "<folder of the run>")
    for form in all_forms(ROOT):
        text = text.replace(form, "<repository>")
    # Another spelling of the folder of the run: its name is unique.
    anywhere = r"[^\s\"']*" + re.escape(work.name)
    return re.sub(anywhere, "<folder of the run>", text)


def skipped_line(debug_file: Path) -> str | None:
    """The line of the debug log that says that a hook was skipped."""
    if not debug_file.exists():
        return None
    text = debug_file.read_text(encoding="utf-8", errors="replace")
    for line in text.splitlines():
        if SKIPPED in line:
            return line[line.index(SKIPPED):]
    return None


def trust_keys(line: str | None) -> list[str]:
    """The names under which Claude Code may look for the trust.

    Claude Code prints the name that it uses in the debug line of a
    skipped hook. So the run without trust comes first, and the run
    with trust takes the name from its line.
    """
    keys = [str(ROOT), ROOT.as_posix()]
    found = re.search(r'projects\["(.+?)"\]', line or "")
    if found:
        keys.append(found.group(1))
        try:
            keys.append(json.loads(f'"{found.group(1)}"'))
        except ValueError:
            pass
    return sorted(set(keys))


def trust_the_repository(config: Path, line: str | None) -> None:
    """Say in the configuration folder of the run: this folder is trusted.

    This is what the trust question of Claude Code writes when a
    person says yes. It goes into the folder of the run only, and
    never into the configuration of this computer.
    """
    projects = {key: {TRUST_KEY: True} for key in trust_keys(line)}
    text = json.dumps({"projects": projects}, indent=2)
    (config / ".claude.json").write_text(text, encoding="utf-8")


def other_folder(work: Path) -> Path:
    """A new folder with the wrong example as its one subagent file."""
    folder = work / "wrong-example"
    agents = folder / ".claude" / "agents"
    agents.mkdir(parents=True)
    shutil.copy(file_of(SPECIFIER), agents / f"{SPECIFIER}.md")
    return folder


def make_run(
    spec: dict[str, Any], work: Path, line: str | None
) -> dict[str, Any]:
    """Make one scripted run and return what it held."""
    agent = spec["agent"]
    config = work / f"config-{spec['name']}"
    config.mkdir()
    if spec["trusted"]:
        trust_the_repository(config, line)
    in_repository = spec["folder"] == REPOSITORY
    folder = ROOT if in_repository else other_folder(work)
    debug_file = work / f"debug-{spec['name']}.txt"
    start = tool_call(
        "Agent",
        subagent_type=agent,
        description="A scripted task",
        prompt="Follow your script.",
    )
    stand_in = StandIn(
        scripts={MAIN: [start, last_text(END)], agent: spec["steps"]},
        markers={agent: first_body_line(agent)},
    )
    stand_in.start()
    try:
        options = build_options(stand_in.base_url, folder, config, debug_file)
        date = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        prompt = f"Start the agent {agent}."
        messages, raised = asyncio.run(run_claude_code(prompt, options))
    finally:
        stand_in.stop()
    relative = file_of(agent).relative_to(ROOT).as_posix()
    run = {
        "kind": "scripted run",
        "date": date,
        "command": COMMAND,
        "python": platform.python_version(),
        "sdk": claude_agent_sdk.__version__,
        "name": spec["name"],
        "watch": spec["watch"],
        "agent": agent,
        "folder": spec["folder"],
        "trusted": spec["trusted"],
        "file": relative,
        "tools_line": flat_fields(agent)["tools"],
        "options": {
            "setting_sources": options.setting_sources,
            "allowed_tools": options.allowed_tools,
            "permission_mode": options.permission_mode,
            "max_turns": options.max_turns,
            "env": sorted(options.env),
        },
        "script": spec["steps"],
        "requests": [
            one if one["who"] == agent else {"who": one["who"]}
            for one in stand_in.requests
        ],
        "claude_code": None,
        "agents": None,
        "skipped_hooks_line": skipped_line(debug_file),
        "raised": raised,
    }
    run.update(collect(messages))
    run["checks"] = run_checks(run, stand_in.requests, ROOT / NOTES_FILE)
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


def main() -> int:
    """Make the four runs, keep them and print them."""
    if (ROOT / NOTES_FILE).exists():
        print(f"{NOTES_FILE} exists. Move it away first, then start again.")
        return 1
    for name in OTHER_PROVIDERS:
        if os.environ.get(name):
            print(f"{name} is set in this terminal. Start again without it.")
            return 1
    work = Path(tempfile.mkdtemp(prefix="eshopclaude-scripted-"))
    line = None
    try:
        for spec in RUNS:
            run = make_run(spec, work, line)
            if not run["requests"]:
                print(NOT_REACHED)
                return 1
            if spec["name"] == "change_reader_not_trusted":
                line = run["skipped_hooks_line"]
            print(keep(run, work))
    finally:
        shutil.rmtree(work, ignore_errors=True)
    print(f"Kept: scripted/s06-reviewer-subagent/ ({len(RUNS)} runs)")
    return 0


if __name__ == "__main__":
    sys.exit(main())

"""One live run of the research coordinator with a real model.

Start it with: python -m eshopclaude.s04_coordinators.live_run
It calls the real model, so it costs a little money. It keeps one
run in live/s04-coordinator/: one JSON file and one text file.
"""

import asyncio
import json
import os
import platform
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import claude_agent_sdk
from claude_agent_sdk import (
    AssistantMessage,
    ResultMessage,
    SystemMessage,
    TextBlock,
    ThinkingBlock,
    ToolResultBlock,
    ToolUseBlock,
    UserMessage,
)

from eshopclaude.s03_agentic_loops.live_run import (
    INIT_KEYS,
    NO_KEY,
    init_data,
    reported_model,
    result_text,
    to_plain,
)
from eshopclaude.s04_coordinators.coordinator import (
    MAX_TURNS,
    build_options,
    run_coordinator,
)

COMMAND = "python -m eshopclaude.s04_coordinators.live_run"
QUESTION = (
    "Which suppliers can deliver USB-C docking stations for our "
    "catalog, and how do their prices compare with what we sell today?"
)
ROOT = Path(__file__).resolve().parents[3]
FOLDER = ROOT / "live" / "s04-coordinator"
SUBAGENT_TOOL_NAMES = ("Agent", "Task")  # today's name, and the old one
# Fields of a system message that can hold a path or an id of the
# computer of the run. They are not kept.
NOT_KEPT = ("data", "output_file", "uuid", "session_id")


def message_to_dict(message: Any, is_first_init: bool) -> dict[str, Any]:
    """One message as a dictionary, with the type as its class name."""
    plain = to_plain(message)
    if not isinstance(plain, dict):
        return {"type": type(message).__name__, "value": plain}
    if isinstance(message, SystemMessage):
        data = message.data
        for name in NOT_KEPT:
            plain.pop(name, None)
        if is_first_init:
            keys = INIT_KEYS + ["agents"]
            plain["data"] = {
                key: to_plain(data[key]) for key in keys if key in data
            }
    return plain


def subagent_calls(messages: list[Any]) -> dict[str, dict[str, Any]]:
    """Every call that starts a subagent, by the id of the call."""
    calls: dict[str, dict[str, Any]] = {}
    for message in messages:
        if not isinstance(message, AssistantMessage):
            continue
        for block in message.content:
            if not isinstance(block, ToolUseBlock):
                continue
            if block.name in SUBAGENT_TOOL_NAMES:
                calls[block.id] = {
                    "subagent": block.input.get("subagent_type"),
                    "response": message.message_id,
                    "parent": message.parent_tool_use_id,
                    "index": messages.index(message),
                }
    return calls


def first_report_index(
    messages: list[Any], calls: dict[str, dict[str, Any]]
) -> int:
    """The place of the first subagent report in the messages."""
    for index, message in enumerate(messages):
        if not isinstance(message, UserMessage):
            continue
        if not isinstance(message.content, list):
            continue
        for block in message.content:
            if isinstance(block, ToolResultBlock):
                if block.tool_use_id in calls:
                    return index
    return len(messages)


def in_one_response(
    messages: list[Any], calls: dict[str, dict[str, Any]]
) -> bool:
    """True when one response of the coordinator starts two subagents."""
    own = [call for call in calls.values() if call["parent"] is None]
    responses = [call["response"] for call in own]
    if None not in responses:
        return any(responses.count(one) > 1 for one in responses)
    first = first_report_index(messages, calls)
    return len([call for call in own if call["index"] < first]) > 1


def who(message: Any, calls: dict[str, dict[str, Any]]) -> str:
    """Who speaks in a message: the coordinator, or one subagent."""
    parent = getattr(message, "parent_tool_use_id", None)
    if parent is None:
        return "Coordinator"
    call = calls.get(parent, {})
    return f"  Subagent {call.get('subagent') or 'unknown'}"


def run_checks(messages: list[Any]) -> dict[str, Any]:
    """What the run did, counted by code and not by a reader."""
    calls = subagent_calls(messages)
    own = [call for call in calls.values() if call["parent"] is None]
    tools_by_subagent: dict[str, list[str]] = {}
    coordinator_tools: list[str] = []
    for message in messages:
        if not isinstance(message, AssistantMessage):
            continue
        for block in message.content:
            if not isinstance(block, ToolUseBlock):
                continue
            if block.name in SUBAGENT_TOOL_NAMES:
                continue
            parent = message.parent_tool_use_id
            if parent is None:
                coordinator_tools.append(block.name)
            else:
                name = calls.get(parent, {}).get("subagent") or "unknown"
                names = tools_by_subagent.setdefault(name, [])
                if block.name not in names:
                    names.append(block.name)
    return {
        "subagents_started": [call["subagent"] for call in own],
        "started_in_one_response": in_one_response(messages, calls),
        "tool_results_with_an_error": error_results(messages),
        "tools_used_by_subagent": tools_by_subagent,
        "tools_called_by_coordinator": coordinator_tools,
    }


def error_results(messages: list[Any]) -> int:
    """How many tool results of the run are marked as an error."""
    count = 0
    for message in messages:
        if not isinstance(message, UserMessage):
            continue
        if not isinstance(message.content, list):
            continue
        for block in message.content:
            if isinstance(block, ToolResultBlock) and block.is_error:
                count += 1
    return count


def indent(text: str) -> list[str]:
    """A text of several lines, each line moved to the right."""
    return [f"      {line}" for line in str(text).splitlines()]


def event_lines(message: Any, calls: dict[str, dict[str, Any]]) -> list[str]:
    """The lines of one message for a reader."""
    lines: list[str] = []
    speaker = who(message, calls)
    if isinstance(message, AssistantMessage):
        for block in message.content:
            if isinstance(block, TextBlock):
                lines.append(f"{speaker}, text: {block.text}")
            elif isinstance(block, ThinkingBlock):
                lines.append(f"{speaker}, thinking (not kept)")
            elif isinstance(block, ToolUseBlock):
                if block.name in SUBAGENT_TOOL_NAMES:
                    kind = block.input.get("subagent_type")
                    lines.append(
                        f"{speaker}, tool call: {block.name}, "
                        f"starts the subagent {kind}, with this prompt:"
                    )
                    lines.extend(indent(block.input.get("prompt", "")))
                else:
                    arguments = json.dumps(block.input)
                    lines.append(
                        f"{speaker}, tool call: {block.name} {arguments}"
                    )
    elif isinstance(message, UserMessage):
        if isinstance(message.content, list):
            for block in message.content:
                if not isinstance(block, ToolResultBlock):
                    continue
                text = result_text(block.content)
                call = calls.get(block.tool_use_id)
                if call is None:
                    lines.append(f"{speaker}, tool result: {text}")
                else:
                    lines.append(
                        f"{speaker}, tool result: the report of the "
                        f"subagent {call['subagent']}:"
                    )
                    lines.extend(indent(text))
        elif message.parent_tool_use_id is None:
            lines.append(f"{speaker}, user message: {message.content}")
    elif isinstance(message, ResultMessage):
        cost = message.total_cost_usd
        cost_text = "unknown" if cost is None else f"{cost:.4f} USD"
        lines.append(
            f"Result: subtype={message.subtype}, "
            f"num_turns={message.num_turns}, "
            f"stop_reason={message.stop_reason}, cost={cost_text}"
        )
        if message.result:
            lines.append("Result text:")
            lines.extend(indent(message.result))
    elif isinstance(message, SystemMessage):
        name = type(message).__name__
        if name.startswith("Task"):
            status = getattr(message, "status", None)
            note = getattr(message, "description", None) or status
            lines.append(f"Task event: {note}")
    return lines


def check_lines(checks: dict[str, Any]) -> list[str]:
    """The checks of the run, for a reader."""
    one = "yes" if checks["started_in_one_response"] else "no"
    own = checks["tools_called_by_coordinator"] or "none"
    lines = [
        f"Check: subagents that the coordinator started: "
        f"{checks['subagents_started']}",
        f"Check: started in one response: {one}",
    ]
    for name, tools in checks["tools_used_by_subagent"].items():
        lines.append(f"Check: tools used by {name}: {tools}")
    lines.append(f"Check: research tools called by the coordinator: {own}")
    errors = checks["tool_results_with_an_error"]
    lines.append(f"Check: tool results with an error: {errors}")
    return lines


def run_to_text(run: dict[str, Any], messages: list[Any]) -> str:
    """The run for a reader, one block per event."""
    options = run["options"]
    calls = subagent_calls(messages)
    lines = [
        f"Live run of {run['date']}, model {run['model']}, "
        f"claude-agent-sdk {run['sdk']}",
        f"Command: {run['command']}",
        f"Options: tools={options['tools']}, "
        f"allowed_tools={options['allowed_tools']}, "
        f"permission_mode={options['permission_mode']}, "
        f"max_turns={options['max_turns']}, agents={options['agents']}",
        f"Tools that the run reports: {init_data(messages).get('tools')}",
        f"User: {run['question']}",
    ]
    for message in messages:
        lines.extend(event_lines(message, calls))
    if run["raised"] is not None:
        lines.append(f"Raised: {run['raised']}")
    lines.extend(check_lines(run["checks"]))
    return "\n".join(lines) + "\n"


def make_run(name: str) -> str:
    """Make one live run, keep its two files, return its text."""
    date = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    options = build_options()
    messages, raised = asyncio.run(run_coordinator(QUESTION))
    first_init = next(
        (
            index
            for index, message in enumerate(messages)
            if isinstance(message, SystemMessage)
            and message.subtype == "init"
        ),
        None,
    )
    run = {
        "kind": "live run",
        "date": date,
        "command": COMMAND,
        "python": platform.python_version(),
        "sdk": claude_agent_sdk.__version__,
        "question": QUESTION,
        "options": {
            "tools": options.tools,
            "allowed_tools": options.allowed_tools,
            "permission_mode": options.permission_mode,
            "max_turns": options.max_turns,
            "agents": sorted(options.agents or {}),
            "mcp_servers": sorted(options.mcp_servers),
            "env": sorted(options.env),
            "system_prompt": options.system_prompt,
        },
        "model": reported_model(messages),
        "checks": run_checks(messages),
        "messages": [
            message_to_dict(message, index == first_init)
            for index, message in enumerate(messages)
        ],
        "raised": raised,
    }
    text = run_to_text(run, messages)
    kept = json.dumps(run, indent=2, ensure_ascii=False) + "\n"
    FOLDER.mkdir(parents=True, exist_ok=True)
    (FOLDER / f"{name}.json").write_text(kept, encoding="utf-8")
    (FOLDER / f"{name}.txt").write_text(text, encoding="utf-8")
    home = str(Path.home())
    if home in kept or home.replace("\\", "\\\\") in kept:
        print("WARNING: a kept file holds a path of this computer.")
    return text


def main() -> int:
    """Make the run and print it."""
    if not os.environ.get("ANTHROPIC_API_KEY"):
        print(NO_KEY)
        return 1
    print(make_run("research_question"))
    print("Kept: live/s04-coordinator/ (1 run)")
    return 0


if __name__ == "__main__":
    sys.exit(main())

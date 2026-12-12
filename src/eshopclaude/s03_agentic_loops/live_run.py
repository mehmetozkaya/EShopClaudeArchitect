"""One live run of the support agent with a real model.

Start it with: python -m eshopclaude.s03_agentic_loops.live_run
It calls the real model, so it costs a little money. It keeps two
runs in live/s03-sdk-agent/: one JSON file and one text file each.
"""

import asyncio
import dataclasses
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

from eshopclaude.s03_agentic_loops.sdk_agent import (
    MAX_TURNS,
    build_options,
    run_support_agent,
)

COMMAND = "python -m eshopclaude.s03_agentic_loops.live_run"
QUESTION = (
    "Hi, I am Anna Keller, anna.keller@example.com. "
    "Where is my order 5001?"
)
ROOT = Path(__file__).resolve().parents[3]
FOLDER = ROOT / "live" / "s03-sdk-agent"
INIT_KEYS = [
    "model",
    "tools",
    "mcp_servers",
    "permissionMode",
    "apiKeySource",
    "claude_code_version",
]
NO_KEY = (
    "ANTHROPIC_API_KEY is not set. Set it in this terminal first. "
    "See live/README.md."
)


def to_plain(value: Any) -> Any:
    """Turn a value of the SDK into plain JSON data."""
    if isinstance(value, ThinkingBlock):
        return {"type": "ThinkingBlock", "thinking": "(not kept)"}
    if dataclasses.is_dataclass(value) and not isinstance(value, type):
        plain = {
            field.name: to_plain(getattr(value, field.name))
            for field in dataclasses.fields(value)
        }
        return {"type": type(value).__name__, **plain}
    if isinstance(value, dict):
        return {str(key): to_plain(item) for key, item in value.items()}
    if isinstance(value, (list, tuple)):
        return [to_plain(item) for item in value]
    if value is None or isinstance(value, (str, int, float, bool)):
        return value
    return str(value)


def message_to_dict(message: Any, is_first_init: bool) -> dict[str, Any]:
    """One message as a dictionary, with the type as its class name."""
    plain = to_plain(message)
    if not isinstance(plain, dict):
        return {"type": type(message).__name__, "value": plain}
    if is_first_init:
        data = message.data
        plain["data"] = {
            key: to_plain(data[key]) for key in INIT_KEYS if key in data
        }
    return plain


def init_data(messages: list[Any]) -> dict[str, Any]:
    """The data of the first system message with the subtype init."""
    for message in messages:
        if isinstance(message, SystemMessage):
            if message.subtype == "init":
                return message.data
    return {}


def reported_model(messages: list[Any]) -> str | None:
    """The model that the run itself reports in its messages."""
    model = init_data(messages).get("model")
    if model:
        return model
    for message in messages:
        if isinstance(message, AssistantMessage) and message.model:
            return message.model
    return None


def result_text(content: Any) -> str:
    """The content of a tool result as one line of text."""
    if isinstance(content, list):
        parts = []
        for item in content:
            if isinstance(item, dict) and "text" in item:
                parts.append(item["text"])
            else:
                parts.append(json.dumps(item))
        return " ".join(parts)
    if content is None:
        return ""
    return str(content)


def event_lines(message: Any) -> list[str]:
    """The lines of one message for a reader."""
    lines = []
    if isinstance(message, AssistantMessage):
        for block in message.content:
            if isinstance(block, TextBlock):
                lines.append(f"Assistant, text: {block.text}")
            elif isinstance(block, ThinkingBlock):
                lines.append("Assistant, thinking (not kept)")
            elif isinstance(block, ToolUseBlock):
                arguments = json.dumps(block.input)
                lines.append(
                    f"Assistant, tool call: {block.name} {arguments}"
                )
    elif isinstance(message, UserMessage):
        if isinstance(message.content, list):
            for block in message.content:
                if isinstance(block, ToolResultBlock):
                    text = result_text(block.content)
                    lines.append(f"Tool result: {text}")
    elif isinstance(message, ResultMessage):
        cost = message.total_cost_usd
        cost_text = "unknown" if cost is None else f"{cost:.4f} USD"
        lines.append(
            f"Result: subtype={message.subtype}, "
            f"num_turns={message.num_turns}, "
            f"stop_reason={message.stop_reason}, cost={cost_text}"
        )
        if message.result:
            lines.append(f"Result text: {message.result}")
    return lines


def run_to_text(run: dict[str, Any], messages: list[Any]) -> str:
    """The run for a reader, one line per event."""
    options = run["options"]
    tools = init_data(messages).get("tools")
    lines = [
        f"Live run of {run['date']}, model {run['model']}, "
        f"claude-agent-sdk {run['sdk']}",
        f"Command: {run['command']}",
        f"Options: tools={options['tools']}, "
        f"allowed_tools={options['allowed_tools']}, "
        f"permission_mode={options['permission_mode']}, "
        f"max_turns={options['max_turns']}",
        f"Tools that the run reports: {tools}",
        f"User: {run['question']}",
    ]
    for message in messages:
        lines.extend(event_lines(message))
    if run["raised"] is not None:
        lines.append(f"Raised: {run['raised']}")
    return "\n".join(lines) + "\n"


def make_run(name: str, max_turns: int) -> str:
    """Make one live run, keep its two files, return its text."""
    date = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    options = build_options(max_turns)
    messages, raised = asyncio.run(run_support_agent(QUESTION, max_turns))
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
            "mcp_servers": sorted(options.mcp_servers),
            "system_prompt": options.system_prompt,
        },
        "model": reported_model(messages),
        "messages": [
            message_to_dict(message, index == first_init)
            for index, message in enumerate(messages)
        ],
        "raised": raised,
    }
    text = run_to_text(run, messages)
    FOLDER.mkdir(parents=True, exist_ok=True)
    (FOLDER / f"{name}.json").write_text(
        json.dumps(run, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    (FOLDER / f"{name}.txt").write_text(text, encoding="utf-8")
    return text


def main() -> int:
    """Make the two runs and print them."""
    if not os.environ.get("ANTHROPIC_API_KEY"):
        print(NO_KEY)
        return 1
    print(make_run("order_question", MAX_TURNS))
    print(make_run("turn_limit", 1))
    print("Kept: live/s03-sdk-agent/ (2 runs)")
    return 0


if __name__ == "__main__":
    sys.exit(main())

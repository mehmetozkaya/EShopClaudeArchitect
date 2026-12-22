"""One live run of our own loop, on the Messages API.

Start it with: python -m eshopclaude.s03_agentic_loops.live_loop
It needs an API key and the package anthropic, the Client SDK. It
calls the real model, so it costs a little money. It keeps the run in
live/s03-own-loop/: one JSON file and one text file.

The loop is the one of loop.py, unchanged: only create_message is the
real call now, and not the script of the tests.
"""

import json
import os
import platform
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

from eshopclaude.s03_agentic_loops.loop import (
    MAX_TOKENS,
    LoopLimitReached,
    LoopResult,
    run_support_loop,
)
from eshopclaude.s03_agentic_loops.tools import TOOLS
from eshopclaude.settings import MODEL

COMMAND = "python -m eshopclaude.s03_agentic_loops.live_loop"
QUESTION = (
    "Hi, I am Anna Keller, anna.keller@example.com. "
    "Where is my order 5001?"
)
ROOT = Path(__file__).resolve().parents[3]
FOLDER = ROOT / "live" / "s03-own-loop"
NAME = "order_question"
NO_KEY = (
    "ANTHROPIC_API_KEY is not set. Set it in this terminal first. "
    "See live/README.md."
)
NO_PACKAGE = (
    "The package anthropic is not installed. Install it first:\n"
    'python -m pip install -e ".[live]"'
)


def block_to_dict(block: Any) -> dict[str, Any]:
    """One block of a response as plain data."""
    if block.type == "text":
        return {"type": "text", "text": block.text}
    if block.type == "tool_use":
        return {
            "type": "tool_use",
            "id": block.id,
            "name": block.name,
            "input": dict(block.input),
        }
    return {"type": block.type, "content": "(not kept)"}


def response_to_dict(response: Any) -> dict[str, Any]:
    """One response as plain data: what the loop and a reader need."""
    return {
        "model": response.model,
        "stop_reason": response.stop_reason,
        "content": [block_to_dict(block) for block in response.content],
        "input_tokens": response.usage.input_tokens,
        "output_tokens": response.usage.output_tokens,
    }


def make_run(
    create_message: Callable[..., Any], sdk: str, date: str
) -> dict[str, Any]:
    """Run our own loop once, and keep what came back."""
    responses: list[Any] = []

    def create(**request: Any) -> Any:
        response = create_message(**request)
        responses.append(response)
        return response

    result: LoopResult = run_support_loop(create, QUESTION)
    return {
        "kind": "live run",
        "date": date,
        "command": COMMAND,
        "python": platform.python_version(),
        "sdk": sdk,
        "question": QUESTION,
        "request": {
            "model": MODEL,
            "max_tokens": MAX_TOKENS,
            "tools": [tool["name"] for tool in TOOLS],
        },
        "responses": [response_to_dict(response) for response in responses],
        "tool_results": [
            message["content"]
            for message in result.messages[1:]
            if message["role"] == "user"
        ],
        "stop_reason": result.response.stop_reason,
        "tool_turns": result.tool_turns,
        "completed": result.completed,
        "answer": result.answer,
    }


def run_to_text(run: dict[str, Any]) -> str:
    """The run for a reader, one line per event."""
    request = run["request"]
    lines = [
        f"Live run of {run['date']}, model {run['responses'][0]['model']}, "
        f"anthropic {run['sdk']}",
        f"Command: {run['command']}",
        f"Request: model={request['model']}, "
        f"max_tokens={request['max_tokens']}, tools={request['tools']}",
        f"User: {run['question']}",
    ]
    for number, response in enumerate(run["responses"], start=1):
        lines.append(
            f"Response {number}: stop_reason={response['stop_reason']}"
        )
        for block in response["content"]:
            if block["type"] == "text":
                lines.append(f"Assistant, text: {block['text']}")
            elif block["type"] == "tool_use":
                tool_input = json.dumps(block["input"])
                lines.append(
                    f"Assistant, tool call: {block['name']} {tool_input}"
                )
            else:
                lines.append(f"Assistant, {block['type']} (not kept)")
        if number <= len(run["tool_results"]):
            for block in run["tool_results"][number - 1]:
                kind = "error: " if block.get("is_error") else ""
                lines.append(f"Tool result: {kind}{block['content']}")
    tokens_in = sum(one["input_tokens"] for one in run["responses"])
    tokens_out = sum(one["output_tokens"] for one in run["responses"])
    lines.append(
        f"Result: stop_reason={run['stop_reason']}, "
        f"tool_turns={run['tool_turns']}, completed={run['completed']}"
    )
    lines.append(f"Tokens: input={tokens_in}, output={tokens_out}")
    return "\n".join(lines) + "\n"


def keep(run: dict[str, Any], folder: Path = FOLDER) -> str:
    """Write the two files of a run, and return its text."""
    text = run_to_text(run)
    folder.mkdir(parents=True, exist_ok=True)
    (folder / f"{NAME}.json").write_text(
        json.dumps(run, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    (folder / f"{NAME}.txt").write_text(text, encoding="utf-8")
    return text


def main() -> int:
    """Make the run and print it."""
    # a terminal that cannot show a sign of the answer prints "?"
    sys.stdout.reconfigure(errors="replace")  # type: ignore[union-attr]
    if not os.environ.get("ANTHROPIC_API_KEY"):
        print(NO_KEY)
        return 1
    try:
        import anthropic
    except ImportError:
        print(NO_PACKAGE)
        return 1
    client = anthropic.Anthropic()  # reads ANTHROPIC_API_KEY
    date = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    try:
        run = make_run(client.messages.create, anthropic.__version__, date)
    except (anthropic.APIError, LoopLimitReached) as error:
        print(f"The run failed, and nothing was kept. {error}")
        return 1
    print(keep(run))
    print("Kept: live/s03-own-loop/ (1 run)")
    return 0


if __name__ == "__main__":
    sys.exit(main())

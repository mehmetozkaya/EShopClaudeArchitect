"""Two live runs of the report writer: a weak prompt, a full prompt.

Start it with: python -m eshopclaude.s04_coordinators.prompt_live_run
It calls the real model, so it costs a little money. It keeps two
runs in live/s04-context-passing/: one JSON and one text file each.

Each run starts the report writer with a new context, its own system
prompt and one prompt string. No settings file and no CLAUDE.md file
of the computer is loaded, so nothing else reaches it.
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
from claude_agent_sdk import ResultMessage, SystemMessage, query

from eshopclaude.s03_agentic_loops.live_run import (
    NO_KEY,
    event_lines,
    reported_model,
)
from eshopclaude.s04_coordinators.findings import Finding, load_findings
from eshopclaude.s04_coordinators.live_run import indent, message_to_dict
from eshopclaude.s04_coordinators.subagent_prompt import (
    WEAK_PROMPT,
    build_subagent_prompt,
    build_writer_options,
    findings_in_prompt,
    missing_from_prompt,
)

COMMAND = "python -m eshopclaude.s04_coordinators.prompt_live_run"
ROOT = Path(__file__).resolve().parents[3]
FOLDER = ROOT / "live" / "s04-context-passing"


async def run_writer(prompt: str) -> tuple[list[Any], str | None]:
    """Run the report writer. Return its messages and the error text."""
    messages: list[Any] = []
    try:
        options = build_writer_options()
        async for message in query(prompt=prompt, options=options):
            messages.append(message)
    except Exception as error:  # query() raises after an error result
        return messages, str(error)
    return messages, None


def answer_of(messages: list[Any]) -> str:
    """The text of the result message, or an empty text."""
    for message in reversed(messages):
        if isinstance(message, ResultMessage):
            return message.result or ""
    return ""


def run_checks(
    prompt: str, answer: str, findings: list[Finding]
) -> dict[str, Any]:
    """What the prompt held and what the answer names, counted by code."""
    documents = sorted({finding.document for finding in findings})
    return {
        "findings_in_prompt": len(findings_in_prompt(prompt)),
        "missing_from_prompt": missing_from_prompt(prompt, findings),
        "documents_named_in_answer": [
            name for name in documents if name in answer
        ],
        "findings_named_in_answer": [
            finding.id for finding in findings if finding.id in answer
        ],
    }


def run_to_text(run: dict[str, Any], messages: list[Any]) -> str:
    """The run for a reader."""
    options = run["options"]
    checks = run["checks"]
    lines = [
        f"Live run of {run['date']}, model {run['model']}, "
        f"claude-agent-sdk {run['sdk']}",
        f"Command: {run['command']}",
        f"Options: tools={options['tools']}, "
        f"permission_mode={options['permission_mode']}, "
        f"max_turns={options['max_turns']}",
        f"Prompt ({run['prompt_name']}):",
    ]
    lines.extend(indent(run["prompt"]))
    for message in messages:
        lines.extend(event_lines(message))
    if run["raised"] is not None:
        lines.append(f"Raised: {run['raised']}")
    lines.extend(
        [
            f"Check: findings in the prompt: "
            f"{checks['findings_in_prompt']} of {run['findings']}",
            f"Check: documents that the answer names: "
            f"{checks['documents_named_in_answer']}",
            f"Check: findings that the answer names: "
            f"{checks['findings_named_in_answer']}",
        ]
    )
    return "\n".join(lines) + "\n"


def make_run(name: str, prompt_name: str, prompt: str) -> str:
    """Make one live run, keep its two files, return its text."""
    date = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    findings = load_findings()
    options = build_writer_options()
    messages, raised = asyncio.run(run_writer(prompt))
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
        "prompt_name": prompt_name,
        "prompt": prompt,
        "findings": len(findings),
        "options": {
            "tools": options.tools,
            "allowed_tools": options.allowed_tools,
            "permission_mode": options.permission_mode,
            "max_turns": options.max_turns,
            "system_prompt": options.system_prompt,
        },
        "model": reported_model(messages),
        "checks": run_checks(prompt, answer_of(messages), findings),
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
    """Make the two runs and print them."""
    if not os.environ.get("ANTHROPIC_API_KEY"):
        print(NO_KEY)
        return 1
    full_prompt = build_subagent_prompt(load_findings())
    print(make_run("weak_prompt", "the weak prompt", WEAK_PROMPT))
    print(make_run("full_prompt", "the full prompt", full_prompt))
    print("Kept: live/s04-context-passing/ (2 runs)")
    return 0


if __name__ == "__main__":
    sys.exit(main())

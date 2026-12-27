"""The five live runs of lab 4: the pipeline with a real model.

  python -m eshopclaude.lab4_research_pipeline.live_run plan
  python -m eshopclaude.lab4_research_pipeline.live_run step1

plan needs no key and sends nothing. A step calls the real model, so
it costs money: at most about the budget of a run. It keeps the run in
labs/lab4/recorded/: one JSON file and one text file.
"""

import asyncio
import json
import os
import platform
import sys
import time
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import claude_agent_sdk
from claude_agent_sdk import ClaudeAgentOptions, SystemMessage, query

from eshopclaude.lab4_research_pipeline.coordinator import (
    BUDGET,
    QUESTION,
    build_options,
)
from eshopclaude.lab4_research_pipeline.follow import RECORDED, run_lines
from eshopclaude.lab4_research_pipeline.sources import Sources, sources
from eshopclaude.s03_agentic_loops.live_run import (
    NO_KEY,
    init_data,
    reported_model,
)
from eshopclaude.s04_coordinators.live_run import (
    event_lines,
    indent,
    message_to_dict,
    subagent_calls,
)

COMMAND = "python -m eshopclaude.lab4_research_pipeline.live_run"
SURVEY = "docking_station_delivery_survey.md"
PRICE_LIST = "lotus_port_price_list.md"


def before_the_survey(world: Sources) -> None:
    """The survey of Retail Tech Weekly is not published yet."""
    world.unpublished.add(SURVEY)


def silent_price_list(world: Sources) -> None:
    """The price list of Lotus Port does not answer, and the survey of
    Retail Tech Weekly is not published yet."""
    world.unpublished.add(SURVEY)
    world.silent.add(PRICE_LIST)


def every_source(world: Sources) -> None:
    """The survey is published now, and every source answers."""


@dataclass(frozen=True)
class Step:
    """One live run of the lab."""

    name: str  # the name of its kept files
    watch: str  # what to look at
    prepare: Callable[[Sources], None]


STEPS = {
    1: Step(
        "step1_two_subagents",
        "What the coordinator writes for each subagent.",
        before_the_survey,
    ),
    2: Step(
        "step2_one_after_the_other",
        "The time. Step 1 started both subagents in one response.",
        before_the_survey,
    ),
    3: Step(
        "step3_findings_as_data",
        "The way of each claim, from its source into the report.",
        before_the_survey,
    ),
    4: Step(
        "step4_silent_source",
        "What the coordinator hears of the failure, and the reader.",
        silent_price_list,
    ),
    5: Step(
        "step5_two_numbers",
        "The two delivery times of Harbor Dock in the report.",
        every_source,
    ),
}


async def run_coordinator(
    options: ClaudeAgentOptions,
) -> tuple[list[tuple[float, Any]], str | None]:
    """Ask the question. Return each message with its second."""
    start = time.monotonic()
    messages: list[tuple[float, Any]] = []
    try:
        async for message in query(prompt=QUESTION, options=options):
            messages.append((round(time.monotonic() - start, 2), message))
    except Exception as error:  # query() raises after an error result
        return messages, str(error)
    return messages, None


def kept_messages(messages: list[tuple[float, Any]]) -> list[dict[str, Any]]:
    """The messages as plain data, each with its second."""
    kept, seen_init = [], False
    for second, message in messages:
        init = isinstance(message, SystemMessage) and message.subtype == "init"
        plain = message_to_dict(message, init and not seen_init)
        seen_init = seen_init or init
        kept.append({"at": second, **plain})
    return kept


def run_to_text(run: dict[str, Any], messages: list[tuple[float, Any]]) -> str:
    """The run for a reader: every event with its second, then the checks."""
    options = run["options"]
    lines = [
        f"Live run of {run['date']}, model {run['model']}, "
        f"claude-agent-sdk {run['sdk']}",
        f"Command: {run['command']}",
        f"Lab 4, step {run['step']}",
        f"Watch: {run['watch']}",
        f"Before the run: {run['prepared']}",
        f"Subagents: {', '.join(options['agents'])}",
        "System prompt of the coordinator:",
        *(f"      {line}" for line in options["system_prompt"].splitlines()),
        f"User: {run['question']}",
        "",
    ]
    calls = subagent_calls([message for _, message in messages])
    for second, message in messages:
        if type(message).__name__.startswith("Task"):
            continue  # an event of the process: it is in the JSON file
        for number, line in enumerate(event_lines(message, calls)):
            first = number == 0 or not line.startswith("      ")
            lines.append(f"{second:6.1f} s  {line}" if first else line)
    if run["raised"] is not None:
        lines.append(f"Raised: {run['raised']}")
    for one in run["gate_log"]:
        if one["sent_back"]:
            lines += ["", f"The gate sent this back to {one['subagent']}:"]
            lines += indent(one["message"])
            lines += [f"  Problem: {text}" for text in one["problems"]]
    return "\n".join([*lines, "", "Checked by code:", *run_lines(run)]) + "\n"


def make_run(step: int) -> dict[str, Any]:
    """Make one live run, print it, and keep its two files."""
    chosen = STEPS[step]
    date = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    gate_log: list[dict[str, Any]] = []
    options = build_options(step, gate_log)
    sources.reset()
    chosen.prepare(sources)
    messages, raised = asyncio.run(run_coordinator(options))
    sources.reset()
    objects = [message for _, message in messages]
    run = {
        "kind": "live run",
        "lab": 4,
        "step": step,
        "name": chosen.name,
        "watch": chosen.watch,
        "prepared": " ".join((chosen.prepare.__doc__ or "").split()),
        "date": date,
        "command": f"{COMMAND} step{step}",
        "python": platform.python_version(),
        "sdk": claude_agent_sdk.__version__,
        "claude_code": init_data(objects).get("claude_code_version"),
        "model": reported_model(objects),
        "question": QUESTION,
        "options": {
            "tools": options.tools,
            "allowed_tools": options.allowed_tools,
            "disallowed_tools": options.disallowed_tools,
            "permission_mode": options.permission_mode,
            "max_turns": options.max_turns,
            "max_budget_usd": options.max_budget_usd,
            "agents": sorted(options.agents or {}),
            "hooks": sorted(options.hooks or {}),
            "env": options.env,
            "system_prompt": options.system_prompt,
        },
        "gate_log": gate_log,
        "messages": kept_messages(messages),
        "raised": raised,
    }
    kept = json.dumps(run, indent=2, ensure_ascii=False) + "\n"
    RECORDED.mkdir(parents=True, exist_ok=True)
    # first the run itself: it is paid, and a check below can still fail
    (RECORDED / f"{chosen.name}.json").write_text(kept, encoding="utf-8")
    text = run_to_text(run, messages)
    (RECORDED / f"{chosen.name}.txt").write_text(text, encoding="utf-8")
    home = str(Path.home())
    if home in kept or home.replace("\\", "\\\\") in kept:
        print("WARNING: a kept file holds a path of this computer.")
    print(text)
    return run


def plan() -> str:
    """What each step will do, and the most that it may cost."""
    lines = ["Each step is one run of the coordinator with a real model.", ""]
    for number, step in STEPS.items():
        prepared = " ".join((step.prepare.__doc__ or "").split())
        agents = ", ".join(build_options(number).agents or {})
        lines += [
            f"step{number}: {step.watch}",
            f"  Before the run: {prepared}",
            f"  Subagents: {agents}",
        ]
    return "\n".join(
        [
            *lines,
            "",
            f"A run stops when it has spent {BUDGET:.2f} US dollars. The "
            "last answer can go a little over it.",
        ]
    )


def main(arguments: list[str]) -> int:
    """Print the plan, or make one run and print it."""
    wanted = arguments[0] if arguments else "plan"
    if wanted == "plan":
        print(plan())
        return 0
    steps = {f"step{number}": number for number in STEPS}
    if wanted not in steps:
        print(f"No such step. Use one of: plan, {', '.join(steps)}")
        return 1
    if not os.environ.get("ANTHROPIC_API_KEY"):
        print(NO_KEY)
        return 1
    print(f"This run is billed to your key. It stops at {BUDGET:.2f} USD.")
    run = make_run(steps[wanted])
    print(f"Kept: labs/lab4/recorded/{run['name']}.json and .txt")
    if run["raised"] is not None:
        print("The run ended with an error. Look at the line Raised above.")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

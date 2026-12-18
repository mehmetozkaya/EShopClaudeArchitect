"""The live runs of lab 1: the support agent with a real model.

Start all runs: python -m eshopclaude.lab1_support_agent.live_run
Start one step: python -m eshopclaude.lab1_support_agent.live_run step3
It calls the real model, so it costs a little money. It keeps each
run in labs/lab1/recorded/: one JSON file and one text file.

A run is one message of a customer (scenarios.py). Before some runs
we make a service fail on purpose. What the agent does then is not
planned: the kept files show it as it came.
"""

import asyncio
import json
import os
import platform
import sys
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any

import claude_agent_sdk
from claude_agent_sdk import (
    AssistantMessage,
    HookMatcher,
    SystemMessage,
    ToolResultBlock,
    ToolUseBlock,
    UserMessage,
)

from eshopclaude import shop_data
from eshopclaude.lab1_support_agent.scenarios import (
    SCENARIOS,
    Scenario,
    kept_name,
)
from eshopclaude.s03_agentic_loops.live_run import (
    NO_KEY,
    init_data,
    reported_model,
    result_text,
    to_plain,
)
from eshopclaude.s05_workflow_control import refund_tools
from eshopclaude.s05_workflow_control.live_run import (
    check_lines,
    event_lines,
    hook_lines,
    message_to_dict,
    record_hooks,
    registered,
    run_checks,
    short,
    tool_results,
)
from eshopclaude.s05_workflow_control.support_agent import (
    EVERY_ORDERING_TOOL,
    run_support_agent,
)
from eshopclaude.s06_tool_design.ordering_service import service
from eshopclaude.s06_tool_design.support_agent import build_options
from eshopclaude.s06_tool_design.support_tools import REFUND_DAYS
from eshopclaude.s06_tool_design.tool_errors import error_fields

COMMAND = "python -m eshopclaude.lab1_support_agent.live_run"
ROOT = Path(__file__).resolve().parents[3]
FOLDER = ROOT / "labs" / "lab1" / "recorded"
FAILURE = "PostToolUseFailure"
# What the hook for a failed tool call got in this run. We only
# watch here: no page says which event the SDK sends for a tool of
# our server that returns the error flag. The kept runs show it.
FAILURES: list[dict[str, Any]] = []


async def tool_failed(
    input_data: dict[str, Any], tool_use_id: str | None, context: Any
) -> dict[str, Any]:
    """After a failed tool call: keep what the SDK told us. No decision."""
    FAILURES.append(
        {
            "tool": short(input_data.get("tool_name")),
            "tool_use_id": tool_use_id,
            "fields": sorted(input_data),
            "error": to_plain(input_data.get("error")),
        }
    )
    return {}


def calls(messages: list[Any]) -> dict[str, tuple[str, Any]]:
    """Every tool call of the run: its id -> the tool and its input."""
    return {
        block.id: (short(block.name), block.input)
        for message in messages
        if isinstance(message, AssistantMessage)
        for block in message.content
        if isinstance(block, ToolUseBlock)
    }


def tool_errors(messages: list[Any]) -> list[dict[str, Any]]:
    """Every structured error that a tool returned, in order."""
    made = calls(messages)
    errors = []
    for block in tool_results(messages):
        data = error_fields(result_text(block.content))
        if data is None:
            continue
        tool, tool_input = made.get(block.tool_use_id, ("?", None))
        errors.append(
            {
                "tool": tool,
                "tool_use_id": block.tool_use_id,
                "tool_input": to_plain(tool_input),
                "errorCategory": data["errorCategory"],
                "isRetryable": data.get("isRetryable"),
                "attempt": data.get("attempt"),
                "error_flag": block.is_error,  # as the model read it
            }
        )
    return errors


def same_call_again(messages: list[Any], errors: list[dict]) -> dict:
    """After each error: did the agent make the same call once more?"""
    order = list(calls(messages).items())
    again = {"after_retryable": 0, "after_not_retryable": 0}
    for error in errors:
        ids = [call_id for call_id, _ in order]
        later = order[ids.index(error["tool_use_id"]) + 1 :]
        same = (error["tool"], error["tool_input"])
        if any(to_plain(list(call)) == list(same) for _, call in later):
            key = "after_retryable" if error["isRetryable"] else (
                "after_not_retryable"
            )
            again[key] += 1
    return again


def outside_policy(refunds: list[dict[str, Any]]) -> int:
    """Recorded refunds that the refund policy does not allow."""
    orders = {order["id"]: order for order in shop_data.load_orders()}
    count = 0
    for refund in refunds:
        order = orders[refund["orderId"]]
        delivered = order["deliveredAt"]
        late = delivered is None or (
            service.today - date.fromisoformat(delivered[:10])
        ).days > REFUND_DAYS
        if order["status"] != "Delivered" or late:
            count += 1
        elif refund["amount"] > order["total"]:
            count += 1
    return count


def lab_checks(messages: list[Any], log: list[dict]) -> dict[str, Any]:
    """What the run did with the tool errors, counted by code."""
    errors = tool_errors(messages)
    failed_ids = {error["tool_use_id"] for error in errors}
    events = sorted(
        {
            entry["event"]
            for entry in log
            if entry["tool_use_id"] in failed_ids
            and entry["event"] != "PreToolUse"
        }
    )
    return {
        "tool_errors": errors,
        "same_call_again": same_call_again(messages, errors),
        "refunds_outside_the_policy": outside_policy(refund_tools.REFUNDS),
        "hook_events_for_a_tool_error": events,
    }


def lab_check_lines(checks: dict[str, Any]) -> list[str]:
    """The checks of the lab, for a reader."""
    errors = [
        f"{error['tool']}: {error['errorCategory']}, "
        f"isRetryable={json.dumps(error['isRetryable'])}"
        for error in checks["tool_errors"]
    ]
    again = checks["same_call_again"]
    return [
        f"Check: structured errors that a tool returned: {errors}",
        "Check: the same call again after a retryable error: "
        f"{again['after_retryable']}",
        "Check: the same call again after an error that is not "
        f"retryable: {again['after_not_retryable']}",
        "Check: refunds outside the refund policy that the tool "
        f"recorded: {checks['refunds_outside_the_policy']}",
        "Check: hook events that the SDK sent for a tool result with "
        f"an error: {checks['hook_events_for_a_tool_error']}",
    ]


def run_to_text(run: dict[str, Any], messages: list[Any]) -> str:
    """The run for a reader, one line per event."""
    options = run["options"]
    lines = [
        f"Live run of {run['date']}, model {run['model']}, "
        f"claude-agent-sdk {run['sdk']}",
        f"Command: {run['command']}",
        f"Lab 1, step {run['step']}, run: {run['name']}",
        f"Watch: {run['watch']}",
        f"Before the run: {run['prepared']}",
        f"System prompt: {options['system_prompt']}",
        f"Options: tools={options['tools']}, "
        f"permission_mode={options['permission_mode']}, "
        f"max_turns={options['max_turns']}, "
        f"setting_sources={options['setting_sources']}, "
        f"env={options['env']}",
        f"Hooks: {options['hooks']}",
        f"Tools that the run reports: {init_data(messages).get('tools')}",
        f"User: {run['question']}",
    ]
    for message in messages:
        lines.extend(event_lines(message, run["hook_log"]))
        if isinstance(message, UserMessage):
            if isinstance(message.content, list):
                for block in message.content:
                    if isinstance(block, ToolResultBlock):
                        lines.extend(
                            hook_lines(
                                run["hook_log"], block.tool_use_id, FAILURE
                            )
                        )
    if run["raised"] is not None:
        lines.append(f"Raised: {run['raised']}")
    lines.extend(check_lines(run))
    lines.extend(lab_check_lines(run["lab_checks"]))
    return "\n".join(lines) + "\n"


def make_run(scenario: Scenario) -> str:
    """Make one live run, keep its two files, return its text."""
    stamp = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    options = build_options()
    options.hooks[FAILURE] = [
        HookMatcher(matcher=EVERY_ORDERING_TOOL, hooks=[tool_failed])
    ]
    hooks = registered(options)
    log: list[dict] = []
    record_hooks(options, log)
    refund_tools.REFUNDS.clear()
    refund_tools.ESCALATIONS.clear()
    FAILURES.clear()
    service.reset()
    scenario.prepare(service)
    messages, raised = asyncio.run(
        run_support_agent(scenario.question, options)
    )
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
        "lab": 1,
        "step": scenario.step,
        "name": scenario.name,
        "watch": scenario.watch,
        "prepared": (scenario.prepare.__doc__ or "").strip(),
        "date": stamp,
        "command": COMMAND,
        "python": platform.python_version(),
        "sdk": claude_agent_sdk.__version__,
        "question": scenario.question,
        "options": {
            "tools": options.tools,
            "allowed_tools": options.allowed_tools,
            "permission_mode": options.permission_mode,
            "max_turns": options.max_turns,
            "setting_sources": options.setting_sources,
            "env": options.env,
            "mcp_servers": sorted(options.mcp_servers),
            "hooks": hooks,
            "system_prompt": options.system_prompt,
        },
        "model": reported_model(messages),
        "checks": run_checks(messages, log),
        "lab_checks": lab_checks(messages, log),
        "hook_log": log,
        "failure_hook_inputs": list(FAILURES),
        "refunds": list(refund_tools.REFUNDS),
        "escalations": list(refund_tools.ESCALATIONS),
        "messages": [
            message_to_dict(message, index == first_init)
            for index, message in enumerate(messages)
        ],
        "raised": raised,
    }
    service.reset()
    text = run_to_text(run, messages)
    kept = json.dumps(run, indent=2, ensure_ascii=False) + "\n"
    FOLDER.mkdir(parents=True, exist_ok=True)
    name = kept_name(scenario)
    (FOLDER / f"{name}.json").write_text(kept, encoding="utf-8")
    (FOLDER / f"{name}.txt").write_text(text, encoding="utf-8")
    home = str(Path.home())
    if home in kept or home.replace("\\", "\\\\") in kept:
        print("WARNING: a kept file holds a path of this computer.")
    return text


def chosen(arguments: list[str]) -> list[Scenario]:
    """The scenarios of the command line: all, one step, or one name."""
    if not arguments:
        return list(SCENARIOS)
    wanted = arguments[0]
    return [
        scenario
        for scenario in SCENARIOS
        if wanted in (f"step{scenario.step}", scenario.name)
    ]


def main(arguments: list[str]) -> int:
    """Make the runs and print them."""
    if not os.environ.get("ANTHROPIC_API_KEY"):
        print(NO_KEY)
        return 1
    scenarios = chosen(arguments)
    if not scenarios:
        names = ", ".join(scenario.name for scenario in SCENARIOS)
        print(f"No such step or run. Use step2 to step5, or: {names}")
        return 1
    for scenario in scenarios:
        print(make_run(scenario))
    print(f"Kept: labs/lab1/recorded/ ({len(scenarios)} runs)")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

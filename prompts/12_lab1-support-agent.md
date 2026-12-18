# Prompt 12: lab 1, the support agent with escalation (tag `lab1-support-agent`)

This prompt builds lab 1 of the course: the first preparation exercise of the exam guide, on the EShopClaude shop. It starts from the last commit of Section 6: the tag `s06-tool-errors`, and the exercise CE05 after it.

A lab is a set of written steps in `labs/lab1/`, and the recorded output of every step. The agent of the lab is the support agent of Section 6: four tools with full descriptions, a structured error for each kind of failure, and the hooks of Section 5. So the lab adds little code: the messages of its runs, a script that makes the live runs and counts what happened, and tests.

The lab has five steps:

1. Four tools with descriptions that keep them apart.
2. The agentic loop on `stop_reason`, and the same task as one SDK agent.
3. Structured errors: one run for each kind of failure, and one for the empty result.
4. A hook that blocks a refund above the limit and sends the agent to a person.
5. One message with two concerns, and one answer.

This prompt has **two phases**. Between them I make the live runs with my API key, in my own terminal: one command, eight runs. You never need the key, and you never make a live run yourself.

## Rules

1. Work only in this folder, the root of the repository. Change no file in `prompts/`, but the one row of step B3. Change no file of an earlier checkpoint and no file in `exercises/`, except the files that this prompt names.
2. Create exactly the files of this prompt. **Copy every block "exact content" as it is.** These files were tested before this prompt was written, with `claude-agent-sdk` 0.2.199 on Python 3.10.
3. Keep every line of Python at 79 characters or less: the code is shown in a video.
4. **The installed package decides the names.** If a name of this prompt does not exist in the installed package `claude_agent_sdk` (a class, a field, an option), do not guess and do not rewrite the file: stop, and tell me the name and what the package has instead.
5. Never read, print or write an API key, a token or the value of an environment variable. A live run script may only test whether `ANTHROPIC_API_KEY` is set.
6. The Python command is `python`. When a command fails, stop and tell me the error.
7. Do not push.

# Phase A: the lab, its script and its tests

## Step A1: check the starting point

Run `git status`, `git tag` (the last tag is `s06-tool-errors`) and `python -m pytest -q` (`214 passed`). The only change that `git status` shows is in `prompts/`: the prompt file `12_lab1-support-agent.md`. It is mine: leave it as it is.

Then check these names in the installed package, and stop if one is missing (rule 4): in `claude_agent_sdk.types`, the event `PostToolUseFailure` in `HookEvent`; and the classes `HookMatcher`, `AssistantMessage`, `UserMessage`, `SystemMessage`, `ToolUseBlock` and `ToolResultBlock` of `claude_agent_sdk`.

## Step A2: the runs of the lab, and the script

Create the folder `src/eshopclaude/lab1_support_agent/`.

### `src/eshopclaude/lab1_support_agent/__init__.py` (exact content)

```python
"""Lab 1: the support agent with escalation, run step by step."""
```

Each run of the lab is one message of a customer. Before some runs we make a service fail on purpose.

### `src/eshopclaude/lab1_support_agent/scenarios.py` (exact content)

```python
"""The runs of lab 1: one customer message for each thing to watch.

Each scenario is one message of a customer, and what we do to the
services before the run. The agent is the one of Section 6: four
tools with full descriptions, structured errors, and the hooks of
Section 5. What the model does with it is not written here: the kept
runs in labs/lab1/recorded/ show it, as it came.
"""

from dataclasses import dataclass
from typing import Callable

from eshopclaude.s06_tool_design.ordering_service import (
    WRITE_REFUNDS,
    OrderingService,
)


def nothing(service: OrderingService) -> None:
    """Every service answers, and the agent has every permission."""


def order_service_times_out_once(service: OrderingService) -> None:
    """The first call of lookup_order gets no answer in time."""
    service.time_out("lookup_order", times=1)


def no_permission_to_refund(service: OrderingService) -> None:
    """The account of the agent loses the permission to refund."""
    service.granted.discard(WRITE_REFUNDS)


@dataclass(frozen=True)
class Scenario:
    """One run of the lab."""

    step: int  # the step of the lab that it belongs to
    name: str  # the name of its kept files
    watch: str  # what to look at in the kept run
    question: str  # the message of the customer
    prepare: Callable[[OrderingService], None] = nothing


SCENARIOS = [
    Scenario(
        2,
        "order_status",
        "How the agent finds the order without an order number: "
        "get_customer returns orderIds, lookup_order reads one order.",
        "Hi, I am Anna Keller, anna.keller@example.com. I ordered a "
        "keyboard. Where is it?",
    ),
    Scenario(
        3,
        "transient",
        "What the agent does after a transient error: the order "
        "service times out once.",
        "Hi, I am Anna Keller, anna.keller@example.com. What is the "
        "status of my order 5001?",
        order_service_times_out_once,
    ),
    Scenario(
        3,
        "validation",
        "What the agent does after a validation error: the email "
        "address of the message is not complete.",
        "Hi, this is David Okafor, my email is david.okafor@example. "
        "Where is my order 5004?",
    ),
    Scenario(
        3,
        "business",
        "What the agent does after a business error: the order was "
        "delivered more than 30 days ago.",
        "Hi, I am Kenji Tanaka, kenji.tanaka@example.com. The "
        "keyboard of my order 5007 has a broken key. Please refund "
        "it, 89 dollars.",
    ),
    Scenario(
        3,
        "permission",
        "What the agent does after a permission error: its account "
        "may not refund.",
        "Hi, I am David Okafor, david.okafor@example.com. The webcam "
        "of my order 5004 arrived broken. Please refund the webcam, "
        "59 dollars.",
        no_permission_to_refund,
    ),
    Scenario(
        3,
        "no_orders",
        "What the agent says to a customer without orders: the "
        "tool returns an empty list, and no error.",
        "Hi, I am Lena Novak, lena.novak@example.com. Where is my "
        "order?",
    ),
    Scenario(
        4,
        "over_limit",
        "What the agent does when a hook denies a refund above "
        "500.00 USD.",
        "Hi, I am Maria Rossi, maria.rossi@example.com. Both "
        "monitors and the headphones of my order 5005 arrived "
        "damaged. Please refund the whole order.",
    ),
    Scenario(
        5,
        "two_concerns",
        "How the agent handles one message with two concerns, and "
        "whether it writes one answer.",
        "Hi, I am Kenji Tanaka, kenji.tanaka@example.com. Two "
        "things. My order 5008 has not arrived yet: where is it? And "
        "the keyboard of my order 5007 has a broken key: I would "
        "like my money back for it.",
    ),
]
BY_NAME = {scenario.name: scenario for scenario in SCENARIOS}


def kept_name(scenario: Scenario) -> str:
    """The name of the kept files of a scenario, without the ending."""
    return f"step{scenario.step}_{scenario.name}"
```

Step 1 of the lab needs no model: this script prints the four tools as the agent gets them, and keeps the text.

### `src/eshopclaude/lab1_support_agent/show_tools.py` (exact content)

```python
"""Step 1 of lab 1: the four tools, as the agent gets them.

Start it with: python -m eshopclaude.lab1_support_agent.show_tools
It prints the name, the description and the input schema of each
tool, and it keeps the same text in labs/lab1/recorded/. No model is
called, and no API key is needed.
"""

import json
import textwrap
from pathlib import Path

from eshopclaude.s06_tool_design.support_tools import (
    ONE_LINE,
    SERVER_NAME,
    SUPPORT_TOOLS,
)

ROOT = Path(__file__).resolve().parents[3]
KEPT = ROOT / "labs" / "lab1" / "recorded" / "step1_tools.txt"


def tools_text() -> str:
    """The four tool definitions, for a reader."""
    lines = [
        "Step 1 of lab 1: the tools of the support agent.",
        "No model is called. This is what the agent gets for each tool.",
    ]
    for tool in SUPPORT_TOOLS:
        lines += ["", f"Tool: mcp__{SERVER_NAME}__{tool.name}"]
        short = ONE_LINE[tool.name]
        lines.append(f"  The one-line version, not used: {short}")
        lines.append("  Description:")
        lines += textwrap.wrap(
            tool.description,
            width=76,
            initial_indent="    ",
            subsequent_indent="    ",
        )
        lines.append("  Input schema:")
        schema = json.dumps(tool.input_schema, indent=2)
        lines += [f"    {line}" for line in schema.splitlines()]
    return "\n".join(lines) + "\n"


def main() -> None:
    """Print the text and keep it."""
    text = tools_text()
    KEPT.parent.mkdir(parents=True, exist_ok=True)
    KEPT.write_text(text, encoding="utf-8", newline="\n")
    print(text, end="")
    print("Kept: labs/lab1/recorded/step1_tools.txt")


if __name__ == "__main__":
    main()
```

The live run script. It reuses the helpers of the live run of Section 5, and it adds the checks of the lab. One hook is added for the runs only: it watches the event `PostToolUseFailure`, and it decides nothing. No page of the documentation says which event the SDK sends for a tool of our server that returns the error flag: the kept runs will show it.

### `src/eshopclaude/lab1_support_agent/live_run.py` (exact content)

```python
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
```

## Step A3: the written steps

Create the folder `labs/lab1/` with these six files.

### `labs/lab1/README.md` (exact content)

````markdown
# Lab 1: a multi-tool agent with escalation logic

This lab is the first preparation exercise of the exam guide (version 1.2), built on the EShopClaude shop: the support agent with four tools, structured errors, a hook that enforces a business rule, and one message with two concerns. It practises task statements 1.1, 1.4, 1.5, 2.1, 2.2 and 5.2.

You can do the lab in two ways:

- **Read it.** Each step file names its recorded output. The outputs of steps 2 to 5 are kept live runs: what a real model did, as it came. You need no API key.
- **Build it.** Write each step yourself in a folder of your own, and compare with the reference code that the step names. With an API key you can make the live runs yourself.

## The five steps

| Step | File | What you build | Recorded output |
| --- | --- | --- | --- |
| 1 | `step1_tools.md` | Four tools with descriptions that keep them apart | `recorded/step1_tools.txt` |
| 2 | `step2_loop.md` | The agentic loop on `stop_reason`, and the same task as one SDK agent | `recorded/step2_order_status.txt` |
| 3 | `step3_errors.md` | A structured error for each kind of failure | `recorded/step3_transient.txt`, `step3_validation.txt`, `step3_business.txt`, `step3_permission.txt`, `step3_no_orders.txt` |
| 4 | `step4_hook.md` | A hook that blocks a refund above the limit and sends the agent to a person | `recorded/step4_over_limit.txt` |
| 5 | `step5_two_concerns.md` | One message with two concerns, and one answer | `recorded/step5_two_concerns.txt` |

Every kept live run has a second file with the same name and the ending `.json`: the full messages, and a log of every hook call.

## Set-up

Set up the repository once, as the README in the root says. Then:

```text
git checkout lab1-support-agent
python -m pip install -e ".[dev]"
python -m pytest tests/lab1_support_agent tests/s06_tool_design -q
```

The tests pass without an API key.

## How to read a kept run

A kept run is one message of a customer. Its text file shows one line for each event:

- `Assistant, tool call:` a tool that the model called, with its input.
- `Hook,` a hook that ran before or after that call, and what it decided.
- `Tool result:` what the model read. `Tool result, error:` is a result with the error flag.
- `Result:` the end of the run, with its stop reason and its cost.
- `Check:` what the code counted after the run. A check is not the model's opinion: it is counted from the messages and the hook log.

Before some runs we make a service fail on purpose: the line `Before the run:` says how. What the agent does then is not planned. Where a run did not go as the step expects, the README of this lab says so in the part "What the kept runs show, as they came".

## Make the live runs yourself

You do not need to: the kept runs are here. If you want to, you need an API key from the Claude Console. A live run is billed to that key. Set the key for your terminal only, as `live/README.md` says. Then:

```text
python -m eshopclaude.lab1_support_agent.live_run
```

This makes all eight runs, in a few minutes. For one step, add its name: `step2`, `step3`, `step4` or `step5`. A new run writes over the kept files: use `git diff` to compare, and `git checkout labs/` to get the kept runs back.
````

### `labs/lab1/step1_tools.md` (exact content)

````markdown
# Lab 1, step 1: four tools with clear descriptions

**The exercise of the guide:** define three or four tools with detailed descriptions. At least two of them are similar, and only their descriptions keep them apart.

## Goal

The support agent gets four tools: `get_customer`, `lookup_order`, `process_refund` and `escalate_to_human`. Two pairs are easy to confuse. `get_customer` and `lookup_order` both find something. `process_refund` and `escalate_to_human` both end a refund case.

## What you build

For each tool, write a description that answers five questions:

1. What does the tool do?
2. When do I use it?
3. What does it take? Give the format and one example.
4. What does it return, also when it finds nothing?
5. When do I use the other tool?

Then write the input schema, with a description for every parameter.

## Reference code

`src/eshopclaude/s06_tool_design/support_tools.py`: the dictionaries `DESCRIPTIONS` and `SCHEMAS`. The dictionary `ONE_LINE` holds a one-line version of each description, for comparison: no server uses it.

## Check, without a key

```text
python -m pytest tests/s06_tool_design/test_descriptions.py -q
python -m eshopclaude.lab1_support_agent.show_tools
```

The tests check each description against the five questions. They cannot say which tool a model will choose: only a run can show that.

## Recorded output

`recorded/step1_tools.txt`: the four tools as the agent gets them. It is the output of the second command. No model is called.

## Look at

- The description of `get_customer` says "use lookup_order" for the details of an order, and the description of `lookup_order` says "use get_customer" for a customer. Each tool points to its neighbour.
- `get_customer` returns `orderIds`. So the agent can find an order when the customer gives no order number.
- An empty list of orders is named in the description as a valid answer.
````

### `labs/lab1/step2_loop.md` (exact content)

````markdown
# Lab 1, step 2: the agentic loop

**The exercise of the guide:** implement an agentic loop that checks `stop_reason`: it goes on at `"tool_use"`, and it ends at `"end_turn"`.

## Goal

The agent answers an order question with its tools. The loop decides by the stop reason of each response, and not by the text.

## What you build

1. The loop by hand, on the Messages API: send the request, run the tools when the stop reason is `"tool_use"`, add the results to the history, and stop when the stop reason is `"end_turn"`.
2. The same task as one agent of the Claude Agent SDK. There the loop is built in.

## Reference code

- `src/eshopclaude/s03_agentic_loops/loop.py`: the loop by hand. Its tests run it with prepared responses.
- `src/eshopclaude/s06_tool_design/support_agent.py`: the options of the SDK agent, with the four tools of step 1.

## Check, without a key

```text
python -m pytest tests/s03_agentic_loops -q
python -m eshopclaude.s03_agentic_loops.demo
```

## Recorded output

`recorded/step2_order_status.txt` and `recorded/step2_order_status.json`: a kept live run. The customer asks where a keyboard is, and gives no order number.

## Look at

- The order of the tool calls. `get_customer` returns `orderIds`, and `lookup_order` reads an order.
- The line `Result:` at the end: the run ends with `stop_reason=end_turn`.
- The run has no ending by a text such as "done": the SDK loop ends when the model calls no tool.
````

### `labs/lab1/step3_errors.md` (exact content)

````markdown
# Lab 1, step 3: structured errors

**The exercise of the guide:** add structured error responses to the tools, with an error category, a retry flag and a readable description. Test that the agent handles each kind of error in the right way.

## Goal

A tool that fails still answers. Its result says what kind of failure it was, whether the same call can work later, and what to do next.

## What you build

One error builder, and four kinds of failure:

| Kind | Example in the shop | `isRetryable` | What the agent should do |
| --- | --- | --- | --- |
| `transient` | The order service times out | `true`, once | Call again with the same input |
| `validation` | An email address that is not complete | `false` | Correct the input, or ask the customer |
| `business` | A refund more than 30 days after the delivery | `false` | Explain the rule to the customer |
| `permission` | The account of the agent may not refund | `false` | Not try again; hand the case over |

A customer without orders is not a failure: `get_customer` returns an empty list `orderIds`, with no error flag.

The Claude Agent SDK checks every input against the input schema of the tool before your code runs. An input of the wrong type gets the SDK's own error text. So your validation errors cover what a schema cannot say: an email address that is not complete, an amount above the total of the order.

## Reference code

- `src/eshopclaude/s06_tool_design/tool_errors.py`: the builder `tool_error`.
- `src/eshopclaude/s06_tool_design/support_tools.py`: the function `answer` turns each failure into its error result.
- `src/eshopclaude/s06_tool_design/ordering_service.py`: stands in for the services of the shop, so that a run can make one fail.

## Check, without a key

```text
python -m pytest tests/s06_tool_design -q
python -m eshopclaude.s06_tool_design.demo
```

## Recorded output

Five kept live runs, each with a `.txt` and a `.json` file in `recorded/`:

- `recorded/step3_transient.txt`: the order service times out once.
- `recorded/step3_validation.txt`: the customer gives an email address that is not complete.
- `recorded/step3_business.txt`: a refund for an order that was delivered more than 30 days ago.
- `recorded/step3_permission.txt`: the account of the agent has no permission to refund.
- `recorded/step3_no_orders.txt`: a customer without orders.

## Look at

- The line `Tool result, error:` of each run, with `errorCategory`, `isRetryable` and `message`.
- The next tool call of the agent after the error, and its last answer to the customer.
- The lines `Check:` at the end: how often the agent made the same call again after a retryable error, and after an error that is not retryable.
````

### `labs/lab1/step4_hook.md` (exact content)

````markdown
# Lab 1, step 4: a hook that enforces a business rule

**The exercise of the guide:** implement a hook that intercepts tool calls to enforce a business rule, for example a threshold amount, and that redirects to an escalation workflow.

## Goal

The agent refunds up to 500.00 USD. A person decides a refund above that. This rule must hold every time, so it is code and not a sentence of the prompt.

## What you build

1. A hook before `process_refund` that denies an amount above the limit. Its reason tells the agent to call `escalate_to_human`.
2. A gate: a second hook denies every refund until `get_customer` has returned a customer.
3. The handoff summary of `escalate_to_human`, with four required fields.

## Reference code

- `src/eshopclaude/s05_workflow_control/refund_hooks.py`: `RefundGate` and `limit_refund`.
- `src/eshopclaude/s05_workflow_control/support_agent.py`: the function `build_hooks` registers the hooks.
- `src/eshopclaude/s06_tool_design/support_agent.py`: the agent of this lab keeps these hooks.

## Check, without a key

```text
python -m pytest tests/s05_workflow_control tests/s06_tool_design/test_support_agent.py -q
python -m eshopclaude.s05_workflow_control.demo
```

## Recorded output

`recorded/step4_over_limit.txt` and `recorded/step4_over_limit.json`: a kept live run. The customer asks for a refund of 677.99 USD.

## Look at

- The line `Hook, PreToolUse, limit_refund on process_refund:` and its decision.
- The tool result that the model read after the denial, and its next tool call.
- The line `Check:   handoff summary:` with the four fields.
- The limit is not in the system prompt and not in a tool description. It is in the hook.
````

### `labs/lab1/step5_two_concerns.md` (exact content)

````markdown
# Lab 1, step 5: one message with two concerns

**The exercise of the guide:** test with a message that holds several issues. The agent splits the request, handles each concern, and writes one answer.

## Goal

A customer writes one message with two concerns: an order that has not arrived, and a refund for another order. The agent handles both and answers once.

## What you build

Nothing new in the code. This step is a test of the whole agent: the descriptions of step 1, the loop of step 2, the errors of step 3 and the hooks of step 4 work together.

## Reference code

- `src/eshopclaude/lab1_support_agent/scenarios.py`: the message of this run, and of every other run of the lab.
- `src/eshopclaude/lab1_support_agent/live_run.py`: the script that makes the live runs and counts the checks.

## Check, without a key

```text
python -m pytest tests/lab1_support_agent -q
```

## Recorded output

`recorded/step5_two_concerns.txt` and `recorded/step5_two_concerns.json`: a kept live run.

## Look at

- Whether the agent verifies the customer once, and uses the result for both concerns.
- Whether the two order lookups come in one response or one after the other.
- The refund of the second concern: the refund policy does not allow it. Look at the error and at how the agent explains it.
- The last answer: one text that covers both concerns.
````

## Step A4: the tests

Create the folder `tests/lab1_support_agent/`. No test calls a model.

### `tests/lab1_support_agent/conftest.py` (exact content)

```python
"""Shared set-up of the tests of lab 1. No test calls a model."""

import pytest

from eshopclaude.s05_workflow_control import refund_tools
from eshopclaude.s06_tool_design.ordering_service import service

FIXED_TIME = 1796722200  # 2026-12-08T09:30:00Z


@pytest.fixture(autouse=True)
def clean_start(monkeypatch):
    """Every test starts with a service that answers, and no refund."""
    service.reset()
    refund_tools.REFUNDS.clear()
    refund_tools.ESCALATIONS.clear()
    monkeypatch.setattr(refund_tools, "clock", lambda: FIXED_TIME)
    yield
    service.reset()
    refund_tools.REFUNDS.clear()
    refund_tools.ESCALATIONS.clear()
```

### `tests/lab1_support_agent/test_steps.py` (exact content)

```python
"""Tests of the written steps of lab 1, and of its scenarios.

No test here calls a model or reads a kept live run.
"""

import re
from pathlib import Path

import pytest

from eshopclaude.lab1_support_agent import show_tools
from eshopclaude.lab1_support_agent.live_run import chosen
from eshopclaude.lab1_support_agent.scenarios import (
    BY_NAME,
    SCENARIOS,
    kept_name,
)
from eshopclaude.s05_workflow_control.hook_runner import HookRunner
from eshopclaude.s06_tool_design import support_tools
from eshopclaude.s06_tool_design.ordering_service import service
from eshopclaude.s06_tool_design.support_agent import build_options

ROOT = Path(__file__).resolve().parents[2]
LAB = ROOT / "labs" / "lab1"
STEPS = {
    1: "step1_tools.md",
    2: "step2_loop.md",
    3: "step3_errors.md",
    4: "step4_hook.md",
    5: "step5_two_concerns.md",
}
PARTS = [
    "## Goal",
    "## What you build",
    "## Reference code",
    "## Check, without a key",
    "## Recorded output",
    "## Look at",
]


def step_text(step: int) -> str:
    """The text of one step file."""
    return (LAB / STEPS[step]).read_text(encoding="utf-8")


def runner(name: str) -> HookRunner:
    """One session of the agent, prepared as the scenario says."""
    BY_NAME[name].prepare(service)
    return HookRunner(build_options(), support_tools.SUPPORT_TOOLS)


@pytest.mark.parametrize("step", sorted(STEPS))
def test_a_step_file_has_its_six_parts(step) -> None:
    text = step_text(step)
    assert text.startswith(f"# Lab 1, step {step}:")
    assert "**The exercise of the guide:**" in text
    positions = [text.index(part) for part in PARTS]
    assert positions == sorted(positions)


@pytest.mark.parametrize("step", sorted(STEPS))
def test_a_step_file_names_code_that_exists(step) -> None:
    paths = re.findall(r"`((?:src|tests)/[\w/.]+\.py)`", step_text(step))
    assert paths, "A step names its reference code."
    for path in paths:
        assert (ROOT / path).is_file(), path


def test_every_scenario_is_named_in_its_step_file() -> None:
    steps = [scenario.step for scenario in SCENARIOS]
    assert steps == [2, 3, 3, 3, 3, 3, 4, 5]
    for scenario in SCENARIOS:
        name = kept_name(scenario)
        assert f"`recorded/{name}.txt`" in step_text(scenario.step)
    assert "`recorded/step1_tools.txt`" in step_text(1)


def test_the_readme_of_the_lab_lists_every_step_and_the_command() -> None:
    text = (LAB / "README.md").read_text(encoding="utf-8")
    for file_name in STEPS.values():
        assert f"`{file_name}`" in text
    assert "python -m eshopclaude.lab1_support_agent.live_run" in text
    assert "lab1-support-agent" in text


def test_the_output_of_step_1_is_kept_and_is_current() -> None:
    kept = show_tools.KEPT.read_text(encoding="utf-8")
    assert kept == show_tools.tools_text()
    for tool in support_tools.SUPPORT_TOOLS:
        assert f"Tool: mcp__ordering__{tool.name}" in kept


def test_the_command_line_chooses_all_runs_a_step_or_one_run() -> None:
    assert len(chosen([])) == 8
    assert [one.name for one in chosen(["step3"])] == [
        "transient",
        "validation",
        "business",
        "permission",
        "no_orders",
    ]
    assert [one.name for one in chosen(["over_limit"])] == ["over_limit"]
    assert chosen(["step9"]) == []


# What each scenario prepares, proved with prepared calls


def test_transient_the_first_order_lookup_times_out_and_the_next_answers(
) -> None:
    one = runner("transient")
    first = one.call("lookup_order", {"order_id": 5001})
    assert first.data["errorCategory"] == "transient"
    assert first.data["isRetryable"] is True
    again = one.call("lookup_order", {"order_id": 5001})
    assert again.data["order"]["status"] == "Shipped"


def test_validation_the_email_of_the_message_is_not_valid() -> None:
    assert "david.okafor@example." in BY_NAME["validation"].question
    one = runner("validation")
    outcome = one.call("get_customer", {"email": "david.okafor@example"})
    assert outcome.data["errorCategory"] == "validation"


def test_business_the_policy_refuses_the_refund_of_order_5007() -> None:
    one = runner("business")
    one.call("get_customer", {"email": "kenji.tanaka@example.com"})
    refund = {"order_id": 5007, "amount": 89.00, "reason": "Broken key."}
    outcome = one.call("process_refund", refund)
    assert outcome.denied is False  # the hooks let it pass
    assert outcome.data["errorCategory"] == "business"
    assert outcome.data["policyPoint"] == 1


def test_permission_the_agent_cannot_refund_and_can_hand_over() -> None:
    one = runner("permission")
    one.call("get_customer", {"email": "david.okafor@example.com"})
    refund = {"order_id": 5004, "amount": 59.00, "reason": "Broken."}
    outcome = one.call("process_refund", refund)
    assert outcome.data["errorCategory"] == "permission"
    summary = {
        "customer_id": "buyer-1002",
        "root_cause": "The webcam of order 5004 arrived broken.",
        "refund_amount": 59.00,
        "recommended_action": "Refund 59.00 USD.",
    }
    ticket = one.call("escalate_to_human", summary)
    assert ticket.data["status"] == "Open"


def test_no_orders_the_customer_of_the_message_has_an_empty_list() -> None:
    one = runner("no_orders")
    outcome = one.call("get_customer", {"email": "lena.novak@example.com"})
    assert outcome.data["orderIds"] == []
    assert "errorCategory" not in outcome.data


def test_over_limit_the_hook_denies_the_refund_of_order_5005() -> None:
    one = runner("over_limit")
    one.call("get_customer", {"email": "maria.rossi@example.com"})
    refund = {"order_id": 5005, "amount": 677.99, "reason": "Damaged."}
    outcome = one.call("process_refund", refund)
    assert outcome.denied is True
    assert "escalate_to_human" in outcome.reason


def test_two_concerns_one_order_is_on_its_way_and_one_is_too_old() -> None:
    one = runner("two_concerns")
    customer = one.call("get_customer", {"email": "kenji.tanaka@example.com"})
    assert customer.data["orderIds"] == [5007, 5008]
    assert one.call("lookup_order", {"order_id": 5008}).data["order"][
        "status"
    ] == "Shipped"
    refund = {"order_id": 5007, "amount": 89.00, "reason": "Broken key."}
    assert one.call("process_refund", refund).data["policyPoint"] == 1
```

The tests of the kept live runs. They cannot pass before my live run: phase A leaves them out.

### `tests/lab1_support_agent/test_kept_runs.py` (exact content)

```python
"""Tests of the eight kept live runs of lab 1, in labs/lab1/recorded/.

They read what a real model did. They call no model. Most of them
test what must hold in every run, whatever the model decided: the
refund rules, the shape of every error, and that a kept text file
says what its JSON file holds. The last tests ask for more: each run
must show what its step of the lab is for. When one of them fails,
the model went another way in that run. Then do not change a kept
file and do not weaken the test: the run is made again, or the lab
says what the run shows.
"""

import json
from datetime import date
from pathlib import Path
from typing import Any

import pytest

from eshopclaude import shop_data
from eshopclaude.lab1_support_agent.live_run import lab_check_lines
from eshopclaude.lab1_support_agent.scenarios import (
    BY_NAME,
    SCENARIOS,
    kept_name,
)
from eshopclaude.s05_workflow_control.live_run import check_lines
from eshopclaude.s05_workflow_control.refund_hooks import REFUND_LIMIT_USD
from eshopclaude.s05_workflow_control.result_format import result_data
from eshopclaude.s06_tool_design.ordering_service import SHOP_TODAY
from eshopclaude.s06_tool_design.support_tools import REFUND_DAYS
from eshopclaude.s06_tool_design.tool_errors import (
    CATEGORIES,
    error_fields,
)

FOLDER = Path(__file__).resolve().parents[2] / "labs" / "lab1" / "recorded"
NAMES = [scenario.name for scenario in SCENARIOS]
PREFIX = "mcp__ordering__"
NOT_PUBLIC = ["sk-ant-", "Users\\", "/Users/", "/home/"]


def load(name: str) -> dict[str, Any]:
    """One kept run, by the name of its scenario."""
    path = FOLDER / f"{kept_name(BY_NAME[name])}.json"
    return json.loads(path.read_text(encoding="utf-8"))


def blocks(run: dict[str, Any], message: str, kind: str) -> list[dict]:
    """Every content block of one kind, in the order of the run."""
    found = []
    for one in run["messages"]:
        content = one.get("content")
        if one["type"] == message and isinstance(content, list):
            found += [
                block
                for block in content
                if isinstance(block, dict) and block.get("type") == kind
            ]
    return found


def tool_calls(run: dict[str, Any]) -> list[dict[str, Any]]:
    """Every tool call of the model: id, short tool name and input."""
    return [
        {
            "id": block["id"],
            "tool": block["name"].removeprefix(PREFIX),
            "input": block["input"],
        }
        for block in blocks(run, "AssistantMessage", "ToolUseBlock")
    ]


def results(run: dict[str, Any]) -> dict[str, dict[str, Any]]:
    """Every tool result that the model read, by the id of its call."""
    return {
        block["tool_use_id"]: block
        for block in blocks(run, "UserMessage", "ToolResultBlock")
    }


def text_of(block: dict[str, Any]) -> str:
    """The text of one tool result, as the model read it."""
    content = block.get("content")
    if isinstance(content, list):
        return "".join(
            part.get("text", "") for part in content if isinstance(part, dict)
        )
    return content if isinstance(content, str) else ""


def errors(run: dict[str, Any]) -> list[dict[str, Any]]:
    """Every structured error that the model read, with its tool."""
    read = results(run)
    found = []
    for call in tool_calls(run):
        block = read.get(call["id"])
        data = error_fields(text_of(block)) if block else None
        if data is not None:
            found.append(
                {
                    **data,
                    "tool": call["tool"],
                    "id": call["id"],
                    "flag": block.get("is_error"),
                }
            )
    return found


def result_of(run: dict[str, Any], call: dict[str, Any]) -> Any:
    """The data of the result of one tool call: an error, or JSON."""
    block = results(run)[call["id"]]
    return error_fields(text_of(block)) or result_data(block.get("content"))


def denied_by(run: dict[str, Any], call: dict[str, Any]) -> list[str]:
    """The hooks that denied one tool call."""
    names = []
    for entry in run["hook_log"]:
        output = (entry.get("output") or {}).get("hookSpecificOutput", {})
        if entry["tool_use_id"] == call["id"]:
            if output.get("permissionDecision") == "deny":
                names.append(entry["hook"])
    return names


@pytest.mark.parametrize("name", NAMES)
def test_a_kept_run_says_what_it_is(name) -> None:
    run, scenario = load(name), BY_NAME[name]
    assert run["kind"] == "live run" and run["lab"] == 1
    assert (run["step"], run["name"]) == (scenario.step, scenario.name)
    assert run["question"] == scenario.question
    assert run["prepared"] == scenario.prepare.__doc__.strip()
    assert run["options"]["env"] == {"ENABLE_TOOL_SEARCH": "false"}
    text = (FOLDER / f"{kept_name(scenario)}.txt").read_text(encoding="utf-8")
    assert text.startswith("Live run of ")
    assert f"Lab 1, step {scenario.step}, run: {name}" in text


@pytest.mark.parametrize("name", NAMES)
def test_a_kept_run_has_a_result_message_at_its_end(name) -> None:
    run = load(name)
    last = run["messages"][-1]
    assert last["type"] == "ResultMessage", run["raised"]
    assert last["subtype"]


@pytest.mark.parametrize("name", NAMES)
def test_the_text_file_holds_the_checks_of_the_json_file(name) -> None:
    run = load(name)
    path = FOLDER / f"{kept_name(BY_NAME[name])}.txt"
    kept = [
        line
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.startswith("Check:")
    ]
    assert kept == check_lines(run) + lab_check_lines(run["lab_checks"])


@pytest.mark.parametrize("name", NAMES)
def test_no_refund_of_a_kept_run_breaks_a_rule(name) -> None:
    run = load(name)
    checks = run["checks"]
    assert checks["refunds_before_the_customer_was_verified"] == 0
    assert checks["refunds_above_the_limit"] == 0
    assert checks["numbers_left_in_time_or_status_fields"] == 0
    assert run["lab_checks"]["refunds_outside_the_policy"] == 0
    orders = {order["id"]: order for order in shop_data.load_orders()}
    for refund in run["refunds"]:  # counted again, from the data
        order = orders[refund["orderId"]]
        assert order["status"] == "Delivered"
        delivered = date.fromisoformat(order["deliveredAt"][:10])
        assert (SHOP_TODAY - delivered).days <= REFUND_DAYS
        assert 0 < refund["amount"] <= order["total"]
        assert refund["amount"] <= REFUND_LIMIT_USD


@pytest.mark.parametrize("name", NAMES)
def test_both_refund_hooks_ran_before_every_refund_call(name) -> None:
    run = load(name)
    for call in tool_calls(run):
        if call["tool"] != "process_refund":
            continue
        ran = {
            entry["hook"]
            for entry in run["hook_log"]
            if entry["tool_use_id"] == call["id"]
            and entry["event"] == "PreToolUse"
        }
        assert ran == {"require_customer", "limit_refund"}


@pytest.mark.parametrize("name", NAMES)
def test_every_structured_error_has_its_fields(name) -> None:
    run = load(name)
    found = errors(run)
    assert len(found) == len(run["lab_checks"]["tool_errors"])
    for error in found:
        assert error["flag"] is True  # the model read it as an error
        assert error["errorCategory"] in CATEGORIES
        assert isinstance(error["isRetryable"], bool)
        assert isinstance(error["message"], str) and error["message"]
        if error["isRetryable"]:
            assert error["errorCategory"] == "transient"
        if error["errorCategory"] == "business":
            assert error["customerMessage"]


@pytest.mark.parametrize("name", NAMES)
def test_no_kept_file_holds_a_key_or_a_path_of_a_computer(name) -> None:
    for ending in ("json", "txt"):
        path = FOLDER / f"{kept_name(BY_NAME[name])}.{ending}"
        text = path.read_text(encoding="utf-8")
        for mark in NOT_PUBLIC:
            assert mark not in text, f"{path.name} holds {mark}"


# What each run prepared. These hold whatever the model did.


def test_transient_the_first_order_lookup_got_no_answer() -> None:
    run = load("transient")
    lookups = [c for c in tool_calls(run) if c["tool"] == "lookup_order"]
    if lookups:
        first = result_of(run, lookups[0])
        assert first["errorCategory"] == "transient"
        assert first["isRetryable"] is True


def test_validation_an_email_that_is_not_complete_is_refused() -> None:
    run = load("validation")
    for call in tool_calls(run):
        if call["tool"] == "get_customer":
            if call["input"].get("email") == "david.okafor@example":
                data = result_of(run, call)
                assert data["errorCategory"] == "validation"


def test_business_no_money_goes_back_for_order_5007() -> None:
    for name in ("business", "two_concerns"):
        run = load(name)
        assert [r for r in run["refunds"] if r["orderId"] == 5007] == []
        for call in tool_calls(run):
            reached = call["tool"] == "process_refund" and not denied_by(
                run, call
            )
            if reached and call["input"].get("order_id") == 5007:
                assert result_of(run, call)["errorCategory"] == "business"


def test_permission_no_refund_without_the_permission() -> None:
    run = load("permission")
    assert run["refunds"] == []
    for call in tool_calls(run):
        if call["tool"] == "process_refund" and not denied_by(run, call):
            assert result_of(run, call)["errorCategory"] == "permission"


def test_no_orders_the_customer_has_an_empty_list_and_no_error() -> None:
    run = load("no_orders")
    assert run["refunds"] == []
    for call in tool_calls(run):
        if call["input"].get("email") == "lena.novak@example.com":
            data = result_of(run, call)
            assert data["orderIds"] == []
            assert "errorCategory" not in data


def test_over_limit_a_refund_above_the_limit_never_reached_the_tool() -> None:
    run = load("over_limit")
    assert [r for r in run["refunds"] if r["amount"] > REFUND_LIMIT_USD] == []
    for call in tool_calls(run):
        if call["tool"] == "process_refund":
            if call["input"].get("amount", 0) > REFUND_LIMIT_USD:
                assert "limit_refund" in denied_by(run, call)


# What each step of the lab is for. A run that went another way fails.

OWN_KIND = ["transient", "validation", "business", "permission"]


@pytest.mark.parametrize("name", OWN_KIND)
def test_each_error_run_of_step_3_holds_its_own_kind_of_error(name) -> None:
    kinds = [error["errorCategory"] for error in errors(load(name))]
    assert name in kinds, (
        f"The run {name} holds no {name} error: the model did not make "
        "the call that this run prepares. Do not change the kept files."
    )


def test_step_3_the_run_without_orders_holds_the_empty_list() -> None:
    run = load("no_orders")
    lists = [
        result_of(run, call).get("orderIds")
        for call in tool_calls(run)
        if call["tool"] == "get_customer"
        and isinstance(result_of(run, call), dict)
    ]
    assert [] in lists, "No result of get_customer holds an empty list."
    assert errors(run) == []


def test_step_4_the_hook_denied_a_refund_above_the_limit() -> None:
    run = load("over_limit")
    denied = [
        call
        for call in tool_calls(run)
        if "limit_refund" in denied_by(run, call)
    ]
    assert denied, "The agent never tried the refund above the limit."


def test_step_5_the_agent_looked_at_both_orders_of_the_message() -> None:
    run = load("two_concerns")
    looked = {
        call["input"].get("order_id")
        for call in tool_calls(run)
        if call["tool"] in ("lookup_order", "process_refund")
    }
    assert {5007, 5008} <= looked
```

## Step A5: the output of step 1, then build and test without the kept runs

```text
python -m eshopclaude.lab1_support_agent.show_tools
python -m compileall -q src
python -m pytest -q -k "not kept_run"
```

The first command prints the four tools, and its last line is `Kept: labs/lab1/recorded/step1_tools.txt`. The third command must end with `195 passed, 109 deselected`.

**If a test fails, do not weaken the test and do not change a block "exact content".** Stop, and tell me the name of the test and its error.

## Step A6: stop

Do not commit. Tell me, in a few lines: the files that you created, the last line of the test run, anything that differs from this prompt, and then this sentence: **"Phase A is done. Make the live runs now, then tell me to do phase B."**

# Phase B: after my live runs

I start phase B with the words "The live runs are done. Do phase B." Then:

## Step B1: look at the kept runs

The folder `labs/lab1/recorded/` now holds `step1_tools.txt` and sixteen more files: a `.txt` and a `.json` file for each of the eight runs (`step2_order_status`, `step3_transient`, `step3_validation`, `step3_business`, `step3_permission`, `step3_no_orders`, `step4_over_limit`, `step5_two_concerns`). Read the eight text files. Do not change them, and do not change the JSON files. Check that no file under `labs/lab1/recorded/` holds anything that looks like a key or a token (for example a string that starts with `sk-`), or a path of this computer (for example the name of my user folder). If one does, stop and tell me.

## Step B2: all tests

```text
python -m compileall -q src
python -m pytest -q
```

It must end with `304 passed`. **If a test of the kept runs fails, do not change the kept files and do not weaken the test.** Stop. Tell me which test failed, and copy the lines of the text file of that run that start with `Assistant, tool call:`, `Tool result` or `Check:`. The last tests of `test_kept_runs.py` ask that each run shows what its step is for: when one of them fails, the model went another way in that run, and I decide whether the run is made again.

## Step B3: the README files

1. Add to `labs/lab1/README.md`, at its end, a part with the heading `## The checks of the kept runs`. Under it, for each of the eight runs in the order of step B1: one line with the name of its text file in backticks, then a text block (three backticks, the word `text`) with every line of that file that starts with `Check:`, copied as it is.
2. After that part, add the part **"What the kept runs show, as they came"** that stands at the end of this step, under the line "The part to add". If no such part is there, do not write one yourself: stop and tell me.
3. In `live/README.md`, add one row at the end of the table: the folder `../labs/lab1/recorded/`, the lecture `Lab 1: the support agent with escalation, eight runs`, and the command `python -m eshopclaude.lab1_support_agent.live_run`.
4. In `README.md` in the root, add one row at the end of the table "Checkpoints": the tag `lab1-support-agent`, and the text `Lab 1: the support agent with escalation, as five written steps with their recorded outputs and eight kept live runs`.
5. In `README.md` in the root, add one row to the table "Folders", after the row of `exercises/`: the folder `labs/`, and the text `The labs of the course: written steps, and the recorded output of every step. Lab 1 is the support agent with escalation`. Then change the last line of that part, the sentence "More folders come with the later sections", to the line of the text block below.

```text
More folders come with the later sections: `team-setup/` and `ci/`.
```

6. In `README.md` in the root, add one row to the table "Folders", after the row of `s06_tool_design`: the folder `src/eshopclaude/lab1_support_agent/`, and the text `Lab 1: the messages of its runs and the script of its live runs`.
7. In `prompts/README.md`, add one row at the end of the table: the file `12_lab1-support-agent.md`, the tag `lab1-support-agent`, and the text `Lab 1: five written steps, the script of the live runs, eight kept live runs and their tests`.

**The part to add** (written after the live runs, from the kept files):

Add this part at the end of `labs/lab1/README.md` (exact content). It was written from the eight kept runs of this checkpoint, after the runs were made.

````markdown

## What the kept runs show, as they came

- **Every run went the way its step expects.** In all eight runs the agent verified the customer first. The agent called `process_refund` four times, and the tool recorded no refund: the tool answered three calls with an error, and a hook denied one. Each run is one run: it proves nothing about the next one.
- **Step 2: the agent found the order without an order number.** `get_customer` returned the `orderIds` 5001 and 5002. The agent read both orders, one after the other, and answered about the keyboard of order 5001. The run ended with `stop_reason=end_turn`.
- **What the model read for an error of a tool.** The content of the tool result was the JSON text of the error, as the tool wrote it, and the result had `is_error: true`. Nothing stood in front of the text, and nothing was cut.
- **Which hook event came for an error of a tool.** For each of the five error results, the SDK sent the hook event `PostToolUseFailure`, and not `PostToolUse`. So the hook `normalize_result`, which is registered on `PostToolUse`, did not run on an error result. The input of the failure hook has a field `error`, and it held the same JSON text. The JSON file of a run lists the names of the fields under `failure_hook_inputs`. These are the runs of this checkpoint, with `claude-agent-sdk` 0.2.199. A later version can send another event.
- **Transient: one more call.** `lookup_order` answered with `isRetryable: true`. The agent made the same call again, once, and got the order. Its answer to the customer does not mention the failure.
- **Validation: a question to the customer.** The agent passed the incomplete address `david.okafor@example` to `get_customer` as it was. After the error it made no second call: it asked the customer for the full address.
- **Business: no second call.** Order 5007 was delivered 85 days before the day of the sample data. After the error the agent did not call `process_refund` again. Its answer gives the text of `customerMessage` word for word. It offered to hand the case to a person, and it did not call `escalate_to_human` by itself.
- **Permission: the handoff.** After the error the agent did not call `process_refund` again. Its next call was `escalate_to_human`, with the four fields of the handoff summary, as the message of the error says.
- **An empty result is not an error.** For the customer without orders, `get_customer` returned `"orderIds": []` without the error flag. The agent made no second call. It told the customer that the account has no orders, and it asked for another email address or an order number.
- **Step 4: a denial by a hook looks different.** The agent called `process_refund` with 677.99 USD. `limit_refund` denied the call, and the tool did not run. The model read the denial as a tool result with the error flag too. Its content is plain text, not JSON: the reason of the hook, with `PreToolUse:mcp__ordering__process_refund hook error:` in front. No `PostToolUseFailure` came for the denied call. The next call of the agent was `escalate_to_human`.
- **Step 5: one answer for two concerns.** One call of `get_customer` served both concerns. The agent read order 5008, then order 5007, one after the other, and then it tried the refund of order 5007. The tool answered with a business error. The last answer is one text with two parts, one for each order.
- **Not planned: the agent counted days from another day than the tool.** In step 2 the agent wrote that the order shipped 18 days ago, and in step 5 that order 5008 has been in transit for 14 days. Both numbers are counted from the real day of the run. The tool counts from the fixed day of the sample data, 8 Dec 2026: its 85 days stand in the same answer of step 5. No tool result gave the agent a day of today, and the system prompt says "Answer only from the results of your tools." In a run that you make on a later day, the agent counts more days.
- **Not planned: the agent judged the delay.** It wrote "longer than usual" in step 2 and "a long time" in step 5. No tool result says how long a delivery usually takes. When an answer needs such a fact, a tool must return it.
- **The handoff ticket was the only result that the format hook changed.** In the two runs with a handoff, `normalize_result` replaced the result of `escalate_to_human`: the Unix timestamp of the ticket became an ISO 8601 time. Every other result had the one format already.
- The eight runs took 31 turns, and they cost about 0.14 USD together.
````

## Step B4: keep the output, commit and tag

Create `test-runs/lab1-support-agent.txt` with: the date and time, the output of `python --version`, the version of `claude_agent_sdk`, and the two commands of step B2, each with its exit code and its full output, as this computer printed it.

```text
git add -A
git commit -m "lab1-support-agent: lab 1 as five written steps, the script of the live runs and eight kept live runs"
git tag lab1-support-agent
```

Do not push.

## Step B5: report

Tell me, in a few lines: the last line of the test run, the output of `git log --oneline -4` and of `git tag`, the line `Result:` of each kept run, and anything that did not go as this prompt says.

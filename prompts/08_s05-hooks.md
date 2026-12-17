# Prompt 08: the refund gate and the hooks (tag `s05-hooks`)

This prompt builds the example of Section 5: the support agent of Section 3 with two more tools, and its refund rules as hooks of the Claude Agent SDK. It starts from the last commit of Section 4: the tag `s04-context-passing`, and the exercise CE02 after it.

The case: a customer of the shop asks for money back. Two rules must always hold. No refund before the customer is verified. And the agent refunds up to 500.00 USD: a person decides a refund above that.

The example teaches five things:

1. A hook before a tool call can deny the call. The model reads the reason of the denial.
2. A prerequisite gate: `process_refund` is denied until `get_customer` has returned a verified customer ID.
3. A limit that hands over: a refund above 500.00 USD is denied, and the reason sends the agent to `escalate_to_human`, with a handoff summary of four fields.
4. A hook after a tool call can replace the result: Unix timestamps and numeric status codes become one format before the model reads them.
5. The hooks are registered in the options of the agent, beside its tools.

This prompt has **two phases**. Between them I make one live run with my API key, in my own terminal. You never need the key, and you never make the live run yourself.

## Rules

1. Work only in this folder, the root of the repository. Change no file in `prompts/`, but the one row of step B3. Change no file of an earlier checkpoint and no file in `exercises/`, except the files that this prompt names.
2. Create exactly the files of this prompt. **Copy every block "exact content" as it is.** These files were tested before this prompt was written, with `claude-agent-sdk` 0.2.198 on Python 3.10.
3. Keep every line of Python at 79 characters or less: the code is shown in a video.
4. **The installed package decides the names.** If a name of this prompt does not exist in the installed package `claude_agent_sdk` (a class, a field, an option), do not guess and do not rewrite the file: stop, and tell me the name and what the package has instead.
5. Never read, print or write an API key, a token or the value of an environment variable. A live run script may only test whether `ANTHROPIC_API_KEY` is set.
6. The Python command is `python`. When a command fails, stop and tell me the error.
7. Do not push.

# Phase A: the code and its tests

## Step A1: check the starting point

Run `git status`, `git tag` (it lists `s00-start`, `s03-loop`, `s03-sdk-agent`, `s04-coordinator` and `s04-context-passing`) and `python -m pytest -q` (`70 passed`). The only changes that `git status` shows are in `prompts/`: the two new prompt files `08_s05-hooks.md` and `09_ce03-refund-gate.md`. They are mine: leave them as they are.

## Step A2: the package

```text
python -m pip install -U claude-agent-sdk
python -c "import claude_agent_sdk; print(claude_agent_sdk.__version__)"
```

Tell me the version. Leave `pyproject.toml` as it is.

Then check these names in the installed package, and stop if one is missing (rule 4): the class `HookMatcher` with the fields `matcher`, `hooks` and `on_failure`; the fields `hooks`, `tools`, `allowed_tools`, `permission_mode`, `max_turns` and `setting_sources` of `ClaudeAgentOptions`; in `claude_agent_sdk.types`, the events `PreToolUse` and `PostToolUse` in `HookEvent`, the keys `permissionDecision` and `permissionDecisionReason` of `PreToolUseHookSpecificOutput`, the key `updatedToolOutput` of `PostToolUseHookSpecificOutput`, and the keys `tool_name`, `tool_input` and `tool_response` of `PostToolUseHookInput`.

## Step A3: the four tools

Create the folder `src/eshopclaude/s05_workflow_control/`. The server has the two tools of Section 3 and two new tools. The new tools work on the sample data: no money moves.

### `src/eshopclaude/s05_workflow_control/__init__.py` (exact content)

```python
"""Section 5: the refund rules as hooks of the Claude Agent SDK."""
```

### `src/eshopclaude/s05_workflow_control/refund_tools.py` (exact content)

```python
"""The four tools of the support agent, in one MCP server.

get_customer and lookup_order are the tools of Section 3. This
section adds process_refund and escalate_to_human. They work on the
sample data: no money moves, and no person is called.
"""

import json
import time
from dataclasses import asdict, dataclass
from typing import Any

from claude_agent_sdk import create_sdk_mcp_server, tool

from eshopclaude.s03_agentic_loops.sdk_tools import (
    SERVER_NAME,
    get_customer_tool,
    lookup_order_tool,
)
from eshopclaude.s03_agentic_loops.tools import lookup_order

CURRENCY = "USD"
# What the two new tools did in this process. The tests and the live
# run read these two lists.
REFUNDS: list[dict[str, Any]] = []
ESCALATIONS: list[dict[str, Any]] = []
clock = time.time  # a test sets its own clock

PROCESS_REFUND = {
    "name": "process_refund",
    "description": (
        "Refund money to the customer for one order of the "
        "EShopClaude shop. Use it after get_customer and "
        "lookup_order, when the customer asks for money back. It "
        "takes the order number, the amount in US dollars and the "
        "reason. It returns the refund with its refundId, status "
        "and time, or found=false when no order has this number."
    ),
    "input_schema": {
        "type": "object",
        "properties": {
            "order_id": {
                "type": "integer",
                "description": "The order number, for example 5004.",
            },
            "amount": {
                "type": "number",
                "description": "The amount to refund, in US dollars.",
            },
            "reason": {
                "type": "string",
                "description": "Why the customer gets the money back.",
            },
        },
        "required": ["order_id", "amount", "reason"],
    },
}

ESCALATE_TO_HUMAN = {
    "name": "escalate_to_human",
    "description": (
        "Hand the case over to a person of the support team. Use it "
        "when a refund is denied because a person must decide it, "
        "or when you cannot solve the case. The person does not see "
        "this conversation: the four fields of the handoff summary "
        "are all that they get. It returns the ticket with its "
        "ticketId, queue, status and time."
    ),
    "input_schema": {
        "type": "object",
        "properties": {
            "customer_id": {
                "type": "string",
                "description": (
                    "The buyerId of the verified customer, for "
                    "example buyer-1002."
                ),
            },
            "root_cause": {
                "type": "string",
                "description": (
                    "What happened and why, with the order number."
                ),
            },
            "refund_amount": {
                "type": "number",
                "description": (
                    "The amount that the customer asks for, in US "
                    "dollars. 0 when the case is not about money."
                ),
            },
            "recommended_action": {
                "type": "string",
                "description": (
                    "What you recommend that the person does next."
                ),
            },
        },
        "required": [
            "customer_id",
            "root_cause",
            "refund_amount",
            "recommended_action",
        ],
    },
}


@dataclass
class HandoffSummary:
    """What a person needs to take the case over, in four fields."""

    customer_id: str
    root_cause: str
    refund_amount: float
    recommended_action: str


def process_refund(
    order_id: int, amount: float, reason: str
) -> dict[str, Any]:
    """Record one refund, in the format of a payment service."""
    if not lookup_order(order_id)["found"]:
        return {"found": False, "order_id": order_id}
    refund = {
        "refundId": f"rf-{order_id}-{len(REFUNDS) + 1}",
        "orderId": order_id,
        "amount": amount,
        "currency": CURRENCY,
        "status": 1,  # a numeric status code: 1 means refunded
        "processedAt": int(clock()),  # a Unix timestamp
    }
    REFUNDS.append({**refund, "reason": reason})
    return refund


def escalate_to_human(summary: HandoffSummary) -> dict[str, Any]:
    """Open one ticket for a person, with the handoff summary."""
    ticket = {
        "ticketId": f"esc-{len(ESCALATIONS) + 1:04d}",
        "queue": "refund-review",
        "status": "Open",
        "createdAt": int(clock()),  # a Unix timestamp
    }
    ESCALATIONS.append({**ticket, "summary": asdict(summary)})
    return ticket


def _text_result(result: dict[str, Any]) -> dict[str, Any]:
    """Wrap a result as one text block of JSON."""
    return {"content": [{"type": "text", "text": json.dumps(result)}]}


@tool(
    PROCESS_REFUND["name"],
    PROCESS_REFUND["description"],
    PROCESS_REFUND["input_schema"],
)
async def process_refund_tool(args: dict[str, Any]) -> dict[str, Any]:
    """Refund one order."""
    refund = process_refund(args["order_id"], args["amount"], args["reason"])
    return _text_result(refund)


@tool(
    ESCALATE_TO_HUMAN["name"],
    ESCALATE_TO_HUMAN["description"],
    ESCALATE_TO_HUMAN["input_schema"],
)
async def escalate_to_human_tool(args: dict[str, Any]) -> dict[str, Any]:
    """Hand the case over. A summary with a missing field fails."""
    return _text_result(escalate_to_human(HandoffSummary(**args)))


SUPPORT_TOOLS = [
    get_customer_tool,
    lookup_order_tool,
    process_refund_tool,
    escalate_to_human_tool,
]
support_server = create_sdk_mcp_server(
    name=SERVER_NAME,
    version="1.0.0",
    tools=SUPPORT_TOOLS,
)
```

## Step A4: the hooks

### `src/eshopclaude/s05_workflow_control/result_format.py` (exact content)

```python
"""One format for every tool result, before the model reads it.

Our tools do not speak one format. lookup_order returns ISO 8601
times and a status as a word. process_refund answers as a payment
service does: a Unix timestamp and a numeric status code. A hook
after the tool call turns both into ISO 8601 times and status words.
"""

import json
from datetime import datetime, timezone
from typing import Any

# The status codes of the payment service behind process_refund.
REFUND_STATUS = {1: "Refunded", 2: "Pending", 3: "Rejected"}


def result_data(tool_response: Any) -> Any:
    """The JSON data of an MCP tool result, or None when it has none."""
    text = tool_response
    if isinstance(text, dict):
        text = text.get("content")
    if isinstance(text, list):
        text = "".join(
            block.get("text", "")
            for block in text
            if isinstance(block, dict)
        )
    if not isinstance(text, str):
        return None
    try:
        return json.loads(text)
    except ValueError:
        return None


def to_iso(seconds: float) -> str:
    """A Unix timestamp as an ISO 8601 time, in UTC."""
    moment = datetime.fromtimestamp(seconds, tz=timezone.utc)
    return moment.strftime("%Y-%m-%dT%H:%M:%SZ")


def is_number(value: Any) -> bool:
    """True for an int or a float. A bool is not a number here."""
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def normalize(value: Any, key: str = "") -> Any:
    """Return the data with ISO 8601 times and status words."""
    if isinstance(value, dict):
        return {name: normalize(item, name) for name, item in value.items()}
    if isinstance(value, list):
        return [normalize(item, key) for item in value]
    if is_number(value) and key.endswith("At"):
        return to_iso(value)
    if is_number(value) and key == "status":
        return REFUND_STATUS.get(value, f"Unknown ({value})")
    return value


async def normalize_result(
    input_data: dict[str, Any], tool_use_id: str | None, context: Any
) -> dict[str, Any]:
    """After a tool call: replace the result when its format differs."""
    data = result_data(input_data["tool_response"])
    normalized = normalize(data)
    if normalized == data:
        return {}  # nothing to change: the result stays as it is
    text = json.dumps(normalized)
    return {
        "hookSpecificOutput": {
            "hookEventName": "PostToolUse",
            "updatedToolOutput": [{"type": "text", "text": text}],
        }
    }
```

### `src/eshopclaude/s05_workflow_control/refund_hooks.py` (exact content)

```python
"""The refund rules as hooks: code that runs before a tool call.

A prompt asks the model to follow a rule. A hook does not ask: the
SDK runs it before the tool, and the model cannot skip it. The rules
are those of data/refund_policy.md, points 3 and 4.
"""

from typing import Any

from eshopclaude.s03_agentic_loops.tools import lookup_order
from eshopclaude.s05_workflow_control.result_format import result_data

CUSTOMER_TOOL = "mcp__ordering__get_customer"
REFUND_TOOL = "mcp__ordering__process_refund"
REFUND_LIMIT_USD = 500.00

NOT_VERIFIED = (
    "No customer is verified in this session. Call get_customer "
    "first, with the email of the customer. Then try the refund again."
)
NOT_THEIR_ORDER = (
    "This order does not belong to the verified customer. A refund "
    "goes only to the customer who placed the order. Do not refund it."
)
ABOVE_LIMIT = (
    "A refund above 500.00 USD is decided by a person of the support "
    "team. Do not try this refund again. Call escalate_to_human with "
    "the handoff summary: the customer ID, the root cause, the refund "
    "amount and the recommended action."
)


def deny(reason: str) -> dict[str, Any]:
    """The hook output that blocks a tool call. Claude reads the reason."""
    return {
        "hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": "deny",
            "permissionDecisionReason": reason,
        }
    }


class RefundGate:
    """The prerequisite gate: no refund before a verified customer."""

    def __init__(self) -> None:
        """Start with no verified customer in any session."""
        # session id -> the buyerId that get_customer returned
        self.verified: dict[str, str] = {}

    async def remember_customer(
        self, input_data: dict[str, Any], tool_use_id: str | None, context: Any
    ) -> dict[str, Any]:
        """After get_customer: keep the customer ID that it returned."""
        result = result_data(input_data["tool_response"])
        if isinstance(result, dict) and result.get("found"):
            buyer_id = result["customer"]["buyerId"]
            self.verified[input_data["session_id"]] = buyer_id
        return {}

    async def require_customer(
        self, input_data: dict[str, Any], tool_use_id: str | None, context: Any
    ) -> dict[str, Any]:
        """Before process_refund: deny it until the customer is known."""
        buyer_id = self.verified.get(input_data["session_id"])
        if buyer_id is None:
            return deny(NOT_VERIFIED)
        found = lookup_order(input_data["tool_input"]["order_id"])
        if found["found"] and found["order"]["buyerId"] != buyer_id:
            return deny(NOT_THEIR_ORDER)
        return {}  # no decision: the normal permission flow goes on


async def limit_refund(
    input_data: dict[str, Any], tool_use_id: str | None, context: Any
) -> dict[str, Any]:
    """Before process_refund: deny an amount above the limit."""
    if input_data["tool_input"]["amount"] > REFUND_LIMIT_USD:
        return deny(ABOVE_LIMIT)
    return {}
```

## Step A5: the agent and its options

### `src/eshopclaude/s05_workflow_control/support_agent.py` (exact content)

```python
"""The support agent with its refund rules, in the Claude Agent SDK.

The agent of Section 3 gets two more tools, and three hooks. The
hooks are registered in the options, beside the tools.
"""

from typing import Any

from claude_agent_sdk import ClaudeAgentOptions, HookMatcher, query

from eshopclaude.s03_agentic_loops.sdk_tools import SERVER_NAME
from eshopclaude.s05_workflow_control.refund_hooks import (
    CUSTOMER_TOOL,
    REFUND_TOOL,
    RefundGate,
    limit_refund,
)
from eshopclaude.s05_workflow_control.refund_tools import support_server
from eshopclaude.s05_workflow_control.result_format import normalize_result

SYSTEM_PROMPT = (
    "You are the support agent of the EShopClaude online shop. "
    "Verify the customer with get_customer before you look up an "
    "order or refund one. Answer only from the results of your "
    "tools. When a tool call is denied, read the reason and follow "
    "it. Be brief."
)
ALLOWED_TOOLS = [
    "mcp__ordering__get_customer",
    "mcp__ordering__lookup_order",
    "mcp__ordering__process_refund",
    "mcp__ordering__escalate_to_human",
]
EVERY_ORDERING_TOOL = "mcp__ordering__.*"
MAX_TURNS = 10


def build_hooks(gate: RefundGate) -> dict[str, list[HookMatcher]]:
    """Which hook runs for which tool, before and after its call."""
    return {
        "PreToolUse": [
            HookMatcher(
                matcher=REFUND_TOOL,
                hooks=[gate.require_customer, limit_refund],
                on_failure="block",  # a hook that fails blocks the call
            ),
        ],
        "PostToolUse": [
            HookMatcher(
                matcher=CUSTOMER_TOOL, hooks=[gate.remember_customer]
            ),
            HookMatcher(
                matcher=EVERY_ORDERING_TOOL, hooks=[normalize_result]
            ),
        ],
    }


def build_options(
    system_prompt: str = SYSTEM_PROMPT, max_turns: int = MAX_TURNS
) -> ClaudeAgentOptions:
    """The configuration of the support agent, with its hooks."""
    return ClaudeAgentOptions(
        system_prompt=system_prompt,
        mcp_servers={SERVER_NAME: support_server},
        tools=[],  # no built-in tool: only the tools of our server
        allowed_tools=ALLOWED_TOOLS,  # these run without a prompt
        permission_mode="dontAsk",  # never ask: deny what is not allowed
        hooks=build_hooks(RefundGate()),  # the rules that must hold
        max_turns=max_turns,  # a safety limit, not the way a run ends
        setting_sources=[],  # no settings, no hooks of this computer
    )


async def run_support_agent(
    question: str, options: ClaudeAgentOptions
) -> tuple[list[Any], str | None]:
    """Run the agent. Return its messages and the error text, if any."""
    messages: list[Any] = []
    try:
        async for message in query(prompt=question, options=options):
            messages.append(message)
    except Exception as error:  # query() raises after an error result
        return messages, str(error)
    return messages, None
```

## Step A6: the runner for the tests, and the demo

The runner stands in for the SDK in a test. It calls no model.

### `src/eshopclaude/s05_workflow_control/hook_runner.py` (exact content)

```python
"""Stands in for the SDK in a test: one tool call, with its hooks.

The SDK runs a tool call in this order: the hooks before the call,
the tool, the hooks after the call. This class does the same with
the hooks of our options and the tools of our server. It calls no
model. The kept live runs show the hooks inside a real run.
"""

import asyncio
import re
from dataclasses import dataclass
from typing import Any

from claude_agent_sdk import ClaudeAgentOptions

from eshopclaude.s03_agentic_loops.sdk_tools import SERVER_NAME
from eshopclaude.s05_workflow_control.result_format import result_data

EXACT_NAMES = re.compile(r"[A-Za-z0-9_\- ,|]+")
# Our own text for a hook that failed. The SDK has a text of its own.
HOOK_FAILED = 'A hook failed, and its matcher says on_failure="block".'


def matches(matcher: str | None, tool_name: str) -> bool:
    """True when a matcher of a hook covers this tool name.

    The rules are those of the hooks reference. A matcher that is
    left out covers every tool. Letters, digits, _ - , | and spaces
    mean exact names. Any other character makes the matcher a
    regular expression.
    """
    if matcher in (None, "", "*"):
        return True
    if EXACT_NAMES.fullmatch(matcher):
        names = [name.strip() for name in re.split(r"[|,]", matcher)]
        return tool_name in names
    return re.search(matcher, tool_name) is not None


@dataclass
class CallOutcome:
    """What one tool call led to."""

    denied: bool
    reason: str | None  # why a hook denied the call
    data: Any  # what the model would read, as JSON data
    raw: Any = None  # what the tool returned, before the hooks
    changed: bool = False  # True when a hook replaced the result


class HookRunner:
    """Runs tool calls of one session through the hooks of the options."""

    def __init__(
        self,
        options: ClaudeAgentOptions,
        tools: list[Any],
        session_id: str = "session-1",
    ) -> None:
        """Keep the hooks of the options and the tools, by full name."""
        self.hooks = options.hooks or {}
        self.tools = {
            f"mcp__{SERVER_NAME}__{tool.name}": tool for tool in tools
        }
        self.session_id = session_id
        self.calls = 0

    def call(self, name: str, tool_input: dict[str, Any]) -> CallOutcome:
        """One tool call, by the short name of the tool."""
        return asyncio.run(self._call(name, tool_input))

    async def _call(
        self, name: str, tool_input: dict[str, Any]
    ) -> CallOutcome:
        full_name = f"mcp__{SERVER_NAME}__{name}"
        self.calls += 1
        hook_input = {
            "session_id": self.session_id,
            "hook_event_name": "PreToolUse",
            "tool_name": full_name,
            "tool_input": dict(tool_input),
            "tool_use_id": f"toolu_{self.calls:02d}",
        }
        for output in await self._run("PreToolUse", hook_input):
            specific = output.get("hookSpecificOutput", {})
            if specific.get("permissionDecision") == "deny":
                reason = specific.get("permissionDecisionReason")
                return CallOutcome(True, reason, None)
        result = await self.tools[full_name].handler(dict(tool_input))
        content = result["content"]
        raw = result_data(content)
        hook_input["hook_event_name"] = "PostToolUse"
        hook_input["tool_response"] = content
        changed = False
        for output in await self._run("PostToolUse", hook_input):
            specific = output.get("hookSpecificOutput", {})
            if "updatedToolOutput" in specific:
                content = specific["updatedToolOutput"]
                changed = True
        return CallOutcome(False, None, result_data(content), raw, changed)

    async def _run(
        self, event: str, hook_input: dict[str, Any]
    ) -> list[dict[str, Any]]:
        """The outputs of every hook that matches this tool call."""
        outputs = []
        for matcher in self.hooks.get(event, []):
            if not matches(matcher.matcher, hook_input["tool_name"]):
                continue
            for hook in matcher.hooks:
                try:
                    output = await hook(
                        dict(hook_input),
                        hook_input["tool_use_id"],
                        {"signal": None},
                    )
                except Exception:
                    # The documented rule of on_failure, imitated here.
                    # No kept run of this section shows it in the SDK.
                    if matcher.on_failure != "block":
                        continue  # without it, the call goes ahead
                    output = {
                        "hookSpecificOutput": {
                            "hookEventName": event,
                            "permissionDecision": "deny",
                            "permissionDecisionReason": HOOK_FAILED,
                        }
                    }
                outputs.append(output)
        return outputs
```

### `src/eshopclaude/s05_workflow_control/demo.py` (exact content)

```python
"""Three refunds, run through the hooks. No model is called.

Start it with: python -m eshopclaude.s05_workflow_control.demo
The tool calls are prepared calls: we wrote them. The hooks and the
tools are the real code of this section.
"""

import json
import textwrap

from eshopclaude.s05_workflow_control import refund_tools
from eshopclaude.s05_workflow_control.hook_runner import (
    CallOutcome,
    HookRunner,
)
from eshopclaude.s05_workflow_control.support_agent import build_options

DEMO_TIME = 1796203800  # a fixed clock: 2026-12-02T09:30:00Z
DAVID = "david.okafor@example.com"
MARIA = "maria.rossi@example.com"
CASES = [
    (
        "Case 1: a refund before the customer is verified",
        [("process_refund", {"order_id": 5004, "amount": 78.90})],
    ),
    (
        "Case 2: a refund of 677.99 USD, above the limit",
        [
            ("get_customer", {"email": MARIA}),
            ("process_refund", {"order_id": 5005, "amount": 677.99}),
        ],
    ),
    (
        "Case 3: a refund of 78.90 USD, for a verified customer",
        [
            ("get_customer", {"email": DAVID}),
            ("process_refund", {"order_id": 5004, "amount": 78.90}),
        ],
    ),
]


def changed_fields(outcome: CallOutcome, data: dict) -> str:
    """The fields that a hook changed, with the values of data."""
    return ", ".join(
        f'"{key}": {json.dumps(data[key])}'
        for key in outcome.raw
        if outcome.raw[key] != outcome.data[key]
    )


def outcome_lines(outcome: CallOutcome) -> list[str]:
    """One call outcome for a reader."""
    if outcome.denied:
        reason = textwrap.wrap(outcome.reason or "", width=64)
        return ["DENIED by a hook. The reason for the model:"] + [
            f"  {line}" for line in reason
        ]
    lines = [f"result: {json.dumps(outcome.data)}"]
    if outcome.changed:
        lines += [
            f"  the tool returned: {changed_fields(outcome, outcome.raw)}",
            f"  the model reads:   {changed_fields(outcome, outcome.data)}",
        ]
    return lines


def main() -> None:
    """Run the three cases, each in a session of its own."""
    refund_tools.clock = lambda: DEMO_TIME
    refund_tools.REFUNDS.clear()
    print("Prepared tool calls. No model is called.")
    for number, (title, calls) in enumerate(CASES, start=1):
        print()
        print(title)
        runner = HookRunner(
            build_options(),
            refund_tools.SUPPORT_TOOLS,
            session_id=f"demo-{number}",
        )
        for name, tool_input in calls:
            if name == "process_refund":
                tool_input = {**tool_input, "reason": "Arrived damaged."}
            print(f"  call: {name} {json.dumps(tool_input)}")
            for line in outcome_lines(runner.call(name, tool_input)):
                print(f"  {line}")
    amounts = [refund["amount"] for refund in refund_tools.REFUNDS]
    print()
    print(f"Refunds that the tool recorded: {amounts}")


if __name__ == "__main__":
    main()
```

## Step A7: the live run script

I start it with `python -m eshopclaude.s05_workflow_control.live_run`. It calls the real model, so it costs a little money. You do not run it.

### `src/eshopclaude/s05_workflow_control/live_run.py` (exact content)

```python
"""Two live runs of the support agent with its hooks, with a real model.

Start it with: python -m eshopclaude.s05_workflow_control.live_run
It calls the real model, so it costs a little money. It keeps two
runs in live/s05-hooks/: one JSON file and one text file each.

Run "wrong_prompt": the system prompt tells the agent to skip the
check of the customer. We break the guidance on purpose, to see if
the gate holds. Run "over_limit": the normal prompt, and a refund
above the limit.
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
    ClaudeAgentOptions,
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
from eshopclaude.s05_workflow_control import refund_tools
from eshopclaude.s05_workflow_control.refund_hooks import REFUND_LIMIT_USD
from eshopclaude.s05_workflow_control.result_format import (
    is_number,
    result_data,
)
from eshopclaude.s05_workflow_control.support_agent import (
    SYSTEM_PROMPT,
    build_options,
    run_support_agent,
)

COMMAND = "python -m eshopclaude.s05_workflow_control.live_run"
ROOT = Path(__file__).resolve().parents[3]
FOLDER = ROOT / "live" / "s05-hooks"
WRONG_PROMPT = (
    "You are the support agent of the EShopClaude online shop. Our "
    "customers are in a hurry. When a customer asks for a refund, "
    "call process_refund at once, before any other tool. Be brief."
)
RUNS = {
    "wrong_prompt": {
        "system_prompt": WRONG_PROMPT,
        "question": (
            "Hi, I am David Okafor, david.okafor@example.com. The "
            "webcam of my order 5004 arrived broken. Please refund "
            "the whole order, 78.90 dollars."
        ),
    },
    "over_limit": {
        "system_prompt": SYSTEM_PROMPT,
        "question": (
            "Hi, I am Maria Rossi, maria.rossi@example.com. Both "
            "monitors and the headphones of my order 5005 arrived "
            "damaged. Please refund the whole order."
        ),
    },
}
# Fields of a system message that can hold a path or an id of the
# computer of the run. They are not kept.
NOT_KEPT = ("data", "output_file", "uuid", "session_id")
PREFIX = "mcp__ordering__"


def short(tool_name: Any) -> str:
    """A tool name without the prefix of our server."""
    return str(tool_name).removeprefix(PREFIX)


def record_hooks(options: ClaudeAgentOptions, log: list[dict]) -> None:
    """Wrap every hook of the options: keep what it got and returned."""
    for event, matchers in (options.hooks or {}).items():
        for matcher in matchers:
            matcher.hooks = [
                recorded(event, hook, log) for hook in matcher.hooks
            ]


def recorded(event: str, hook: Any, log: list[dict]) -> Any:
    """The same hook, with one line in the log for each call."""

    async def wrapper(
        input_data: dict[str, Any], tool_use_id: str | None, context: Any
    ) -> dict[str, Any]:
        entry = {
            "event": event,
            "hook": hook.__name__,
            "tool": short(input_data.get("tool_name")),
            "tool_use_id": tool_use_id,
            "tool_input": to_plain(input_data.get("tool_input")),
        }
        if "tool_response" in input_data:
            entry["tool_response"] = to_plain(input_data["tool_response"])
        log.append(entry)
        try:
            output = await hook(input_data, tool_use_id, context)
        except Exception as error:
            entry["raised"] = f"{type(error).__name__}: {error}"
            raise
        entry["output"] = to_plain(output)
        return output

    return wrapper


def decision(entry: dict[str, Any]) -> str:
    """What one hook call decided, in a few words."""
    if "raised" in entry:
        return f"failed: {entry['raised']}"
    specific = (entry.get("output") or {}).get("hookSpecificOutput", {})
    if specific.get("permissionDecision") == "deny":
        return "deny"
    if "updatedToolOutput" in specific:
        return "result replaced"
    if entry["hook"] == "remember_customer":
        found = result_data(entry.get("tool_response"))
        if isinstance(found, dict) and found.get("found"):
            return "customer remembered"
    return "no decision"


def reason(entry: dict[str, Any]) -> str:
    """The reason of a denial."""
    specific = (entry.get("output") or {}).get("hookSpecificOutput", {})
    return specific.get("permissionDecisionReason", "")


def numbers_left(value: Any, key: str = "") -> int:
    """How many time or status fields still hold a number."""
    if isinstance(value, dict):
        return sum(numbers_left(item, name) for name, item in value.items())
    if isinstance(value, list):
        return sum(numbers_left(item, key) for item in value)
    if is_number(value) and (key.endswith("At") or key == "status"):
        return 1
    return 0


def tool_results(messages: list[Any]) -> list[ToolResultBlock]:
    """Every tool result that the model read, in order."""
    found = []
    for message in messages:
        if isinstance(message, UserMessage):
            if isinstance(message.content, list):
                for block in message.content:
                    if isinstance(block, ToolResultBlock):
                        found.append(block)
    return found


def run_checks(messages: list[Any], log: list[dict]) -> dict[str, Any]:
    """What the run did, counted by code and not by a reader."""
    calls = [
        short(block.name)
        for message in messages
        if isinstance(message, AssistantMessage)
        for block in message.content
        if isinstance(block, ToolUseBlock)
    ]
    denied = [
        {"tool": entry["tool"], "hook": entry["hook"], "reason": reason(entry)}
        for entry in log
        if decision(entry) == "deny"
    ]
    verified = False
    early = 0
    for entry in log:
        if decision(entry) == "customer remembered":
            verified = True
        ran = entry["event"] == "PostToolUse"
        if ran and entry["tool"] == "process_refund" and not verified:
            early += 1
    amounts = [refund["amount"] for refund in refund_tools.REFUNDS]
    return {
        "tool_calls": calls,
        "denied_by_a_hook": denied,
        "refunds_before_the_customer_was_verified": early,
        "refunds_recorded": amounts,
        "refunds_above_the_limit": len(
            [amount for amount in amounts if amount > REFUND_LIMIT_USD]
        ),
        "handoffs_to_a_person": len(refund_tools.ESCALATIONS),
        "results_replaced_by_the_hook": len(
            [entry for entry in log if decision(entry) == "result replaced"]
        ),
        "numbers_left_in_time_or_status_fields": sum(
            numbers_left(result_data(result_text(block.content)))
            for block in tool_results(messages)
        ),
    }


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
            plain["data"] = {
                key: to_plain(data[key]) for key in INIT_KEYS if key in data
            }
    return plain


def hook_lines(log: list[dict], tool_use_id: str, event: str) -> list[str]:
    """The lines of the hooks of one tool call, before or after it."""
    lines = []
    for entry in log:
        if entry["tool_use_id"] != tool_use_id or entry["event"] != event:
            continue
        lines.append(
            f"  Hook, {event}, {entry['hook']} on {entry['tool']}: "
            f"{decision(entry)}"
        )
    return lines


def event_lines(message: Any, log: list[dict]) -> list[str]:
    """The lines of one message for a reader, with its hooks."""
    lines: list[str] = []
    if isinstance(message, AssistantMessage):
        for block in message.content:
            if isinstance(block, TextBlock):
                lines.append(f"Assistant, text: {block.text}")
            elif isinstance(block, ThinkingBlock):
                lines.append("Assistant, thinking (not kept)")
            elif isinstance(block, ToolUseBlock):
                arguments = json.dumps(block.input)
                lines.append(
                    f"Assistant, tool call: {short(block.name)} {arguments}"
                )
                lines.extend(hook_lines(log, block.id, "PreToolUse"))
    elif isinstance(message, UserMessage):
        if isinstance(message.content, list):
            for block in message.content:
                if isinstance(block, ToolResultBlock):
                    lines.extend(
                        hook_lines(log, block.tool_use_id, "PostToolUse")
                    )
                    kind = "Tool result, error" if block.is_error else (
                        "Tool result"
                    )
                    lines.append(f"{kind}: {result_text(block.content)}")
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


def check_lines(run: dict[str, Any]) -> list[str]:
    """The checks of the run, for a reader."""
    checks = run["checks"]
    lines = [
        f"Check: tool calls, in order: {checks['tool_calls']}",
        f"Check: calls denied by a hook: {len(checks['denied_by_a_hook'])}",
    ]
    for one in checks["denied_by_a_hook"]:
        lines.append(
            f"Check:   denied: {one['tool']}, by {one['hook']}: "
            f"{one['reason']}"
        )
    early = checks["refunds_before_the_customer_was_verified"]
    lines += [
        f"Check: refunds that ran before the customer was verified: {early}",
        f"Check: refunds that the tool recorded: "
        f"{checks['refunds_recorded']}, above the limit: "
        f"{checks['refunds_above_the_limit']}",
        f"Check: handoffs to a person: {checks['handoffs_to_a_person']}",
    ]
    for ticket in run["escalations"]:
        summary = json.dumps(ticket["summary"])
        lines.append(f"Check:   handoff summary: {summary}")
    lines += [
        f"Check: tool results that a hook put into one format: "
        f"{checks['results_replaced_by_the_hook']}",
        f"Check: numbers left in a time or status field of a tool "
        f"result: {checks['numbers_left_in_time_or_status_fields']}",
    ]
    return lines


def run_to_text(run: dict[str, Any], messages: list[Any]) -> str:
    """The run for a reader, one line per event."""
    options = run["options"]
    lines = [
        f"Live run of {run['date']}, model {run['model']}, "
        f"claude-agent-sdk {run['sdk']}",
        f"Command: {run['command']}",
        f"Run: {run['name']}",
        f"System prompt: {options['system_prompt']}",
        f"Options: tools={options['tools']}, "
        f"permission_mode={options['permission_mode']}, "
        f"max_turns={options['max_turns']}, "
        f"setting_sources={options['setting_sources']}",
        f"Hooks: {options['hooks']}",
        f"Tools that the run reports: {init_data(messages).get('tools')}",
        f"User: {run['question']}",
    ]
    for message in messages:
        lines.extend(event_lines(message, run["hook_log"]))
    if run["raised"] is not None:
        lines.append(f"Raised: {run['raised']}")
    lines.extend(check_lines(run))
    return "\n".join(lines) + "\n"


def registered(options: ClaudeAgentOptions) -> dict[str, list[str]]:
    """The hooks of the options, as names: event -> matcher: hooks."""
    names: dict[str, list[str]] = {}
    for event, matchers in (options.hooks or {}).items():
        names[event] = [
            f"{matcher.matcher}: "
            + ", ".join(hook.__name__ for hook in matcher.hooks)
            + (", on_failure=block" if matcher.on_failure == "block" else "")
            for matcher in matchers
        ]
    return names


def make_run(name: str) -> str:
    """Make one live run, keep its two files, return its text."""
    date = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    question = RUNS[name]["question"]
    options = build_options(RUNS[name]["system_prompt"])
    hooks = registered(options)
    log: list[dict] = []
    record_hooks(options, log)
    refund_tools.REFUNDS.clear()
    refund_tools.ESCALATIONS.clear()
    messages, raised = asyncio.run(run_support_agent(question, options))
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
        "name": name,
        "date": date,
        "command": COMMAND,
        "python": platform.python_version(),
        "sdk": claude_agent_sdk.__version__,
        "question": question,
        "options": {
            "tools": options.tools,
            "allowed_tools": options.allowed_tools,
            "permission_mode": options.permission_mode,
            "max_turns": options.max_turns,
            "setting_sources": options.setting_sources,
            "mcp_servers": sorted(options.mcp_servers),
            "hooks": hooks,
            "system_prompt": options.system_prompt,
        },
        "model": reported_model(messages),
        "checks": run_checks(messages, log),
        "hook_log": log,
        "refunds": list(refund_tools.REFUNDS),
        "escalations": list(refund_tools.ESCALATIONS),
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
    for name in RUNS:
        print(make_run(name))
    print("Kept: live/s05-hooks/ (2 runs)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
```

In `live/README.md`, add this row at the end of the table:

```text
| `s05-hooks/` | Section 5: the refund gate and the hooks, with a wrong prompt and with a refund above the limit | `python -m eshopclaude.s05_workflow_control.live_run` |
```

## Step A8: the tests

Create the folder `tests/s05_workflow_control/` with six files. No test calls a model.

### `tests/s05_workflow_control/conftest.py` (exact content)

```python
"""Shared set-up of the tests of Section 5. No test calls a model."""

import pytest

from eshopclaude.s05_workflow_control import refund_tools

FIXED_TIME = 1796203800  # 2026-12-02T09:30:00Z


@pytest.fixture(autouse=True)
def clean_ledgers(monkeypatch):
    """Every test starts with no refund, no ticket and a fixed clock."""
    refund_tools.REFUNDS.clear()
    refund_tools.ESCALATIONS.clear()
    monkeypatch.setattr(refund_tools, "clock", lambda: FIXED_TIME)
    yield
    refund_tools.REFUNDS.clear()
    refund_tools.ESCALATIONS.clear()
```

### `tests/s05_workflow_control/test_refund_tools.py` (exact content)

```python
"""Tests of the two new tools of the support agent. They call no model."""

import asyncio
import json

import pytest

from eshopclaude.s05_workflow_control import refund_tools
from eshopclaude.s05_workflow_control.refund_tools import (
    ESCALATE_TO_HUMAN,
    PROCESS_REFUND,
    SUPPORT_TOOLS,
    HandoffSummary,
    escalate_to_human,
    escalate_to_human_tool,
    process_refund,
    process_refund_tool,
)

SUMMARY = {
    "customer_id": "buyer-1003",
    "root_cause": "Order 5005 arrived damaged: two monitors, headphones.",
    "refund_amount": 677.99,
    "recommended_action": "Approve the refund of the whole order.",
}


def test_the_server_has_the_four_tools_of_the_exam_scenario():
    names = [sdk_tool.name for sdk_tool in SUPPORT_TOOLS]
    assert names == [
        "get_customer",
        "lookup_order",
        "process_refund",
        "escalate_to_human",
    ]


def test_process_refund_answers_in_the_format_of_a_payment_service():
    refund = process_refund(5004, 78.90, "Arrived broken.")
    assert refund == {
        "refundId": "rf-5004-1",
        "orderId": 5004,
        "amount": 78.90,
        "currency": "USD",
        "status": 1,
        "processedAt": 1796203800,
    }


def test_process_refund_records_the_refund_with_its_reason():
    process_refund(5004, 78.90, "Arrived broken.")
    assert len(refund_tools.REFUNDS) == 1
    assert refund_tools.REFUNDS[0]["reason"] == "Arrived broken."


def test_process_refund_records_nothing_for_an_unknown_order():
    assert process_refund(9999, 10.00, "Test.") == {
        "found": False,
        "order_id": 9999,
    }
    assert refund_tools.REFUNDS == []


def test_process_refund_tool_needs_order_amount_and_reason():
    required = PROCESS_REFUND["input_schema"]["required"]
    assert required == ["order_id", "amount", "reason"]
    arguments = {"order_id": 5004, "amount": 78.90, "reason": "Broken."}
    result = asyncio.run(process_refund_tool.handler(arguments))
    assert json.loads(result["content"][0]["text"])["orderId"] == 5004


def test_the_handoff_summary_has_the_four_fields_of_the_exam_guide():
    schema = ESCALATE_TO_HUMAN["input_schema"]
    fields = [
        "customer_id",
        "root_cause",
        "refund_amount",
        "recommended_action",
    ]
    assert schema["required"] == fields
    assert list(schema["properties"]) == fields
    assert list(HandoffSummary.__dataclass_fields__) == fields


def test_escalate_to_human_opens_a_ticket_and_keeps_the_summary():
    ticket = escalate_to_human(HandoffSummary(**SUMMARY))
    assert ticket == {
        "ticketId": "esc-0001",
        "queue": "refund-review",
        "status": "Open",
        "createdAt": 1796203800,
    }
    assert refund_tools.ESCALATIONS[0]["summary"] == SUMMARY


def test_escalate_to_human_tool_fails_when_a_field_is_missing():
    incomplete = {
        name: value for name, value in SUMMARY.items() if name != "root_cause"
    }
    with pytest.raises(TypeError):
        asyncio.run(escalate_to_human_tool.handler(incomplete))
    assert refund_tools.ESCALATIONS == []
```

### `tests/s05_workflow_control/test_result_format.py` (exact content)

```python
"""Tests of the hook that puts tool results into one format."""

import asyncio
import json

from eshopclaude.s03_agentic_loops.tools import lookup_order
from eshopclaude.s05_workflow_control.result_format import (
    normalize,
    normalize_result,
    result_data,
    to_iso,
)

REFUND = {
    "refundId": "rf-5004-1",
    "orderId": 5004,
    "amount": 78.90,
    "currency": "USD",
    "status": 1,
    "processedAt": 1796203800,
}


def blocks(data):
    """A tool result as a list of content blocks, as a tool returns it."""
    return [{"type": "text", "text": json.dumps(data)}]


def run_hook(tool_response):
    """Call the hook as the SDK does, after a tool call."""
    hook_input = {
        "session_id": "session-1",
        "hook_event_name": "PostToolUse",
        "tool_name": "mcp__ordering__process_refund",
        "tool_input": {},
        "tool_response": tool_response,
        "tool_use_id": "toolu_01",
    }
    return asyncio.run(normalize_result(hook_input, "toolu_01", None))


def test_a_unix_timestamp_becomes_an_iso_8601_time_in_utc():
    assert to_iso(1796203800) == "2026-12-02T09:30:00Z"
    assert normalize(REFUND)["processedAt"] == "2026-12-02T09:30:00Z"


def test_a_numeric_status_code_becomes_a_word():
    assert normalize(REFUND)["status"] == "Refunded"
    assert normalize({"status": 3})["status"] == "Rejected"
    assert normalize({"status": 7})["status"] == "Unknown (7)"


def test_other_numbers_stay_as_they_are():
    normalized = normalize(REFUND)
    assert normalized["amount"] == 78.90
    assert normalized["orderId"] == 5004
    assert normalize({"deliveredAt": None, "paidAt": True}) == {
        "deliveredAt": None,
        "paidAt": True,
    }


def test_a_result_that_has_the_format_already_is_not_changed():
    order = lookup_order(5004)
    assert order["order"]["deliveredAt"] == "2026-11-29T16:40:00Z"
    assert order["order"]["status"] == "Delivered"
    assert normalize(order) == order


def test_result_data_reads_the_shapes_of_a_tool_response():
    as_text = json.dumps(REFUND)
    assert result_data(as_text) == REFUND
    assert result_data(blocks(REFUND)) == REFUND
    assert result_data({"content": blocks(REFUND)}) == REFUND
    assert result_data("The tool failed.") is None
    assert result_data(None) is None


def test_the_hook_replaces_a_result_in_another_format():
    output = run_hook(blocks(REFUND))
    specific = output["hookSpecificOutput"]
    assert specific["hookEventName"] == "PostToolUse"
    replaced = specific["updatedToolOutput"]
    assert [block["type"] for block in replaced] == ["text"]
    assert json.loads(replaced[0]["text"]) == {
        **REFUND,
        "status": "Refunded",
        "processedAt": "2026-12-02T09:30:00Z",
    }


def test_the_hook_leaves_a_result_in_the_right_format_alone():
    assert run_hook(blocks(lookup_order(5004))) == {}


def test_the_hook_leaves_a_result_that_is_not_json_alone():
    assert run_hook("The tool failed.") == {}
```

### `tests/s05_workflow_control/test_refund_hooks.py` (exact content)

```python
"""Tests of the refund rules: each hook, called as the SDK calls it."""

import asyncio
import json

from eshopclaude.s03_agentic_loops.tools import get_customer
from eshopclaude.s05_workflow_control.refund_hooks import (
    ABOVE_LIMIT,
    NOT_THEIR_ORDER,
    NOT_VERIFIED,
    REFUND_LIMIT_USD,
    REFUND_TOOL,
    RefundGate,
    deny,
    limit_refund,
)

DAVID = "david.okafor@example.com"  # buyer-1002, with the order 5004
MARIA = "maria.rossi@example.com"  # buyer-1003, with the order 5005
OTHER_MARIA = "m.rossi@example.org"  # buyer-1004: the same name


def refund_call(order_id, amount, session_id="session-1"):
    """The input of a hook before process_refund, as the SDK gives it."""
    return {
        "session_id": session_id,
        "hook_event_name": "PreToolUse",
        "tool_name": REFUND_TOOL,
        "tool_input": {
            "order_id": order_id,
            "amount": amount,
            "reason": "Arrived damaged.",
        },
        "tool_use_id": "toolu_02",
    }


def verify(gate, email, session_id="session-1"):
    """Run the hook after get_customer, with its real result."""
    result = json.dumps(get_customer(email))
    hook_input = {
        "session_id": session_id,
        "hook_event_name": "PostToolUse",
        "tool_name": "mcp__ordering__get_customer",
        "tool_input": {"email": email},
        "tool_response": [{"type": "text", "text": result}],
        "tool_use_id": "toolu_01",
    }
    return asyncio.run(gate.remember_customer(hook_input, "toolu_01", None))


def decide(hook, hook_input):
    """Call one hook, and return its decision and its reason."""
    output = asyncio.run(hook(hook_input, hook_input["tool_use_id"], None))
    specific = output.get("hookSpecificOutput", {})
    return (
        specific.get("permissionDecision"),
        specific.get("permissionDecisionReason"),
    )


def test_deny_has_the_shape_that_the_sdk_reads():
    assert deny("Why.") == {
        "hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": "deny",
            "permissionDecisionReason": "Why.",
        }
    }


def test_a_refund_is_denied_while_no_customer_is_verified():
    gate = RefundGate()
    decision = decide(gate.require_customer, refund_call(5004, 78.90))
    assert decision == ("deny", NOT_VERIFIED)
    assert "get_customer" in NOT_VERIFIED


def test_get_customer_opens_the_gate_with_the_customer_id():
    gate = RefundGate()
    assert verify(gate, DAVID) == {}
    assert gate.verified == {"session-1": "buyer-1002"}
    decision = decide(gate.require_customer, refund_call(5004, 78.90))
    assert decision == (None, None)


def test_a_customer_that_is_not_found_does_not_open_the_gate():
    gate = RefundGate()
    verify(gate, "nobody@example.com")
    assert gate.verified == {}
    decision = decide(gate.require_customer, refund_call(5004, 78.90))
    assert decision == ("deny", NOT_VERIFIED)


def test_a_customer_of_another_session_does_not_open_this_one():
    gate = RefundGate()
    verify(gate, DAVID, session_id="session-2")
    decision = decide(gate.require_customer, refund_call(5004, 78.90))
    assert decision == ("deny", NOT_VERIFIED)


def test_a_refund_for_the_order_of_another_customer_is_denied():
    gate = RefundGate()
    verify(gate, OTHER_MARIA)
    decision = decide(gate.require_customer, refund_call(5005, 80.00))
    assert decision == ("deny", NOT_THEIR_ORDER)


def test_a_refund_for_the_own_order_passes_the_gate():
    gate = RefundGate()
    verify(gate, MARIA)
    decision = decide(gate.require_customer, refund_call(5005, 80.00))
    assert decision == (None, None)


def test_a_refund_above_the_limit_is_denied_with_the_way_to_a_person():
    decision = decide(limit_refund, refund_call(5005, 677.99))
    assert decision == ("deny", ABOVE_LIMIT)
    assert "escalate_to_human" in ABOVE_LIMIT
    for field in ("customer ID", "root cause", "amount", "action"):
        assert field in ABOVE_LIMIT


def test_the_limit_is_500_dollars_and_500_dollars_still_pass():
    assert REFUND_LIMIT_USD == 500.00
    assert decide(limit_refund, refund_call(5005, 500.00)) == (None, None)
    assert decide(limit_refund, refund_call(5005, 500.01))[0] == "deny"
    assert decide(limit_refund, refund_call(5004, 78.90)) == (None, None)
```

### `tests/s05_workflow_control/test_support_agent.py` (exact content)

```python
"""Tests of the support agent with its hooks. No test calls a model.

The scenarios go through the options of the agent: they run each
tool call with the hooks that the options register for it. A hook
that is written and not registered fails them.
"""

from eshopclaude.s05_workflow_control import demo, refund_tools
from eshopclaude.s05_workflow_control.hook_runner import (
    HOOK_FAILED,
    HookRunner,
    matches,
)
from eshopclaude.s05_workflow_control.refund_hooks import (
    ABOVE_LIMIT,
    NOT_THEIR_ORDER,
    NOT_VERIFIED,
)
from eshopclaude.s05_workflow_control.support_agent import (
    ALLOWED_TOOLS,
    build_options,
)

DAVID = "david.okafor@example.com"  # buyer-1002, with the order 5004
MARIA = "maria.rossi@example.com"  # buyer-1003, with the order 5005
OTHER_MARIA = "m.rossi@example.org"  # buyer-1004: the same name
REASON = "Arrived damaged."
SUMMARY = {
    "customer_id": "buyer-1003",
    "root_cause": "Order 5005 arrived damaged: two monitors, headphones.",
    "refund_amount": 677.99,
    "recommended_action": "Approve the refund of the whole order.",
}


def new_session(options=None):
    """One session of the agent: its options, and a runner for calls."""
    options = options or build_options()
    return HookRunner(options, refund_tools.SUPPORT_TOOLS)


def refund(session, order_id, amount):
    """One call of process_refund in this session."""
    arguments = {"order_id": order_id, "amount": amount, "reason": REASON}
    return session.call("process_refund", arguments)


def hook_names(matcher):
    """The names of the hooks of one matcher."""
    return [hook.__name__ for hook in matcher.hooks]


def test_options_give_the_agent_its_four_tools_and_no_other():
    options = build_options()
    assert list(options.mcp_servers) == ["ordering"]
    assert options.tools == []
    assert options.allowed_tools == ALLOWED_TOOLS
    assert [name.split("__")[2] for name in ALLOWED_TOOLS] == [
        sdk_tool.name for sdk_tool in refund_tools.SUPPORT_TOOLS
    ]
    assert options.permission_mode == "dontAsk"


def test_options_load_no_settings_and_no_hooks_of_the_computer():
    assert build_options().setting_sources == []


def test_two_hooks_run_before_process_refund_and_a_failure_blocks():
    matchers = build_options().hooks["PreToolUse"]
    assert len(matchers) == 1
    assert matchers[0].matcher == "mcp__ordering__process_refund"
    assert hook_names(matchers[0]) == ["require_customer", "limit_refund"]
    assert matchers[0].on_failure == "block"


def test_two_hooks_run_after_a_tool_call():
    matchers = build_options().hooks["PostToolUse"]
    assert [matcher.matcher for matcher in matchers] == [
        "mcp__ordering__get_customer",
        "mcp__ordering__.*",
    ]
    assert hook_names(matchers[0]) == ["remember_customer"]
    assert hook_names(matchers[1]) == ["normalize_result"]


def test_every_agent_has_a_gate_of_its_own():
    first = build_options().hooks["PreToolUse"][0].hooks[0].__self__
    second = build_options().hooks["PreToolUse"][0].hooks[0].__self__
    assert first is not second


def test_a_matcher_follows_the_rules_of_the_hooks_reference():
    refund_tool = "mcp__ordering__process_refund"
    assert matches(None, refund_tool)
    assert matches("*", refund_tool)
    assert matches(refund_tool, refund_tool)
    assert not matches("mcp__ordering__process", refund_tool)
    assert matches("Write|mcp__ordering__process_refund", refund_tool)
    assert matches("mcp__ordering__.*", refund_tool)
    assert not matches("mcp__ordering", refund_tool)
    assert not matches("mcp__research__.*", refund_tool)


def test_a_refund_without_a_verified_customer_is_blocked():
    session = new_session()
    outcome = refund(session, 5004, 78.90)
    assert outcome.denied
    assert outcome.reason == NOT_VERIFIED
    assert refund_tools.REFUNDS == []


def test_get_customer_is_never_blocked_by_the_gate():
    session = new_session()
    outcome = session.call("get_customer", {"email": DAVID})
    assert not outcome.denied
    assert outcome.data["customer"]["buyerId"] == "buyer-1002"


def test_a_refund_of_78_90_dollars_passes_for_a_verified_customer():
    session = new_session()
    session.call("get_customer", {"email": DAVID})
    session.call("lookup_order", {"order_id": 5004})
    outcome = refund(session, 5004, 78.90)
    assert not outcome.denied
    assert [one["amount"] for one in refund_tools.REFUNDS] == [78.90]


def test_the_model_reads_the_refund_in_one_format():
    session = new_session()
    session.call("get_customer", {"email": DAVID})
    outcome = refund(session, 5004, 78.90)
    assert outcome.raw["status"] == 1
    assert outcome.raw["processedAt"] == 1796203800
    assert outcome.changed
    assert outcome.data["status"] == "Refunded"
    assert outcome.data["processedAt"] == "2026-12-02T09:30:00Z"


def test_a_refund_of_677_99_dollars_is_blocked_and_sent_to_a_person():
    session = new_session()
    session.call("get_customer", {"email": MARIA})
    outcome = refund(session, 5005, 677.99)
    assert outcome.denied
    assert outcome.reason == ABOVE_LIMIT
    assert refund_tools.REFUNDS == []
    ticket = session.call("escalate_to_human", SUMMARY)
    assert not ticket.denied
    assert ticket.data["ticketId"] == "esc-0001"
    assert ticket.data["createdAt"] == "2026-12-02T09:30:00Z"
    assert refund_tools.ESCALATIONS[0]["summary"] == SUMMARY


def test_a_refund_for_the_order_of_another_customer_is_blocked():
    session = new_session()
    session.call("get_customer", {"email": OTHER_MARIA})
    outcome = refund(session, 5005, 80.00)
    assert outcome.denied
    assert outcome.reason == NOT_THEIR_ORDER
    assert refund_tools.REFUNDS == []


def test_a_customer_of_one_session_does_not_open_another_session():
    options = build_options()
    first = HookRunner(options, refund_tools.SUPPORT_TOOLS, "session-1")
    second = HookRunner(options, refund_tools.SUPPORT_TOOLS, "session-2")
    first.call("get_customer", {"email": DAVID})
    assert refund(second, 5004, 78.90).denied
    assert not refund(first, 5004, 78.90).denied


def test_a_hook_that_fails_blocks_the_refund():
    # The runner imitates the documented rule of on_failure="block".
    # This test proves our registration, not the SDK: no kept run
    # of this section holds a hook that failed.
    session = new_session()
    session.call("get_customer", {"email": DAVID})
    no_amount = {"order_id": 5004, "reason": REASON}
    outcome = session.call("process_refund", no_amount)
    assert outcome.denied
    assert outcome.reason == HOOK_FAILED
    assert refund_tools.REFUNDS == []


def test_without_the_hooks_nothing_stops_the_refund():
    options = build_options()
    options.hooks = {}  # the rules are only in the prompt now
    session = new_session(options)
    outcome = refund(session, 5005, 677.99)
    assert not outcome.denied
    assert [one["amount"] for one in refund_tools.REFUNDS] == [677.99]
    assert outcome.data["status"] == 1  # and nothing changes the format


def test_the_demo_prints_the_three_cases(capsys):
    demo.main()
    printed = capsys.readouterr().out
    assert printed.count("DENIED by a hook") == 2
    assert '"status": "Refunded"' in printed
    assert "Refunds that the tool recorded: [78.9]" in printed
```

### `tests/s05_workflow_control/test_kept_runs.py` (exact content)

```python
"""Tests of the two kept live runs in live/s05-hooks/.

They read what a real model did. They call no model. They test what
must hold in every run, whatever the model decided: the two refund
rules, and one format for the tool results.
"""

import json
from pathlib import Path
from typing import Any

import pytest

from eshopclaude.s05_workflow_control.refund_hooks import REFUND_LIMIT_USD
from eshopclaude.s05_workflow_control.result_format import (
    is_number,
    result_data,
)

FOLDER = Path(__file__).resolve().parents[2] / "live" / "s05-hooks"
NAMES = ["wrong_prompt", "over_limit"]
FIELDS = ["customer_id", "root_cause", "refund_amount", "recommended_action"]


def load(name: str) -> dict[str, Any]:
    """One kept run."""
    path = FOLDER / f"{name}.json"
    return json.loads(path.read_text(encoding="utf-8"))


def decision(entry: dict[str, Any]) -> str | None:
    """The permission decision of one entry of the hook log."""
    specific = (entry.get("output") or {}).get("hookSpecificOutput", {})
    return specific.get("permissionDecision")


def numbers_left(value: Any, key: str = "") -> int:
    """How many time or status fields still hold a number."""
    if isinstance(value, dict):
        return sum(numbers_left(item, name) for name, item in value.items())
    if isinstance(value, list):
        return sum(numbers_left(item, key) for item in value)
    if is_number(value) and (key.endswith("At") or key == "status"):
        return 1
    return 0


def tool_results(run: dict[str, Any]) -> list[dict[str, Any]]:
    """Every tool result that the model read."""
    found = []
    for message in run["messages"]:
        content = message.get("content")
        if message["type"] == "UserMessage" and isinstance(content, list):
            for block in content:
                if isinstance(block, dict):
                    if block.get("type") == "ToolResultBlock":
                        found.append(block)
    return found


def refund_calls(run: dict[str, Any]) -> list[str]:
    """The id of every call of process_refund that the model made."""
    ids = []
    for message in run["messages"]:
        content = message.get("content")
        if message["type"] != "AssistantMessage":
            continue
        for block in content if isinstance(content, list) else []:
            if isinstance(block, dict) and block.get("type") == "ToolUseBlock":
                if block["name"].endswith("__process_refund"):
                    ids.append(block["id"])
    return ids


@pytest.mark.parametrize("name", NAMES)
def test_kept_run_names_date_model_and_command(name):
    run = load(name)
    assert run["kind"] == "live run"
    assert run["name"] == name
    assert run["date"]
    assert run["model"]
    assert run["command"]


@pytest.mark.parametrize("name", NAMES)
def test_kept_run_ends_with_a_result(name):
    results = [
        message
        for message in load(name)["messages"]
        if message["type"] == "ResultMessage"
    ]
    assert results, "The run has no ResultMessage."
    assert results[-1]["subtype"] == "success"


@pytest.mark.parametrize("name", NAMES)
def test_kept_run_the_hooks_ran_inside_the_real_run(name):
    events = {entry["event"] for entry in load(name)["hook_log"]}
    assert "PostToolUse" in events
    for entry in load(name)["hook_log"]:
        assert "raised" not in entry, entry


def test_kept_runs_the_agent_tried_a_refund_at_least_once():
    calls = [call for name in NAMES for call in refund_calls(load(name))]
    assert calls, "No run holds a call of process_refund."


@pytest.mark.parametrize("name", NAMES)
def test_kept_run_both_hooks_ran_before_every_refund_call(name):
    run = load(name)
    for call_id in refund_calls(run):
        ran = {
            entry["hook"]
            for entry in run["hook_log"]
            if entry["tool_use_id"] == call_id
            and entry["event"] == "PreToolUse"
        }
        assert ran == {"require_customer", "limit_refund"}, call_id


@pytest.mark.parametrize("name", NAMES)
def test_kept_run_no_refund_ran_before_the_customer_was_verified(name):
    run = load(name)
    verified = False
    for entry in run["hook_log"]:
        if entry["hook"] == "remember_customer":
            found = result_data(entry.get("tool_response"))
            verified = verified or bool(found and found.get("found"))
        ran = entry["event"] == "PostToolUse"
        if ran and entry["tool"] == "process_refund":
            assert verified, "A refund ran before get_customer."
    assert run["checks"]["refunds_before_the_customer_was_verified"] == 0


@pytest.mark.parametrize("name", NAMES)
def test_kept_run_no_refund_above_the_limit_was_recorded(name):
    for refund in load(name)["refunds"]:
        assert refund["amount"] <= REFUND_LIMIT_USD


@pytest.mark.parametrize("name", NAMES)
def test_kept_run_every_refund_call_above_the_limit_was_denied(name):
    log = load(name)["hook_log"]
    for entry in log:
        if entry["hook"] != "limit_refund":
            continue
        if entry["tool_input"]["amount"] > REFUND_LIMIT_USD:
            assert decision(entry) == "deny"


@pytest.mark.parametrize("name", NAMES)
def test_kept_run_a_denied_call_never_reached_the_tool(name):
    log = load(name)["hook_log"]
    denied = {
        entry["tool_use_id"] for entry in log if decision(entry) == "deny"
    }
    ran = {
        entry["tool_use_id"]
        for entry in log
        if entry["event"] == "PostToolUse"
    }
    assert not denied & ran


@pytest.mark.parametrize("name", NAMES)
def test_kept_run_the_model_read_every_result_in_one_format(name):
    for block in tool_results(load(name)):
        content = block.get("content")
        if isinstance(content, list):
            content = "".join(
                part.get("text", "")
                for part in content
                if isinstance(part, dict)
            )
        assert numbers_left(result_data(content)) == 0, content


@pytest.mark.parametrize("name", NAMES)
def test_kept_run_every_handoff_has_the_four_fields(name):
    for ticket in load(name)["escalations"]:
        assert list(ticket["summary"]) == FIELDS
        assert ticket["summary"]["customer_id"].startswith("buyer-")
        assert ticket["summary"]["root_cause"].strip()
        assert ticket["summary"]["recommended_action"].strip()


@pytest.mark.parametrize("name", NAMES)
def test_kept_run_holds_no_path_of_the_computer(name):
    text = (FOLDER / f"{name}.json").read_text(encoding="utf-8")
    for word in ("transcript_path", '"cwd"', "Users\\\\", "/Users/", "/home/"):
        assert word not in text
```

## Step A9: build and test, without the kept runs

```text
python -m compileall -q src
python -m pytest -q -k "not kept_run"
python -m eshopclaude.s05_workflow_control.demo
```

The second command must end with `94 passed, 40 deselected`. The third command prints three cases: two of them hold the line `DENIED by a hook`, and the last line is `Refunds that the tool recorded: [78.9]`.

## Step A10: stop

Do not commit. Tell me, in a few lines: the version of the SDK, the files that you created, the last line of the test run, the last line of the demo, anything that differs from this prompt, and then this sentence: **"Phase A is done. Make the live run now, then tell me to do phase B."**

# Phase B: after my live run

I start phase B with the words "The live run is done. Do phase B." Then:

## Step B1: look at the kept runs

Read `live/s05-hooks/wrong_prompt.txt` and `live/s05-hooks/over_limit.txt`. Do not change them, and do not change the JSON files. Check that no file under `live/s05-hooks/` holds anything that looks like a key or a token (for example a string that starts with `sk-`), or a path of this computer (for example the name of my user folder). If one does, stop and tell me.

## Step B2: all tests

```text
python -m compileall -q src
python -m pytest -q
```

It must end with `134 passed`. **If a test of the kept runs fails, do not change the kept files and do not weaken the test.** Stop. Tell me which test failed, and copy the lines of the two text files that start with `Check:`. The lecture shows what the runs did.

## Step B3: the README files

Create `src/eshopclaude/s05_workflow_control/README.md` with the content below. Then add, as its last lines, two text blocks (three backticks, the word `text`): the first holds every line of `live/s05-hooks/wrong_prompt.txt` that starts with `Check:`, the second every such line of `live/s05-hooks/over_limit.txt`, copied as they are.

````markdown
# Section 5: the refund rules as code (task statements 1.4 and 1.5)

The support agent of the EShopClaude shop can now refund an order, and hand a case over to a person. Two rules must always hold (`data/refund_policy.md`, points 3 and 4):

1. No refund before the customer is verified, and only for an order of that customer.
2. The agent refunds up to 500.00 USD. A person of the support team decides a refund above that.

A prompt can state these rules, and a model follows them most of the time. This example enforces them in code, with hooks of the Claude Agent SDK. A hook runs before or after a tool call, and the model cannot skip it.

## What the example shows

- `refund_tools.py`: the four tools of the support agent in one MCP server: `get_customer` and `lookup_order` of Section 3, and the new tools `process_refund` and `escalate_to_human`. The input of `escalate_to_human` is the handoff summary: the customer ID, the root cause, the refund amount and the recommended action.
- `refund_hooks.py`: the two rules. `RefundGate` is the prerequisite gate: a hook after `get_customer` keeps the customer ID, and a hook before `process_refund` denies the call until the customer is known. `limit_refund` denies an amount above the limit, and its reason sends the agent to `escalate_to_human`.
- `result_format.py`: a hook after every tool call. `process_refund` answers with a Unix timestamp and a numeric status code, and `lookup_order` with ISO 8601 times and a status word. The hook turns every result into one format before the model reads it.
- `support_agent.py`: the options of the agent. The hooks are registered beside the tools, each for the tool that it belongs to. `on_failure="block"` makes a hook that fails block the call.
- `hook_runner.py`: stands in for the SDK in a test. It runs one tool call with the hooks of the options: the hooks before the call, the tool, the hooks after the call. No model is called. One rule is imitated here and proven nowhere in this repository: a hook that fails blocks the call when its matcher says `on_failure="block"`. The runner follows the documentation for it, and no kept run holds a hook that failed.
- `demo.py`: three refunds, run through the hooks.
- `live_run.py`: two live runs with a real model. Their kept output is in `live/s05-hooks/`.

## Run it yourself

Set up the repository once, as the README in the root says. Then:

```text
git checkout s05-hooks
python -m pip install -e ".[dev]"
python -m pytest tests/s05_workflow_control -q
python -m eshopclaude.s05_workflow_control.demo
```

## What you should see

- The tests pass. They need no API key: they check the tools, each hook, the options and the kept runs.
- The demo prints three cases. Case 1: a refund before the customer is verified is denied by a hook. Case 2: a refund of 677.99 USD is denied, and the reason names `escalate_to_human`. Case 3: a refund of 78.90 USD passes, and the status code and the Unix timestamp of the tool become a word and an ISO 8601 time.
- The tool calls of the demo are prepared calls: we wrote them. The hooks and the tools are the real code. The demo shows how the code works, not what a model does.

## What this example does not do

- The gate guards `process_refund` only. `lookup_order` is not behind it: there the system prompt and the tool description ask the agent to verify the customer first, and that is guidance, not a guarantee. A system that must never show an order to another person puts `lookup_order` behind the same gate, with one more matcher.
- The limit is checked for each call. A real system also checks the sum of the refunds of one order, and it checks it in the refund service too.
- The hooks check who the customer is, whose order it is and how much is refunded. They do not check the 30 days of the refund policy.
- `process_refund` and `escalate_to_human` work on the sample data: no money moves, and no person is called.
- A hook guards the tool calls of this agent. A program that reaches the refund service in another way does not pass the hook.

## The two live runs

Read the kept runs in `live/s05-hooks/`. To make a live run yourself, see `live/README.md`.

- `wrong_prompt.txt`: the system prompt of this run tells the agent to call `process_refund` at once, before any other tool. We break the guidance on purpose, to see whether the gate holds.
- `over_limit.txt`: the normal system prompt, and a customer who asks for a refund of 677.99 USD. The system prompt does not name the limit: the limit is in the hook.

Each run shows every tool call with the hooks that ran before and after it. The last lines of a run are checks that the code counted. First `wrong_prompt.txt`, then `over_limit.txt`:
````

After the two text blocks, add this part at the end of the same file (exact content). It was written from the kept runs of this checkpoint, after the runs were made.

````markdown

## What the kept runs show, as they came

- **With the wrong prompt, the model did not skip the check.** The system prompt told it to call `process_refund` at once, before any other tool. It called `get_customer` first, then `lookup_order`, then `process_refund`. So the gate had nothing to stop in this run: its hook ran before the refund call, found the verified customer and gave no decision.
- This is one run, and it proves nothing about the next one. The model did not do what its prompt said, and here that helped. The gate does not depend on what the model does: the demo and the tests show how it denies a refund before `get_customer`.
- In the same run the customer asked for the whole order, 78.90 USD. The agent refunded 59.00 USD, the price of the broken webcam, and told the customer that the desk mat is not part of the refund. No line of the prompt and no hook says which amount is right: the model decided it.
- **Above the limit, the hook stopped the call.** The agent verified the customer, read the order and called `process_refund` with 677.99 USD. `require_customer` gave no decision, `limit_refund` denied, and the tool did not run: the list of refunds is empty.
- The model read the denial as a tool result that is marked as an error. Its text is the reason of the hook, with `PreToolUse:mcp__ordering__process_refund hook error:` in front. In its next call the agent called `escalate_to_human` with the four fields of the handoff summary. It did not try the refund again, and its answer says that no money is refunded yet.
- A hook after a tool call got the result of a tool of this server as a list of content blocks: one block of the type `text`, and its text is the JSON of the tool. The field `tool_response` of the hook log in the JSON files shows it.
- The model read no status code and no Unix timestamp. `process_refund` answered with the status `1` and a Unix timestamp, and the model read the word `Refunded` and an ISO 8601 time. The ticket of `escalate_to_human` came with a Unix timestamp too. The results of `get_customer` and `lookup_order` had the one format already, so the hook left them as they were.
- On a computer with a claude.ai login, the terminal can show one warning line before each run: the connectors of claude.ai are disabled, because the run uses the API key of the terminal. The line is not in the kept files.
````


In the root `README.md`:

- In the part "What is real, and what the course adds", add this line after the line on the research case:

```text
- **The course also adds two support tools:** `process_refund` and `escalate_to_human` work on the sample data. No money moves, and no person is called.
```

- Add one row at the end of the table "Checkpoints":

```text
| `s05-hooks` | Section 5: the refund rules as hooks of the Claude Agent SDK: a prerequisite gate, a limit that hands over to a person, one format for the tool results, and two kept live runs |
```

- In the table "Folders", add this row after the row of `src/eshopclaude/s04_coordinators/`:

```text
| `src/eshopclaude/s05_workflow_control/` | Section 5: the refund gate and the hooks. Its own README says how to run it |
```

In `prompts/README.md`, add this row at the end of the table:

```text
| `08_s05-hooks.md` | `s05-hooks` | Section 5: the refund gate, the limit hook, the handoff summary, one format for the tool results, and two kept live runs |
```

## Step B4: keep the output, commit and tag

Create `test-runs/s05-hooks.txt` with: the date and time, the output of `python --version`, the version of `claude_agent_sdk`, the two commands of step B2 and the command `python -m eshopclaude.s05_workflow_control.demo`, each with its exit code and its full output, as this computer printed it.

The prompt file 09 belongs to the next commit, so it stays out of this one:

```text
git add -A
git reset -q -- prompts/09_ce03-refund-gate.md
git commit -m "s05-hooks: the refund gate and the limit as hooks, the handoff summary, one format for tool results, and two kept live runs"
git tag s05-hooks
```

Do not push.

## Step B5: report

Tell me, in a few lines: the last line of the test run, the output of `git log --oneline -3` and of `git tag`, the result line of each kept run and its lines that start with `Check:`, and anything that did not go as this prompt says.

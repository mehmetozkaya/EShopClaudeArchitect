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

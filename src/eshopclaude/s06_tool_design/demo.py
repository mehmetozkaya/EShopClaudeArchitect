"""Four kinds of failure, and one empty result. No model is called.

Start it with: python -m eshopclaude.s06_tool_design.demo
The tool calls are prepared calls: we wrote them. The tools are the
real code of this section. Their handlers are called directly, so no
hook runs here, and the SDK does not check an input against the
schema here. The hooks are the topic of Section 5.
"""

import asyncio
import json
import textwrap
from typing import Any

from eshopclaude.s05_workflow_control import refund_tools
from eshopclaude.s06_tool_design import support_tools
from eshopclaude.s06_tool_design.ordering_service import (
    WRITE_REFUNDS,
    service,
)
from eshopclaude.s06_tool_design.tool_errors import (
    is_error,
    result_json,
    uniform_error,
)

DEMO_TIME = 1796722200  # a fixed clock: 2026-12-08T09:30:00Z
TOOLS = {tool.name: tool for tool in support_tools.SUPPORT_TOOLS}
WEBCAM = "The webcam arrived broken."
MOUSE = "The mouse arrived broken."


def call(name: str, tool_input: dict[str, Any]) -> dict[str, Any]:
    """One prepared tool call, straight to the handler of the tool."""
    return asyncio.run(TOOLS[name].handler(dict(tool_input)))


def show(name: str, tool_input: dict[str, Any]) -> None:
    """Print one call and what the agent would read."""
    print(f"  call: {name} {json.dumps(tool_input)}")
    result = call(name, tool_input)
    data = result_json(result)
    if not is_error(result):
        text = textwrap.shorten(json.dumps(data), width=150)
        print(f"  result, no error: {text}")
        return
    print(
        f"  ERROR  errorCategory: {data['errorCategory']}, "
        f"isRetryable: {json.dumps(data['isRetryable'])}"
    )
    for line in textwrap.wrap(data["message"], width=66):
        print(f"    {line}")
    if "customerMessage" in data:
        print("    For the customer:")
        for line in textwrap.wrap(data["customerMessage"], width=64):
            print(f"      {line}")


def main() -> None:
    """Run the five cases, each on a service that answers at first."""
    refund_tools.clock = lambda: DEMO_TIME
    refund_tools.REFUNDS.clear()
    print("Prepared tool calls. No model is called, and no hook runs.")

    print()
    print("Case 1, transient: the order service times out once")
    service.reset()
    service.time_out("lookup_order", times=1)
    show("lookup_order", {"order_id": 5004})
    print("  the same call again:")
    show("lookup_order", {"order_id": 5004})

    print()
    print("Case 2, validation: the email address is not complete")
    service.reset()
    show("get_customer", {"email": "david.okafor@example"})

    print()
    print("Case 3, business: the order is not delivered yet")
    service.reset()
    refund = {"order_id": 5008, "amount": 24.99, "reason": MOUSE}
    show("process_refund", refund)

    print()
    print("Case 4, permission: this account may not refund")
    service.reset()
    service.granted.discard(WRITE_REFUNDS)
    refund = {"order_id": 5004, "amount": 59.00, "reason": WEBCAM}
    show("process_refund", refund)

    print()
    print("Case 5, not an error: a customer without orders")
    service.reset()
    show("get_customer", {"email": "lena.novak@example.com"})

    print()
    print("For comparison, the anti-pattern: one text for every failure")
    print(f"  {result_json(uniform_error())}")
    amounts = [refund["amount"] for refund in refund_tools.REFUNDS]
    print()
    print(f"Refunds that the tool recorded: {amounts}")


if __name__ == "__main__":
    main()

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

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

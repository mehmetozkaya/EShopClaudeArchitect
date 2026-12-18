"""The four tools of the support agent: descriptions and errors.

Section 5 gave the agent its four tools and its hooks. This section
designs the interface of each tool. A full description says what the
tool does, when to use it, what it takes and returns, and when to use
the other tool. And a failure comes back as a structured error.
"""

import re
from datetime import date
from typing import Any

from claude_agent_sdk import create_sdk_mcp_server, tool

from eshopclaude import shop_data
from eshopclaude.s03_agentic_loops import tools as section3
from eshopclaude.s03_agentic_loops.sdk_tools import SERVER_NAME
from eshopclaude.s05_workflow_control import refund_tools
from eshopclaude.s05_workflow_control.result_format import is_number
from eshopclaude.s06_tool_design.ordering_service import (
    MAX_ATTEMPTS,
    READ_CUSTOMERS,
    READ_ORDERS,
    WRITE_REFUNDS,
    WRITE_TICKETS,
    PermissionMissing,
    ServiceTimeout,
    service,
)
from eshopclaude.s06_tool_design.tool_errors import (
    BUSINESS,
    PERMISSION,
    TRANSIENT,
    VALIDATION,
    text_result,
    tool_error,
)

REFUND_DAYS = 30  # point 1 of data/refund_policy.md
EMAIL = re.compile(r"[^@\s]+@[^@\s]+\.[^@\s]+")
SUMMARY_FIELDS = (
    "customer_id",
    "root_cause",
    "refund_amount",
    "recommended_action",
)

# The short versions, for comparison. No server registers them. With
# these, "find my order" fits two tools, and nothing says what a tool
# takes, what it returns, or when to use the other one.
ONE_LINE = {
    "get_customer": "Finds customer data.",
    "lookup_order": "Finds order data.",
    "process_refund": "Processes a refund.",
    "escalate_to_human": "Escalates the case.",
}

DESCRIPTIONS = {
    "get_customer": (
        "Verify who the customer is: look up one customer of the "
        "EShopClaude shop by email address. Use it first in every "
        "support conversation, before any other tool. Input: the "
        "email address as the customer wrote it, for example "
        "anna.keller@example.com. A name is not enough, because two "
        "customers can have the same name. It returns found=true "
        "with the customer (buyerId, name, email) and orderIds, the "
        "numbers of all orders of this customer. orderIds can be an "
        "empty list: then this customer has no orders, and that is "
        "not an error. It returns found=false when no customer has "
        "this email: ask the customer to check the address. It does "
        "not return the items, the status or the total of an order: "
        "use lookup_order with one order number for that."
    ),
    "lookup_order": (
        "Read one order of the EShopClaude shop by its order number. "
        "Use it after get_customer, when the customer asks about the "
        "status, the delivery, the items or the total of one order, "
        "and before any refund. Input: the order number as a whole "
        "number, for example 5004, without # in front. If the "
        "customer gives no number, take it from orderIds of "
        "get_customer, or ask. It returns found=true with the order: "
        "buyerId, status (Processing, Shipped or Delivered), "
        "createdAt, shippedAt, deliveredAt, lines and total in US "
        "dollars. It returns found=false when no order has this "
        "number. It does not find a customer, and it takes no email: "
        "use get_customer for that. Share details of an order only "
        "when its buyerId is the buyerId of the verified customer."
    ),
    "process_refund": (
        "Refund money to the customer for one delivered order of the "
        "EShopClaude shop. Use it only after get_customer and "
        "lookup_order, when the verified customer asks for money "
        "back for an order of their own. Input: the order number as "
        "a whole number, for example 5004; the amount in US dollars "
        "as a number, for example 59.00, at most the total of the "
        "order; and the reason in a few words. It returns the refund "
        "with refundId, status and processedAt, or found=false when "
        "no order has this number. It does not cancel an order, and "
        "it does not ask a person: when a person must decide, use "
        "escalate_to_human. The tool checks the refund policy of the "
        "shop itself. When the policy says no, it returns a business "
        "error: do not call it again for this order, and give the "
        "customer the customerMessage of the error."
    ),
    "escalate_to_human": (
        "Hand the case over to a person of the support team: it "
        "opens one ticket. Use it when a refund is denied because a "
        "person must decide it, when the customer asks for a person, "
        "or when you cannot solve the case with the other tools. Do "
        "not use it for a question that lookup_order can answer. The "
        "person does not see this conversation: the four fields of "
        "the handoff summary are all that they get, and each one is "
        "required. Input: customer_id, the buyerId of the verified "
        "customer, for example buyer-1002; root_cause, what happened "
        "and why, with the order number; refund_amount in US "
        "dollars, 0 when the case is not about money; "
        "recommended_action, what the person should do next. It "
        "returns the ticket with ticketId, queue, status and "
        "createdAt."
    ),
}

ORDER_ID = {
    "type": "integer",
    "description": (
        "The order number as a whole number, for example 5004. "
        "No # in front, and no quotes."
    ),
}
SCHEMAS = {
    "get_customer": {
        "type": "object",
        "properties": {
            "email": {
                "type": "string",
                "description": (
                    "The email address of the customer, for example "
                    "anna.keller@example.com."
                ),
            },
        },
        "required": ["email"],
    },
    "lookup_order": {
        "type": "object",
        "properties": {"order_id": ORDER_ID},
        "required": ["order_id"],
    },
    "process_refund": {
        "type": "object",
        "properties": {
            "order_id": ORDER_ID,
            "amount": {
                "type": "number",
                "description": (
                    "The amount to refund in US dollars, for example "
                    "59.00. Above 0, and at most the total of the "
                    "order."
                ),
            },
            "reason": {
                "type": "string",
                "description": (
                    "Why the customer gets the money back, in a few "
                    "words, for example: the webcam arrived broken."
                ),
            },
        },
        "required": ["order_id", "amount", "reason"],
    },
    "escalate_to_human": refund_tools.ESCALATE_TO_HUMAN["input_schema"],
}


class InvalidInput(Exception):
    """The input of a tool call is not valid. The text says the fix."""


class PolicyViolation(Exception):
    """The refund policy of the shop says no."""

    def __init__(self, point: int, message: str, for_customer: str) -> None:
        super().__init__(message)
        self.point = point  # the point of data/refund_policy.md
        self.message = message
        self.for_customer = for_customer


def order_number(args: dict[str, Any]) -> int:
    """The order number of a call, or InvalidInput."""
    order_id = args.get("order_id")
    if not isinstance(order_id, int) or isinstance(order_id, bool):
        raise InvalidInput(
            "order_id must be the order number as a whole number, for "
            "example 5004, without # and without quotes. Correct the "
            "input and call the tool again."
        )
    if order_id <= 0:
        raise InvalidInput(
            "order_id must be above 0, for example 5004. Correct the "
            "input and call the tool again."
        )
    return order_id


def order_ids(buyer_id: str) -> list[int]:
    """The numbers of all orders of one customer. It can be empty."""
    return [
        order["id"]
        for order in shop_data.load_orders()
        if order["buyerId"] == buyer_id
    ]


def get_customer(args: dict[str, Any]) -> dict[str, Any]:
    """Find one customer by email, with the numbers of their orders."""
    email = args.get("email")
    if not isinstance(email, str) or not EMAIL.fullmatch(email.strip()):
        raise InvalidInput(
            "email must be one email address, for example "
            "anna.keller@example.com. If you do not have it, ask the "
            "customer for it. Then call the tool again."
        )
    service.reach("get_customer", READ_CUSTOMERS, args)
    found = section3.get_customer(email.strip())
    if found["found"]:
        # An empty list is a valid answer: a customer with no orders.
        found["orderIds"] = order_ids(found["customer"]["buyerId"])
    return found


def lookup_order(args: dict[str, Any]) -> dict[str, Any]:
    """Find one order by its order number."""
    order_id = order_number(args)
    service.reach("lookup_order", READ_ORDERS, args)
    return section3.lookup_order(order_id)


def check_refund_policy(order: dict[str, Any]) -> None:
    """Points 1 and 2 of the refund policy, or PolicyViolation."""
    number = order["id"]
    if order["status"] != "Delivered":
        raise PolicyViolation(
            2,
            f"Order {number} is not delivered yet: its status is "
            f"{order['status']}. The refund policy, point 2, allows "
            "no refund before the delivery. Do not call "
            "process_refund again for this order.",
            "We can refund an order only after it is delivered. "
            f"Order {number} is not delivered yet.",
        )
    delivered = date.fromisoformat(order["deliveredAt"][:10])
    days = (service.today - delivered).days
    if days > REFUND_DAYS:
        raise PolicyViolation(
            1,
            f"Order {number} was delivered {days} days ago. The "
            f"refund policy, point 1, allows a refund within "
            f"{REFUND_DAYS} days after the delivery. Do not call "
            "process_refund again for this order.",
            f"We can refund an order within {REFUND_DAYS} days after "
            f"its delivery. Order {number} was delivered {days} days "
            "ago.",
        )


def process_refund(args: dict[str, Any]) -> dict[str, Any]:
    """Refund one order, when the input and the policy allow it."""
    order_id = order_number(args)
    amount = args.get("amount")
    if not is_number(amount) or amount <= 0:
        raise InvalidInput(
            "amount must be a number above 0, in US dollars, for "
            "example 59.00. Correct the input and call the tool again."
        )
    reason = args.get("reason")
    if not isinstance(reason, str) or not reason.strip():
        raise InvalidInput(
            "reason must say in a few words why the customer gets "
            "the money back. Add it and call the tool again."
        )
    service.reach("process_refund", WRITE_REFUNDS, args)
    found = section3.lookup_order(order_id)
    if not found["found"]:
        return found
    total = found["order"]["total"]
    if amount > total:
        raise InvalidInput(
            f"amount is more than the total of order {order_id}, "
            f"which is {total:.2f} USD. Use an amount up to the "
            "total and call the tool again."
        )
    check_refund_policy(found["order"])
    return refund_tools.process_refund(order_id, amount, reason)


def escalate_to_human(args: dict[str, Any]) -> dict[str, Any]:
    """Open one ticket for a person, with a complete handoff summary."""
    missing = [
        name
        for name in SUMMARY_FIELDS
        if args.get(name) is None or args.get(name) == ""
    ]
    if missing:
        raise InvalidInput(
            "The handoff summary is not complete. Missing: "
            f"{', '.join(missing)}. The person sees only these four "
            "fields. Add what is missing and call the tool again."
        )
    if not is_number(args["refund_amount"]) or args["refund_amount"] < 0:
        raise InvalidInput(
            "refund_amount must be a number in US dollars, 0 or "
            "more. Use 0 when the case is not about money."
        )
    service.reach("escalate_to_human", WRITE_TICKETS, args)
    summary = refund_tools.HandoffSummary(
        **{name: args[name] for name in SUMMARY_FIELDS}
    )
    return refund_tools.escalate_to_human(summary)


def answer(work: Any, args: dict[str, Any]) -> dict[str, Any]:
    """Run one tool. Each kind of failure gets its own error result."""
    try:
        return text_result(work(args))
    except ServiceTimeout as error:
        again = error.attempt < MAX_ATTEMPTS
        step = (
            f"Call {error.tool} again with the same input."
            if again
            else f"Do not call {error.tool} again now. Tell the "
            "customer that our system does not answer at the moment, "
            "and that they can try again later."
        )
        return tool_error(
            TRANSIENT,
            f"The service behind {error.tool} did not answer in time. "
            f"This was attempt {error.attempt} of this call, and "
            f"{MAX_ATTEMPTS} attempts are allowed. {step}",
            retryable=again,
            attempt=error.attempt,
            maxAttempts=MAX_ATTEMPTS,
        )
    except InvalidInput as error:
        return tool_error(VALIDATION, str(error))
    except PolicyViolation as error:
        return tool_error(
            BUSINESS,
            error.message,
            customer_message=error.for_customer,
            policyPoint=error.point,
        )
    except PermissionMissing as error:
        hand_over = (
            ""
            if error.tool == "escalate_to_human"
            else " If the customer needs it, hand the case over with "
            "escalate_to_human."
        )
        return tool_error(
            PERMISSION,
            f"The account of this agent may not use {error.tool}: it "
            f"has no permission {error.permission}. Do not call "
            f"{error.tool} again.{hand_over}",
            missingPermission=error.permission,
        )


@tool(
    "get_customer",
    DESCRIPTIONS["get_customer"],
    SCHEMAS["get_customer"],
)
async def get_customer_tool(args: dict[str, Any]) -> dict[str, Any]:
    """Verify one customer by email."""
    return answer(get_customer, args)


@tool(
    "lookup_order",
    DESCRIPTIONS["lookup_order"],
    SCHEMAS["lookup_order"],
)
async def lookup_order_tool(args: dict[str, Any]) -> dict[str, Any]:
    """Read one order by its order number."""
    return answer(lookup_order, args)


@tool(
    "process_refund",
    DESCRIPTIONS["process_refund"],
    SCHEMAS["process_refund"],
)
async def process_refund_tool(args: dict[str, Any]) -> dict[str, Any]:
    """Refund one delivered order."""
    return answer(process_refund, args)


@tool(
    "escalate_to_human",
    DESCRIPTIONS["escalate_to_human"],
    SCHEMAS["escalate_to_human"],
)
async def escalate_to_human_tool(args: dict[str, Any]) -> dict[str, Any]:
    """Hand the case over to a person."""
    return answer(escalate_to_human, args)


SUPPORT_TOOLS = [
    get_customer_tool,
    lookup_order_tool,
    process_refund_tool,
    escalate_to_human_tool,
]
support_server = create_sdk_mcp_server(
    name=SERVER_NAME,
    version="2.0.0",
    tools=SUPPORT_TOOLS,
)

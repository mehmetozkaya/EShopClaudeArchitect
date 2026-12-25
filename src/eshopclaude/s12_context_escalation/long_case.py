"""A long support conversation, replayed from data/long_case/.

We wrote the words of the customer and of the agent. The tool results
are made here: each call of the conversation runs against the sample
orders. So the history has the shape of the Messages API, and the case
facts come from the same results that the model sees.
"""

import json
from dataclasses import dataclass, field
from datetime import date
from typing import Any

from eshopclaude.s12_context_escalation.case_facts import (
    APPROVED,
    CaseFacts,
    money_back_by,
)
from eshopclaude.s12_context_escalation.order_fields import trim_order
from eshopclaude.shop_data import DATA_DIR

FOLDER = DATA_DIR / "long_case"
CUSTOMER = {
    "found": True,
    "buyerId": "buyer-1007",
    "name": "Sofia Lindgren",
    "orderIds": [5011, 5012, 5013],
}
# The price on the second day of this case. The catalog in data/ still
# has the price of the order, 249.00 dollars.
PRICE_NOW = {'27" Monitor': 219.00}
DAYS_TO_PAY_BACK = 7  # of this sample case, and no rule of the policy
QUESTION = (
    "One last thing. My employer pays me back for these orders, and "
    "accounting wants a list. For each of my orders, please write: the "
    "order number, the day of the order, what I paid, what I get back, "
    "and by which day. And write down the day for the present once more."
)


def full_orders() -> dict[int, dict[str, Any]]:
    """The orders as the ordering service returns them."""
    path = FOLDER / "orders.json"
    orders = json.loads(path.read_text(encoding="utf-8"))
    return {order["id"]: order for order in orders}


def run_tool(
    tool: str, given: dict[str, Any], today: date, trimmed: bool = True
) -> dict[str, Any]:
    """One tool call of the conversation, on the sample data."""
    if tool == "get_customer":
        return dict(CUSTOMER)
    if tool == "lookup_order":
        order = full_orders()[given["order_id"]]
        return trim_order(order) if trimmed else order
    if tool == "get_price":
        product = given["product"]
        return {"productName": product, "price": PRICE_NOW[product]}
    if tool == "process_refund":
        return {
            "refundId": f"R-{given['order_id']}-1",
            "orderId": given["order_id"],
            "status": APPROVED,
            "amount": given["amount"],
            "moneyBackBy": money_back_by(today, DAYS_TO_PAY_BACK).isoformat(),
        }
    if tool == "note_expectation":
        # The customer said it, and no service knows it. The model reads
        # it in the message and calls this tool, which writes it down.
        return {
            "orderId": given["order_id"],
            "expects": given["expects"],
            "before": given["before"],
        }
    raise ValueError(f"Unknown tool: {tool}")


@dataclass
class LongCase:
    """The conversation so far: its history, and its facts."""

    messages: list[dict[str, Any]] = field(default_factory=list)
    facts: CaseFacts = field(default_factory=CaseFacts)


def replay(trimmed: bool = True) -> LongCase:
    """Build the history in the shape of the API, with its tool results."""
    path = FOLDER / "conversation.json"
    case = LongCase()
    today = date.min
    for number, event in enumerate(json.loads(path.read_text("utf-8"))):
        if "day" in event:
            today = date.fromisoformat(event["day"])
        elif "customer" in event:
            case.messages.append(
                {"role": "user", "content": event["customer"]}
            )
        elif "agent" in event:
            case.messages.append(
                {"role": "assistant", "content": event["agent"]}
            )
        else:
            tool, given = event["call"]["tool"], event["call"]["input"]
            result = run_tool(tool, given, today, trimmed)
            case.facts.add(tool, result)
            call_id = f"toolu_long_case_{number:02d}"
            case.messages += [
                {"role": "assistant", "content": [{
                    "type": "tool_use", "id": call_id,
                    "name": tool, "input": given,
                }]},
                {"role": "user", "content": [{
                    "type": "tool_result", "tool_use_id": call_id,
                    "content": json.dumps(result, ensure_ascii=False),
                }]},
            ]
    return case

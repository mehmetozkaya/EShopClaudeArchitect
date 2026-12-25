"""The case facts: exact values, outside the summary.

A summary is written by a model, again and again, and each time it can
lose a number or a date. So our code keeps these values itself. It
takes them from the tool results, and no summary rewrites them. There
is one entry for each order, so the facts of one issue never mix with
those of another.

One line has another source: what the customer expects. No service
knows it. The model reads it in the message, and gives it to the tool
note_expectation one time.
"""

from datetime import date, datetime
from typing import Any

APPROVED = "Approved"


def day(value: str) -> str:
    """2026-12-07, with or without a time, as 7 December 2026."""
    found = datetime.fromisoformat(value.replace("Z", "+00:00"))
    return f"{found.day} {found:%B} {found.year}"


def money(amount: float) -> str:
    """An amount with two digits, as the refund policy counts it."""
    return f"{amount:.2f} dollars"


class CaseFacts:
    """What must stay exact for the whole conversation."""

    def __init__(self) -> None:
        self.customer = ""
        self.orders: dict[int, dict[str, Any]] = {}
        self.refunds: dict[int, dict[str, dict[str, Any]]] = {}
        self.expectations: dict[int, dict[str, Any]] = {}

    def add(self, tool: str, result: dict[str, Any]) -> None:
        """Take the facts from one tool result. Other tools add none."""
        if tool == "get_customer" and result["found"]:
            self.customer = f"{result['name']}, {result['buyerId']}"
        elif tool == "lookup_order":
            # the newest lookup counts: a status can change
            self.orders[result["id"]] = result
        elif tool == "process_refund" and result["status"] == APPROVED:
            booked = self.refunds.setdefault(result["orderId"], {})
            booked[result["refundId"]] = result
        elif tool == "note_expectation":
            self.expectations[result["orderId"]] = result

    def order_lines(self, order_id: int) -> list[str]:
        """The entry of one order."""
        lines = [f"## Order {order_id}"]
        order = self.orders.get(order_id)
        if order:
            lines.append(f"- ordered: {day(order['createdAt'])}")
            # the total of the service: it knows a discount, and we do not
            what = ", ".join(
                f"{one['quantity']} x {one['productName']}"
                for one in order["lines"]
            )
            lines.append(f"- paid: {money(order['total'])} for {what}")
            lines.append(f"- status: {order['status']}")
            if order["deliveredAt"]:
                lines.append(f"- delivered: {day(order['deliveredAt'])}")
        for refund in self.refunds.get(order_id, {}).values():
            lines.append(
                f"- refund {refund['refundId']}: {money(refund['amount'])}, "
                f"back by {day(refund['moneyBackBy'])}"
            )
        if order_id in self.expectations:
            wish = self.expectations[order_id]
            lines.append(
                f"- the customer expects: {wish['expects']} "
                f"before {day(wish['before'])}"
            )
        return lines

    def to_text(self) -> str:
        """The block, as it stands in every request."""
        customer = self.customer or "not verified"
        lines = ["# Case facts", f"Customer: {customer}"]
        numbers = {*self.orders, *self.refunds, *self.expectations}
        for order_id in sorted(numbers):
            lines += ["", *self.order_lines(order_id)]
        return "\n".join(lines)


def money_back_by(booked: date, days: int) -> date:
    """The day until which a refund is back on the card."""
    return date.fromordinal(booked.toordinal() + days)

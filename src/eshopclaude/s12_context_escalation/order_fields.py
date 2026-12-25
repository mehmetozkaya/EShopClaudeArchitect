"""Trim an order before it enters the context.

The ordering service returns everything that it knows about an order:
addresses, the payment, the parcel, the marketing campaign. A refund
question needs six fields. What we leave out here, no later request
carries along, and no address of a customer stands in the context.
"""

from typing import Any

RETURN_FIELDS = (
    "id", "status", "createdAt", "deliveredAt", "total", "lines"
)
LINE_FIELDS = ("productName", "unitPrice", "quantity")


def trim_order(order: dict[str, Any]) -> dict[str, Any]:
    """The six fields that a question about a refund needs."""
    trimmed = {field: order[field] for field in RETURN_FIELDS}
    trimmed["lines"] = [
        {field: line[field] for field in LINE_FIELDS}
        for line in order["lines"]
    ]
    return trimmed


def count_values(data: Any) -> int:
    """How many single values a record holds, also in its inner parts."""
    if isinstance(data, dict):
        return sum(count_values(value) for value in data.values())
    if isinstance(data, list):
        return sum(count_values(value) for value in data)
    return 1

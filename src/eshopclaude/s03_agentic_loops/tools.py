"""The two tools of the support agent, and the code that runs them."""

import json
from typing import Any

from eshopclaude import shop_data

TOOLS = [
    {
        "name": "get_customer",
        "description": (
            "Look up one customer of the EShopClaude shop by email "
            "address. Use it first in every support conversation, to "
            "verify who the customer is, before any order is looked "
            "up. It returns the buyerId, the name and the email of "
            "the customer, or found=false when no customer has this "
            "email. It does not return orders: use lookup_order."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "email": {
                    "type": "string",
                    "description": "The email address of the customer.",
                },
            },
            "required": ["email"],
        },
    },
    {
        "name": "lookup_order",
        "description": (
            "Look up one order of the EShopClaude shop by its order "
            "number. Use it after get_customer, when the customer "
            "asks about the status, the items or the total of an "
            "order. It returns the order with its buyerId, status "
            "(Processing, Shipped or Delivered), dates, lines and "
            "total, or found=false when no order has this number. "
            "Check that the buyerId of the order is the buyerId of "
            "the verified customer before you share any detail."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "order_id": {
                    "type": "integer",
                    "description": "The order number, for example 5001.",
                },
            },
            "required": ["order_id"],
        },
    },
]


def get_customer(email: str) -> dict[str, Any]:
    """Find one customer by email, without regard to case."""
    for customer in shop_data.load_customers():
        if customer["email"].lower() == email.lower():
            return {"found": True, "customer": customer}
    return {"found": False, "email": email}


def lookup_order(order_id: int) -> dict[str, Any]:
    """Find one order by its order number."""
    for order in shop_data.load_orders():
        if order["id"] == order_id:
            return {"found": True, "order": order}
    return {"found": False, "order_id": order_id}


def run_tool(name: str, tool_input: dict[str, Any]) -> str:
    """Run the tool with this name and return its result as JSON."""
    if name == "get_customer":
        result = get_customer(tool_input["email"])
    elif name == "lookup_order":
        result = lookup_order(tool_input["order_id"])
    else:
        raise ValueError(f"Unknown tool: {name}")
    return json.dumps(result)

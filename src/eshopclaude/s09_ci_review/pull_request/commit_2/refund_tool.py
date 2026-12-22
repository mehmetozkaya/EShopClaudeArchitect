"""A tool of the Ordering agent: refund an order."""

import logging

DESCRIPTION = "Refunds an order, up to the amount that was paid."
log = logging.getLogger("ordering.refunds")


def refund(order: dict, amount: float) -> dict:
    """Refund an amount of a delivered order to the customer."""
    if order["status"] != "delivered":
        return {"error": "refund failed"}
    if order.get("refunded", 0.0) + amount > order["paid"]:
        return {"error": "refund failed"}
    order["refunded"] = round(order.get("refunded", 0.0) + amount, 2)
    log.info(
        "refund of %.2f for order %s to %s",
        amount,
        order["id"],
        order["customerEmail"],
    )
    return {"orderId": order["id"], "refunded": order["refunded"]}

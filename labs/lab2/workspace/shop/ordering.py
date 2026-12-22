"""Ordering: an order from a basket, with its shipping."""

from shop.money_v1 import from_cents, to_cents


def order_total(basket_total: float, shipping: float) -> float:
    """What the customer pays for an order."""
    return from_cents(to_cents(basket_total) + to_cents(shipping))

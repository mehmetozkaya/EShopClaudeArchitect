"""Shipping: the cost of sending an order."""

from shop.money_v1 import from_cents, to_cents

FREE_FROM = 50.00
FLAT_RATE = 4.90


def shipping_cost(basket_total: float) -> float:
    """Free from 50.00, else a flat rate."""
    if to_cents(basket_total) >= to_cents(FREE_FROM):
        return from_cents(0)
    return from_cents(to_cents(FLAT_RATE))

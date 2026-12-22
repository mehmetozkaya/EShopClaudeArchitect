"""Refunds: what is left to refund on an order."""

from shop.money_v1 import from_cents, to_cents


def refundable(paid: float, refunded: float) -> float:
    """The amount that can still be refunded, never below zero."""
    return from_cents(max(to_cents(paid) - to_cents(refunded), 0))

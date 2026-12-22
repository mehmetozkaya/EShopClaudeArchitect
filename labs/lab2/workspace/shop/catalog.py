"""The catalog: the products and their prices."""

from shop.money_v1 import from_cents, to_cents


def discounted_price(price: float, percent: int) -> float:
    """The price after a discount of a whole percent."""
    cents = to_cents(price)
    return from_cents(cents - cents * percent // 100)

"""The basket: the lines that a customer wants to buy."""

from shop.money_v1 import from_cents, to_cents


def basket_total(lines: list[dict]) -> float:
    """The total of the basket: price times quantity of each line."""
    cents = sum(to_cents(line["price"]) * line["quantity"] for line in lines)
    return from_cents(cents)

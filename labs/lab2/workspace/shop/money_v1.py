"""The old money helper of the shop. The team moves to shop.money."""


def to_cents(amount: float) -> int:
    """An amount in the currency, as whole cents."""
    return int(round(amount * 100))


def from_cents(cents: int) -> float:
    """Whole cents, as an amount in the currency."""
    return cents / 100

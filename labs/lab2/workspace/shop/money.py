"""The new money type of the shop: an amount is whole cents."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Money:
    """An amount of money, kept as whole cents."""

    cents: int

    @classmethod
    def from_amount(cls, amount: float) -> "Money":
        """Money from an amount in the currency, such as 19.99."""
        return cls(int(round(amount * 100)))

    @property
    def amount(self) -> float:
        """The amount in the currency."""
        return self.cents / 100

    def __add__(self, other: "Money") -> "Money":
        return Money(self.cents + other.cents)

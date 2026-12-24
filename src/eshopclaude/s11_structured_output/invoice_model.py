"""What a schema cannot check: the values of a record, with Pydantic.

Each check belongs to one field, so each error names its field. Pydantic
collects all errors of a record, and does not stop at the first one.
"""

import re
from datetime import date
from decimal import ROUND_HALF_UP, Decimal
from typing import Any, Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    ValidationError,
    ValidationInfo,
    field_validator,
)


HALF_A_CENT = Decimal("0.005")


def money(value: Decimal) -> Decimal:
    """An amount with two places, so that 41 and 41.0 are the same."""
    return value.quantize(Decimal("0.01"), ROUND_HALF_UP)


class InvoiceLine(BaseModel):
    """One line of a document."""

    model_config = ConfigDict(extra="forbid")

    description: str
    quantity: Decimal | None
    quantity_words: str | None
    unit_price: Decimal | None
    amount: Decimal

    @field_validator("amount")
    @classmethod
    def fits_quantity_and_price(
        cls, amount: Decimal, info: ValidationInfo
    ) -> Decimal:
        """Quantity times price is the amount, rounded up or down."""
        quantity = info.data.get("quantity")
        price = info.data.get("unit_price")
        if quantity is None or price is None:
            return amount
        if abs(quantity * price - amount) > HALF_A_CENT:
            raise ValueError(
                f"{quantity} x {price} is {money(quantity * price)}, "
                f"and the amount is {money(amount)}"
            )
        return amount


class Invoice(BaseModel):
    """One record. A check can use the fields that stand above it."""

    model_config = ConfigDict(extra="forbid")

    document_kind: Literal["invoice", "credit_note", "other", "unclear"]
    document_kind_detail: str | None
    supplier_name: str
    supplier_number: str | None
    invoice_number: str
    order_number: str | None
    invoice_date: date
    due_date: date | None
    currency: str
    lines: list[InvoiceLine]
    conflict_detected: bool
    conflict_note: str | None
    calculated_total: Decimal
    stated_total: Decimal

    @field_validator("supplier_number", "order_number")
    @classmethod
    def is_a_number_of_our_shop(
        cls, value: str | None, info: ValidationInfo
    ) -> str | None:
        """A number of the supplier in the wrong field is found here."""
        start = {"supplier_number": "S-", "order_number": "PO-"}
        form = start[info.field_name]
        if value is not None and not re.fullmatch(form + r"\d{4}", value):
            raise ValueError(
                f"{value} is not a number of our shop: ours are "
                f"{form} and four digits"
            )
        return value

    @field_validator("due_date")
    @classmethod
    def is_not_before_the_invoice(
        cls, due: date | None, info: ValidationInfo
    ) -> date | None:
        """Nobody has to pay before the invoice is written."""
        written = info.data.get("invoice_date")
        if due and written and due < written:
            raise ValueError(f"{due} is before the invoice_date {written}")
        return due

    @field_validator("calculated_total")
    @classmethod
    def is_the_sum_of_the_lines(
        cls, total: Decimal, info: ValidationInfo
    ) -> Decimal:
        """A program adds up better than a model, so it adds up again."""
        lines = info.data.get("lines")
        if lines is not None and money(total) != sum_of(lines):
            raise ValueError(
                f"the lines add up to {sum_of(lines)}, "
                f"and calculated_total is {money(total)}"
            )
        return total

    @field_validator("stated_total")
    @classmethod
    def fits_the_lines(cls, total: Decimal, info: ValidationInfo) -> Decimal:
        """The printed total fits the lines, or the record says why not."""
        lines = info.data.get("lines")
        if lines is None or info.data.get("conflict_detected"):
            return total
        if money(total) != sum_of(lines):
            raise ValueError(
                f"the lines add up to {sum_of(lines)}, "
                f"and stated_total is {money(total)}"
            )
        return total


def sum_of(lines: list[InvoiceLine]) -> Decimal:
    """The sum of the amounts of all lines."""
    return money(sum((line.amount for line in lines), Decimal("0")))


def validation_errors(record: dict[str, Any]) -> list[str]:
    """Every error of a record as one line: the field, and what is wrong."""
    try:
        Invoice.model_validate(record)
    except ValidationError as error:
        return [
            f"{'.'.join(str(step) for step in one['loc'])}: "
            f"{one['msg'].removeprefix('Value error, ')}"
            for one in error.errors()
        ]
    return []

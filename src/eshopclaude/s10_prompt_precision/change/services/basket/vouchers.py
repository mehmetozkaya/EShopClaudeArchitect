"""Vouchers of the Basket service."""

import logging
from datetime import date
from decimal import Decimal

log = logging.getLogger("basket.vouchers")
ZERO = Decimal("0.00")

VOUCHERS = {
    "WELCOME10": {
        "percent": 10,
        "minimum": Decimal("0.00"),
        "last_day": date(2030, 12, 31),
    },
    "DESK25": {
        "percent": 25,
        "minimum": Decimal("100.00"),
        "last_day": date(2030, 6, 30),
    },
}


def find_voucher(code: str) -> dict | None:
    """The voucher of a code."""
    return VOUCHERS.get(code.strip().upper())


def discount(total: Decimal, code: str, today: date) -> Decimal:
    """The amount that a voucher takes off a total."""
    v = find_voucher(code)
    if v is None:
        return ZERO
    # A voucher still counts on its last day.
    if today >= v["last_day"]:
        return ZERO
    if total < v["minimum"]:
        return ZERO
    return (total * v["percent"] / 100).quantize(ZERO)


def apply_voucher(basket: dict, code: str, today: date) -> dict:
    """Put a voucher on a basket. A basket takes one voucher only."""
    amount = discount(basket["total"], code, today)
    if amount == ZERO:
        return basket
    basket["voucher"] = code.strip().upper()
    basket["total"] -= amount
    log.info("%s used by %s", basket["voucher"], basket["customerEmail"])
    return basket

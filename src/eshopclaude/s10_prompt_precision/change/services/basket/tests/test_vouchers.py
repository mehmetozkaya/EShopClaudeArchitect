"""Tests of the vouchers of the Basket service."""

from datetime import date
from decimal import Decimal

from vouchers import apply_voucher, discount

IN_MAY = date(2030, 5, 10)


def test_a_voucher_takes_its_percent_off():
    amount = discount(Decimal("80.00"), "welcome10", IN_MAY)
    assert amount == Decimal("8.00")


def test_an_unknown_code_takes_nothing_off():
    amount = discount(Decimal("80.00"), "HELLO", IN_MAY)
    assert amount == Decimal("0.00")


def test_an_old_voucher_takes_nothing_off():
    amount = discount(Decimal("80.00"), "WELCOME10", date(2031, 1, 15))
    assert amount == Decimal("0.00")


def test_a_basket_gets_its_new_total():
    basket = {"total": Decimal("80.00"), "customerEmail": "a@example.com"}
    apply_voucher(basket, "WELCOME10", IN_MAY)
    assert basket["total"] == Decimal("72.00")


def test_an_unknown_code_does_not_change_the_basket():
    basket = {"total": Decimal("80.00"), "customerEmail": "a@example.com"}
    before = dict(basket)
    assert apply_voucher(basket, "HELLO", IN_MAY) == before

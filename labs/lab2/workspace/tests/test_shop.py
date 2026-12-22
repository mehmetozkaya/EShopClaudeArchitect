"""The tests of the shop. Run them with: python -m pytest -q tests"""

from shop.basket import basket_total
from shop.catalog import discounted_price
from shop.money import Money
from shop.ordering import order_total
from shop.refunds import refundable
from shop.search import find_by_name
from shop.shipping import shipping_cost

PRODUCTS = [
    {"sku": "kb-01", "name": "Mechanical Keyboard"},
    {"sku": "ms-02", "name": "Wireless Mouse"},
    {"sku": "gc-03", "name": None},  # a gift card has no name yet
]


def test_money_keeps_whole_cents():
    assert Money.from_amount(19.99).cents == 1999
    assert (Money(150) + Money(75)).amount == 2.25


def test_basket_total():
    lines = [{"price": 19.99, "quantity": 2}, {"price": 5.00, "quantity": 1}]
    assert basket_total(lines) == 44.98


def test_discounted_price():
    assert discounted_price(20.00, 15) == 17.00


def test_order_total_and_shipping():
    assert shipping_cost(44.98) == 4.90
    assert shipping_cost(50.00) == 0
    assert order_total(44.98, 4.90) == 49.88


def test_refundable_is_never_below_zero():
    assert refundable(49.88, 10.00) == 39.88
    assert refundable(10.00, 12.00) == 0


def test_find_by_name_in_any_case():
    found = find_by_name(PRODUCTS, "keyboard")
    assert [product["sku"] for product in found] == ["kb-01"]

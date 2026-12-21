"""A stand-in test of the Ordering service."""


def test_an_order_has_a_total():
    order = {"id": "order-1001", "total": 120.0}
    assert order["total"] > 0

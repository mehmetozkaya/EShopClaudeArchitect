"""Tests of the sample data of the shop."""

from eshopclaude.shop_data import (
    load_customers,
    load_orders,
    load_products,
    load_refund_policy,
)


def test_catalog_has_eight_products_with_all_fields() -> None:
    products = load_products()
    assert len(products) == 8
    for product in products:
        for field in ("id", "name", "description", "price"):
            assert field in product


def test_customers_have_all_fields_and_unique_buyer_id_and_email() -> None:
    customers = load_customers()
    for customer in customers:
        for field in ("buyerId", "name", "email"):
            assert field in customer
    buyer_ids = [customer["buyerId"] for customer in customers]
    emails = [customer["email"] for customer in customers]
    assert len(set(buyer_ids)) == len(buyer_ids)
    assert len(set(emails)) == len(emails)


def test_every_order_belongs_to_a_known_customer() -> None:
    buyer_ids = {customer["buyerId"] for customer in load_customers()}
    for order in load_orders():
        assert order["buyerId"] in buyer_ids


def test_order_total_is_sum_of_its_lines() -> None:
    for order in load_orders():
        lines_sum = sum(line["unitPrice"] * line["quantity"] for line in order["lines"])
        assert round(lines_sum, 2) == order["total"], order["id"]


def test_order_lines_match_catalog_name_and_price() -> None:
    products = {product["id"]: product for product in load_products()}
    for order in load_orders():
        for line in order["lines"]:
            product = products[line["productId"]]
            assert line["productName"] == product["name"]
            assert line["unitPrice"] == product["price"]


def test_order_status_matches_shipped_and_delivered_dates() -> None:
    for order in load_orders():
        status = order["status"]
        assert status in ("Processing", "Shipped", "Delivered")
        if status == "Processing":
            assert order["shippedAt"] is None
            assert order["deliveredAt"] is None
        elif status == "Shipped":
            assert order["shippedAt"] is not None
            assert order["deliveredAt"] is None
        else:
            assert order["shippedAt"] is not None
            assert order["deliveredAt"] is not None


def test_refund_policy_names_30_days_and_500_dollars() -> None:
    policy = load_refund_policy()
    assert policy.strip()
    assert "30 days" in policy
    assert "500 US dollars" in policy

"""Tests of the trim, of the case facts and of the long case."""

import json
from datetime import date
from pathlib import Path

import pytest

from eshopclaude.s12_context_escalation import demo, long_case
from eshopclaude.s12_context_escalation.case_facts import CaseFacts, day
from eshopclaude.s12_context_escalation.order_fields import (
    RETURN_FIELDS,
    count_values,
    trim_order,
)
from eshopclaude.shop_data import load_customers, load_orders, load_products


def order(status="Processing", delivered=None, number=7001):
    """A trimmed order."""
    return {
        "id": number, "status": status,
        "createdAt": "2026-12-01T08:00:00Z", "deliveredAt": delivered,
        "total": 39.8, "lines": [
            {"productName": "Desk Mat", "unitPrice": 19.9, "quantity": 2}
        ],
    }


def refund(amount=19.9, number=7001, refund_id="R-1", status="Approved"):
    """The result of a refund."""
    return {
        "refundId": refund_id, "orderId": number, "status": status,
        "amount": amount, "moneyBackBy": "2026-12-14",
    }


# The trim


@pytest.mark.parametrize("number", [5011, 5012, 5013])
def test_a_trimmed_order_has_six_fields_of_the_real_record(number):
    full = long_case.full_orders()[number]
    trimmed = trim_order(full)
    assert tuple(trimmed) == RETURN_FIELDS
    assert len(RETURN_FIELDS) == 6
    for field in ("id", "status", "createdAt", "deliveredAt", "total"):
        assert trimmed[field] == full[field]
    line = full["lines"][0]
    assert trimmed["lines"] == [{
        "productName": line["productName"],
        "unitPrice": line["unitPrice"],
        "quantity": line["quantity"],
    }]


def test_the_service_returns_more_than_forty_values_and_eight_stay():
    for full in long_case.full_orders().values():
        assert count_values(full) == 51
        assert count_values(trim_order(full)) == 8


def test_no_address_and_no_payment_enters_the_context():
    text = json.dumps(long_case.replay().messages, ensure_ascii=False)
    for private in ("Exempelgatan", "111 22", "sample-pay", "SP-88120417"):
        assert private in json.dumps(
            list(long_case.full_orders().values()), ensure_ascii=False
        )
        assert private not in text


def test_a_missing_field_is_an_error_and_no_gap():
    full = long_case.full_orders()[5011]
    del full["deliveredAt"]
    with pytest.raises(KeyError, match="deliveredAt"):
        trim_order(full)


# The case facts


def test_every_amount_and_date_of_the_case_is_in_the_block():
    text = long_case.replay().facts.to_text()
    for value in (
        "Sofia Lindgren, buyer-1007",
        "22 November 2026", "69.90 dollars for 2 x Laptop Stand",
        "delivered: 27 November 2026",
        "34.95 dollars, back by 14 December 2026",
        "28 November 2026", '249.00 dollars for 1 x 27" Monitor',
        "delivered: 3 December 2026",
        "30.00 dollars, back by 15 December 2026",
        "6 December 2026", "179.99 dollars for 1 x Noise-Cancelling",
        "status: Processing", "before 19 December 2026",
    ):
        assert value in text, value


def test_each_order_has_an_entry_of_its_own():
    entries = long_case.replay().facts.to_text().split("## Order ")[1:]
    assert [entry[:4] for entry in entries] == ["5011", "5012", "5013"]
    assert "34.95" in entries[0] and "30.00" not in entries[0]
    assert "30.00" in entries[1] and "34.95" not in entries[1]
    assert "refund" not in entries[2] and "19 December" in entries[2]


def test_a_newer_lookup_changes_the_status_and_keeps_the_refund():
    facts = CaseFacts()
    facts.add("lookup_order", order("Shipped"))
    facts.add("process_refund", refund())
    facts.add("lookup_order", order("Delivered", "2026-12-05T10:00:00Z"))
    text = facts.to_text()
    assert "status: Delivered" in text and "Shipped" not in text
    assert "delivered: 5 December 2026" in text
    assert "19.90 dollars, back by 14 December 2026" in text


def test_two_refunds_of_one_order_both_stay():
    facts = CaseFacts()
    facts.add("process_refund", refund(5.0, refund_id="R-1"))
    facts.add("process_refund", refund(7.5, refund_id="R-2"))
    text = facts.to_text()
    assert "R-1: 5.00 dollars" in text and "R-2: 7.50 dollars" in text


def test_a_refund_that_is_not_approved_is_no_fact():
    facts = CaseFacts()
    facts.add("process_refund", refund(status="Denied"))
    assert "refund" not in facts.to_text()


def test_an_order_with_two_lines_shows_both_and_one_total():
    two = {**order(), "total": 79.3}
    two["lines"].append(
        {"productName": "USB-C Hub", "unitPrice": 39.5, "quantity": 1}
    )
    facts = CaseFacts()
    facts.add("lookup_order", two)
    assert (
        "- paid: 79.30 dollars for 2 x Desk Mat, 1 x USB-C Hub"
        in facts.to_text().splitlines()
    )


def test_what_the_customer_paid_is_the_total_of_the_service():
    # a discount of 10.00 and shipping for 4.90: 69.90 is not paid
    full = long_case.full_orders()[5011]
    full |= {"discountAmount": 10.0, "shippingCost": 4.9, "total": 64.8}
    facts = CaseFacts()
    facts.add("lookup_order", trim_order(full))
    text = facts.to_text()
    assert "paid: 64.80 dollars" in text and "69.90" not in text


def test_a_customer_who_was_not_found_is_not_verified():
    facts = CaseFacts()
    facts.add("get_customer", {"found": False})
    facts.add("another_tool", {"anything": 1})
    assert facts.to_text() == "# Case facts\nCustomer: not verified"


def test_a_day_is_written_in_words():
    assert day("2026-12-07") == "7 December 2026"
    assert day("2026-11-22T10:05:00Z") == "22 November 2026"


# The long case


def test_the_history_has_the_shape_of_the_api():
    messages = long_case.replay().messages
    assert len(messages) == 40
    roles = [message["role"] for message in messages]
    assert roles == ["user", "assistant"] * 20
    calls = 0
    for number, message in enumerate(messages):
        if isinstance(message["content"], str):
            continue
        block = message["content"][0]
        if block["type"] == "tool_use":
            calls += 1
            answer = messages[number + 1]["content"][0]
            assert answer["type"] == "tool_result"
            assert answer["tool_use_id"] == block["id"]
    assert calls == 8


def test_the_case_follows_the_refund_policy():
    orders = long_case.full_orders()
    first, second = orders[5011], orders[5012]
    delivered = date.fromisoformat(first["deliveredAt"][:10])
    assert (date(2026, 12, 7) - delivered).days <= 30
    ordered = date.fromisoformat(second["createdAt"][:10])
    assert (date(2026, 12, 8) - ordered).days <= 14


def test_every_refund_of_the_case_follows_from_the_tool_results():
    results = {}
    for message in long_case.replay().messages:
        block = message["content"][0]
        if not isinstance(message["content"], str) and "tool_use_id" in block:
            result = json.loads(block["content"])
            results[tuple(result)[0], tuple(result.values())[0]] = result
    stands = results["id", 5011]["lines"][0]
    assert results["refundId", "R-5011-1"]["amount"] == stands["unitPrice"]
    price_now = results["productName", '27" Monitor']["price"]
    assert results["refundId", "R-5012-1"]["amount"] == pytest.approx(
        results["id", 5012]["total"] - price_now
    )


def test_the_case_uses_the_catalog_and_new_numbers():
    products = {one["id"]: one for one in load_products()}
    known = {one["id"] for one in load_orders()}
    buyers = {one["buyerId"] for one in load_customers()}
    for number, full in long_case.full_orders().items():
        assert number not in known and full["buyerId"] not in buyers
        total = 0
        for line in full["lines"]:
            product = products[line["productId"]]
            assert line["productName"] == product["name"]
            assert line["unitPrice"] == product["price"]
            total += line["unitPrice"] * line["quantity"]
        assert full["total"] == pytest.approx(total)


def test_an_unknown_tool_stops_the_replay():
    with pytest.raises(ValueError, match="Unknown tool: cancel_order"):
        long_case.run_tool("cancel_order", {}, date(2026, 12, 7))


def test_the_demo_prints_the_sizes_and_the_block_as_in_the_readme():
    lines = demo.report()
    assert "  from the service: 51 values, 1334 characters" in lines
    assert "  in the context:   8 values, 205 characters" in lines
    assert "  into the summary: messages 1 to 36" in lines
    assert "  as they are:      messages 37 to 40" in lines
    assert long_case.replay().facts.to_text() in lines
    path = Path(demo.__file__).with_name("README.md")
    assert "\n".join(lines) in path.read_text(encoding="utf-8")

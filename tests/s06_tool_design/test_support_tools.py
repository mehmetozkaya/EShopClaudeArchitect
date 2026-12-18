"""Tests of the four tools: one test for each kind of failure, and
one for the empty result that is not a failure."""

from datetime import date

import pytest

from eshopclaude.s05_workflow_control import refund_tools
from eshopclaude.s06_tool_design.ordering_service import (
    ALL_PERMISSIONS,
    MAX_ATTEMPTS,
    READ_CUSTOMERS,
    READ_ORDERS,
    WRITE_REFUNDS,
    WRITE_TICKETS,
    service,
)

DAVID = "david.okafor@example.com"
REFUND_5004 = {"order_id": 5004, "amount": 59.00, "reason": "Broken."}
SUMMARY = {
    "customer_id": "buyer-1003",
    "root_cause": "Order 5005 arrived damaged.",
    "refund_amount": 677.99,
    "recommended_action": "Review the claim and refund the order.",
}


# The four kinds of failure


def test_transient_a_timeout_can_be_tried_once_more(call) -> None:
    service.time_out("lookup_order", times=1)
    failed, error = call("lookup_order", {"order_id": 5004})
    assert failed is True
    assert error["errorCategory"] == "transient"
    assert error["isRetryable"] is True
    assert error["attempt"] == 1 and error["maxAttempts"] == MAX_ATTEMPTS
    assert "Call lookup_order again with the same input" in error["message"]
    failed, data = call("lookup_order", {"order_id": 5004})  # the retry
    assert failed is False
    assert data["order"]["id"] == 5004


def test_transient_the_second_timeout_in_a_row_ends_the_retries(call) -> None:
    service.time_out("lookup_order", times=2)
    _, first = call("lookup_order", {"order_id": 5004})
    failed, second = call("lookup_order", {"order_id": 5004})
    assert first["isRetryable"] is True
    assert failed is True
    assert second["errorCategory"] == "transient"
    assert second["isRetryable"] is False  # no third try
    assert second["attempt"] == 2
    assert "Do not call lookup_order again now" in second["message"]


def test_transient_the_count_is_for_one_call_and_ends_with_an_answer(
    call,
) -> None:
    service.time_out("lookup_order", times=1)
    _, first = call("lookup_order", {"order_id": 5004})
    assert first["attempt"] == 1
    call("lookup_order", {"order_id": 5004})  # it answers
    service.time_out("lookup_order", times=1)
    _, again = call("lookup_order", {"order_id": 5004})
    assert again["attempt"] == 1 and again["isRetryable"] is True
    service.time_out("lookup_order", times=1)
    _, other = call("lookup_order", {"order_id": 5003})  # another order
    assert other["attempt"] == 1


@pytest.mark.parametrize(
    "name, tool_input, word",
    [
        ("lookup_order", {"order_id": "#5004"}, "whole number"),
        ("lookup_order", {"order_id": "5004"}, "whole number"),
        ("lookup_order", {"order_id": True}, "whole number"),
        ("lookup_order", {"order_id": -1}, "above 0"),
        ("lookup_order", {}, "whole number"),
        ("get_customer", {"email": "David Okafor"}, "email address"),
        ("get_customer", {"email": ""}, "email address"),
        ("process_refund", {**REFUND_5004, "amount": 0}, "above 0"),
        ("process_refund", {**REFUND_5004, "amount": "59"}, "above 0"),
        ("process_refund", {**REFUND_5004, "reason": " "}, "reason"),
    ],
)
def test_validation_a_bad_input_says_how_to_correct_it(
    call, name, tool_input, word
) -> None:
    failed, error = call(name, tool_input)
    assert failed is True
    assert error["errorCategory"] == "validation"
    assert error["isRetryable"] is False  # the same input fails again
    assert word in error["message"]
    assert "again" in error["message"]  # after the correction
    assert refund_tools.REFUNDS == []


def test_validation_an_amount_above_the_total_names_the_total(call) -> None:
    failed, error = call("process_refund", {**REFUND_5004, "amount": 100})
    assert failed is True
    assert error["errorCategory"] == "validation"
    assert "78.90 USD" in error["message"]
    assert refund_tools.REFUNDS == []
    failed, refund = call("process_refund", {**REFUND_5004, "amount": 78.90})
    assert failed is False and refund["amount"] == 78.90


def test_validation_a_handoff_summary_with_a_missing_field(call) -> None:
    summary = {**SUMMARY, "root_cause": ""}
    del summary["recommended_action"]
    failed, error = call("escalate_to_human", summary)
    assert failed is True
    assert error["errorCategory"] == "validation"
    assert "root_cause, recommended_action" in error["message"]
    assert refund_tools.ESCALATIONS == []
    failed, ticket = call("escalate_to_human", {**SUMMARY, "refund_amount": 0})
    assert failed is False and ticket["status"] == "Open"


def test_business_no_refund_before_the_delivery(call) -> None:
    refund = {"order_id": 5008, "amount": 24.99, "reason": "Broken."}
    failed, error = call("process_refund", refund)
    assert failed is True
    assert error["errorCategory"] == "business"
    assert error["isRetryable"] is False
    assert error["policyPoint"] == 2
    assert "Do not call process_refund again" in error["message"]
    assert "not delivered yet" in error["customerMessage"]
    assert refund_tools.REFUNDS == []


def test_business_no_refund_more_than_30_days_after_the_delivery(
    call,
) -> None:
    refund = {"order_id": 5007, "amount": 89.00, "reason": "Broken."}
    failed, error = call("process_refund", refund)
    assert failed is True
    assert error["errorCategory"] == "business"
    assert error["isRetryable"] is False
    assert error["policyPoint"] == 1
    assert "85 days ago" in error["customerMessage"]
    assert refund_tools.REFUNDS == []


def test_business_day_30_is_inside_the_policy_and_day_31_is_not(call) -> None:
    # Order 5004 was delivered on 29 Nov 2026.
    service.today = date(2026, 12, 29)  # day 30
    failed, _ = call("process_refund", REFUND_5004)
    assert failed is False
    service.today = date(2026, 12, 30)  # day 31
    failed, error = call("process_refund", REFUND_5004)
    assert failed is True and error["policyPoint"] == 1


@pytest.mark.parametrize(
    "name, tool_input, permission",
    [
        ("get_customer", {"email": DAVID}, READ_CUSTOMERS),
        ("lookup_order", {"order_id": 5004}, READ_ORDERS),
        ("process_refund", REFUND_5004, WRITE_REFUNDS),
        ("escalate_to_human", SUMMARY, WRITE_TICKETS),
    ],
)
def test_permission_a_missing_permission_is_never_retried(
    call, name, tool_input, permission
) -> None:
    service.granted.discard(permission)
    failed, error = call(name, tool_input)
    assert failed is True
    assert error["errorCategory"] == "permission"
    assert error["isRetryable"] is False
    assert error["missingPermission"] == permission
    assert f"Do not call {name} again" in error["message"]
    assert refund_tools.REFUNDS == [] and refund_tools.ESCALATIONS == []
    service.granted = set(ALL_PERMISSIONS)
    failed, _ = call(name, tool_input)
    assert failed is False


def test_permission_a_refund_that_is_refused_points_to_a_person(call) -> None:
    service.granted.discard(WRITE_REFUNDS)
    _, error = call("process_refund", REFUND_5004)
    assert "escalate_to_human" in error["message"]
    service.granted = set(ALL_PERMISSIONS) - {WRITE_TICKETS}
    _, error = call("escalate_to_human", SUMMARY)
    assert "hand the case over" not in error["message"]  # no circle


# Not a failure


def test_empty_a_customer_without_orders_is_not_an_error(call) -> None:
    failed, data = call("get_customer", {"email": "lena.novak@example.com"})
    assert failed is False
    assert data["found"] is True
    assert data["customer"]["buyerId"] == "buyer-1006"
    assert data["orderIds"] == []  # a valid answer: no orders


def test_empty_is_not_the_same_answer_as_a_timeout(call) -> None:
    """An access failure and an empty result must never look alike."""
    service.time_out("get_customer", times=1)
    failed, error = call("get_customer", {"email": "lena.novak@example.com"})
    assert failed is True and error["errorCategory"] == "transient"
    assert "orderIds" not in error  # we do not know: we could not ask
    failed, data = call("get_customer", {"email": "lena.novak@example.com"})
    assert failed is False and data["orderIds"] == []  # now we know


def test_no_match_is_an_answer_and_not_an_error(call) -> None:
    failed, data = call("get_customer", {"email": "nobody@example.com"})
    assert failed is False and data["found"] is False
    failed, data = call("lookup_order", {"order_id": 9999})
    assert failed is False and data == {"found": False, "order_id": 9999}
    failed, data = call("process_refund", {**REFUND_5004, "order_id": 9999})
    assert failed is False and data["found"] is False
    assert refund_tools.REFUNDS == []


# When nothing fails


def test_get_customer_returns_the_customer_and_order_numbers(call) -> None:
    failed, data = call("get_customer", {"email": " David.Okafor@Example.com"})
    assert failed is False
    assert data["customer"]["buyerId"] == "buyer-1002"
    assert data["orderIds"] == [5003, 5004]


def test_a_refund_inside_the_policy_is_recorded(call) -> None:
    failed, refund = call("process_refund", REFUND_5004)
    assert failed is False
    assert refund["refundId"] == "rf-5004-1" and refund["amount"] == 59.00
    assert [one["orderId"] for one in refund_tools.REFUNDS] == [5004]


def test_a_check_of_the_input_comes_before_the_service(call) -> None:
    """A bad input never reaches a service that is down."""
    service.time_out("lookup_order", times=1)
    _, error = call("lookup_order", {"order_id": "#5004"})
    assert error["errorCategory"] == "validation"
    assert service.timeouts["lookup_order"] == 1  # still waiting

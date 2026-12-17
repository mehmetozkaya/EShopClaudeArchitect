"""Tests of the two new tools of the support agent. They call no model."""

import asyncio
import json

import pytest

from eshopclaude.s05_workflow_control import refund_tools
from eshopclaude.s05_workflow_control.refund_tools import (
    ESCALATE_TO_HUMAN,
    PROCESS_REFUND,
    SUPPORT_TOOLS,
    HandoffSummary,
    escalate_to_human,
    escalate_to_human_tool,
    process_refund,
    process_refund_tool,
)

SUMMARY = {
    "customer_id": "buyer-1003",
    "root_cause": "Order 5005 arrived damaged: two monitors, headphones.",
    "refund_amount": 677.99,
    "recommended_action": "Approve the refund of the whole order.",
}


def test_the_server_has_the_four_tools_of_the_exam_scenario():
    names = [sdk_tool.name for sdk_tool in SUPPORT_TOOLS]
    assert names == [
        "get_customer",
        "lookup_order",
        "process_refund",
        "escalate_to_human",
    ]


def test_process_refund_answers_in_the_format_of_a_payment_service():
    refund = process_refund(5004, 78.90, "Arrived broken.")
    assert refund == {
        "refundId": "rf-5004-1",
        "orderId": 5004,
        "amount": 78.90,
        "currency": "USD",
        "status": 1,
        "processedAt": 1796203800,
    }


def test_process_refund_records_the_refund_with_its_reason():
    process_refund(5004, 78.90, "Arrived broken.")
    assert len(refund_tools.REFUNDS) == 1
    assert refund_tools.REFUNDS[0]["reason"] == "Arrived broken."


def test_process_refund_records_nothing_for_an_unknown_order():
    assert process_refund(9999, 10.00, "Test.") == {
        "found": False,
        "order_id": 9999,
    }
    assert refund_tools.REFUNDS == []


def test_process_refund_tool_needs_order_amount_and_reason():
    required = PROCESS_REFUND["input_schema"]["required"]
    assert required == ["order_id", "amount", "reason"]
    arguments = {"order_id": 5004, "amount": 78.90, "reason": "Broken."}
    result = asyncio.run(process_refund_tool.handler(arguments))
    assert json.loads(result["content"][0]["text"])["orderId"] == 5004


def test_the_handoff_summary_has_the_four_fields_of_the_exam_guide():
    schema = ESCALATE_TO_HUMAN["input_schema"]
    fields = [
        "customer_id",
        "root_cause",
        "refund_amount",
        "recommended_action",
    ]
    assert schema["required"] == fields
    assert list(schema["properties"]) == fields
    assert list(HandoffSummary.__dataclass_fields__) == fields


def test_escalate_to_human_opens_a_ticket_and_keeps_the_summary():
    ticket = escalate_to_human(HandoffSummary(**SUMMARY))
    assert ticket == {
        "ticketId": "esc-0001",
        "queue": "refund-review",
        "status": "Open",
        "createdAt": 1796203800,
    }
    assert refund_tools.ESCALATIONS[0]["summary"] == SUMMARY


def test_escalate_to_human_tool_fails_when_a_field_is_missing():
    incomplete = {
        name: value for name, value in SUMMARY.items() if name != "root_cause"
    }
    with pytest.raises(TypeError):
        asyncio.run(escalate_to_human_tool.handler(incomplete))
    assert refund_tools.ESCALATIONS == []

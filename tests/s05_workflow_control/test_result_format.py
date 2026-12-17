"""Tests of the hook that puts tool results into one format."""

import asyncio
import json

from eshopclaude.s03_agentic_loops.tools import lookup_order
from eshopclaude.s05_workflow_control.result_format import (
    normalize,
    normalize_result,
    result_data,
    to_iso,
)

REFUND = {
    "refundId": "rf-5004-1",
    "orderId": 5004,
    "amount": 78.90,
    "currency": "USD",
    "status": 1,
    "processedAt": 1796203800,
}


def blocks(data):
    """A tool result as a list of content blocks, as a tool returns it."""
    return [{"type": "text", "text": json.dumps(data)}]


def run_hook(tool_response):
    """Call the hook as the SDK does, after a tool call."""
    hook_input = {
        "session_id": "session-1",
        "hook_event_name": "PostToolUse",
        "tool_name": "mcp__ordering__process_refund",
        "tool_input": {},
        "tool_response": tool_response,
        "tool_use_id": "toolu_01",
    }
    return asyncio.run(normalize_result(hook_input, "toolu_01", None))


def test_a_unix_timestamp_becomes_an_iso_8601_time_in_utc():
    assert to_iso(1796203800) == "2026-12-02T09:30:00Z"
    assert normalize(REFUND)["processedAt"] == "2026-12-02T09:30:00Z"


def test_a_numeric_status_code_becomes_a_word():
    assert normalize(REFUND)["status"] == "Refunded"
    assert normalize({"status": 3})["status"] == "Rejected"
    assert normalize({"status": 7})["status"] == "Unknown (7)"


def test_other_numbers_stay_as_they_are():
    normalized = normalize(REFUND)
    assert normalized["amount"] == 78.90
    assert normalized["orderId"] == 5004
    assert normalize({"deliveredAt": None, "paidAt": True}) == {
        "deliveredAt": None,
        "paidAt": True,
    }


def test_a_result_that_has_the_format_already_is_not_changed():
    order = lookup_order(5004)
    assert order["order"]["deliveredAt"] == "2026-11-29T16:40:00Z"
    assert order["order"]["status"] == "Delivered"
    assert normalize(order) == order


def test_result_data_reads_the_shapes_of_a_tool_response():
    as_text = json.dumps(REFUND)
    assert result_data(as_text) == REFUND
    assert result_data(blocks(REFUND)) == REFUND
    assert result_data({"content": blocks(REFUND)}) == REFUND
    assert result_data("The tool failed.") is None
    assert result_data(None) is None


def test_the_hook_replaces_a_result_in_another_format():
    output = run_hook(blocks(REFUND))
    specific = output["hookSpecificOutput"]
    assert specific["hookEventName"] == "PostToolUse"
    replaced = specific["updatedToolOutput"]
    assert [block["type"] for block in replaced] == ["text"]
    assert json.loads(replaced[0]["text"]) == {
        **REFUND,
        "status": "Refunded",
        "processedAt": "2026-12-02T09:30:00Z",
    }


def test_the_hook_leaves_a_result_in_the_right_format_alone():
    assert run_hook(blocks(lookup_order(5004))) == {}


def test_the_hook_leaves_a_result_that_is_not_json_alone():
    assert run_hook("The tool failed.") == {}

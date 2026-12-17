"""Tests of the refund rules: each hook, called as the SDK calls it."""

import asyncio
import json

from eshopclaude.s03_agentic_loops.tools import get_customer
from eshopclaude.s05_workflow_control.refund_hooks import (
    ABOVE_LIMIT,
    NOT_THEIR_ORDER,
    NOT_VERIFIED,
    REFUND_LIMIT_USD,
    REFUND_TOOL,
    RefundGate,
    deny,
    limit_refund,
)

DAVID = "david.okafor@example.com"  # buyer-1002, with the order 5004
MARIA = "maria.rossi@example.com"  # buyer-1003, with the order 5005
OTHER_MARIA = "m.rossi@example.org"  # buyer-1004: the same name


def refund_call(order_id, amount, session_id="session-1"):
    """The input of a hook before process_refund, as the SDK gives it."""
    return {
        "session_id": session_id,
        "hook_event_name": "PreToolUse",
        "tool_name": REFUND_TOOL,
        "tool_input": {
            "order_id": order_id,
            "amount": amount,
            "reason": "Arrived damaged.",
        },
        "tool_use_id": "toolu_02",
    }


def verify(gate, email, session_id="session-1"):
    """Run the hook after get_customer, with its real result."""
    result = json.dumps(get_customer(email))
    hook_input = {
        "session_id": session_id,
        "hook_event_name": "PostToolUse",
        "tool_name": "mcp__ordering__get_customer",
        "tool_input": {"email": email},
        "tool_response": [{"type": "text", "text": result}],
        "tool_use_id": "toolu_01",
    }
    return asyncio.run(gate.remember_customer(hook_input, "toolu_01", None))


def decide(hook, hook_input):
    """Call one hook, and return its decision and its reason."""
    output = asyncio.run(hook(hook_input, hook_input["tool_use_id"], None))
    specific = output.get("hookSpecificOutput", {})
    return (
        specific.get("permissionDecision"),
        specific.get("permissionDecisionReason"),
    )


def test_deny_has_the_shape_that_the_sdk_reads():
    assert deny("Why.") == {
        "hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": "deny",
            "permissionDecisionReason": "Why.",
        }
    }


def test_a_refund_is_denied_while_no_customer_is_verified():
    gate = RefundGate()
    decision = decide(gate.require_customer, refund_call(5004, 78.90))
    assert decision == ("deny", NOT_VERIFIED)
    assert "get_customer" in NOT_VERIFIED


def test_get_customer_opens_the_gate_with_the_customer_id():
    gate = RefundGate()
    assert verify(gate, DAVID) == {}
    assert gate.verified == {"session-1": "buyer-1002"}
    decision = decide(gate.require_customer, refund_call(5004, 78.90))
    assert decision == (None, None)


def test_a_customer_that_is_not_found_does_not_open_the_gate():
    gate = RefundGate()
    verify(gate, "nobody@example.com")
    assert gate.verified == {}
    decision = decide(gate.require_customer, refund_call(5004, 78.90))
    assert decision == ("deny", NOT_VERIFIED)


def test_a_customer_of_another_session_does_not_open_this_one():
    gate = RefundGate()
    verify(gate, DAVID, session_id="session-2")
    decision = decide(gate.require_customer, refund_call(5004, 78.90))
    assert decision == ("deny", NOT_VERIFIED)


def test_a_refund_for_the_order_of_another_customer_is_denied():
    gate = RefundGate()
    verify(gate, OTHER_MARIA)
    decision = decide(gate.require_customer, refund_call(5005, 80.00))
    assert decision == ("deny", NOT_THEIR_ORDER)


def test_a_refund_for_the_own_order_passes_the_gate():
    gate = RefundGate()
    verify(gate, MARIA)
    decision = decide(gate.require_customer, refund_call(5005, 80.00))
    assert decision == (None, None)


def test_a_refund_above_the_limit_is_denied_with_the_way_to_a_person():
    decision = decide(limit_refund, refund_call(5005, 677.99))
    assert decision == ("deny", ABOVE_LIMIT)
    assert "escalate_to_human" in ABOVE_LIMIT
    for field in ("customer ID", "root cause", "amount", "action"):
        assert field in ABOVE_LIMIT


def test_the_limit_is_500_dollars_and_500_dollars_still_pass():
    assert REFUND_LIMIT_USD == 500.00
    assert decide(limit_refund, refund_call(5005, 500.00)) == (None, None)
    assert decide(limit_refund, refund_call(5005, 500.01))[0] == "deny"
    assert decide(limit_refund, refund_call(5004, 78.90)) == (None, None)

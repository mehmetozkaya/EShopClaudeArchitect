"""Tests of the support agent with its hooks. No test calls a model.

The scenarios go through the options of the agent: they run each
tool call with the hooks that the options register for it. A hook
that is written and not registered fails them.
"""

from eshopclaude.s05_workflow_control import demo, refund_tools
from eshopclaude.s05_workflow_control.hook_runner import (
    HOOK_FAILED,
    HookRunner,
    matches,
)
from eshopclaude.s05_workflow_control.refund_hooks import (
    ABOVE_LIMIT,
    NOT_THEIR_ORDER,
    NOT_VERIFIED,
)
from eshopclaude.s05_workflow_control.support_agent import (
    ALLOWED_TOOLS,
    build_options,
)

DAVID = "david.okafor@example.com"  # buyer-1002, with the order 5004
MARIA = "maria.rossi@example.com"  # buyer-1003, with the order 5005
OTHER_MARIA = "m.rossi@example.org"  # buyer-1004: the same name
REASON = "Arrived damaged."
SUMMARY = {
    "customer_id": "buyer-1003",
    "root_cause": "Order 5005 arrived damaged: two monitors, headphones.",
    "refund_amount": 677.99,
    "recommended_action": "Approve the refund of the whole order.",
}


def new_session(options=None):
    """One session of the agent: its options, and a runner for calls."""
    options = options or build_options()
    return HookRunner(options, refund_tools.SUPPORT_TOOLS)


def refund(session, order_id, amount):
    """One call of process_refund in this session."""
    arguments = {"order_id": order_id, "amount": amount, "reason": REASON}
    return session.call("process_refund", arguments)


def hook_names(matcher):
    """The names of the hooks of one matcher."""
    return [hook.__name__ for hook in matcher.hooks]


def test_options_give_the_agent_its_four_tools_and_no_other():
    options = build_options()
    assert list(options.mcp_servers) == ["ordering"]
    assert options.tools == []
    assert options.allowed_tools == ALLOWED_TOOLS
    assert [name.split("__")[2] for name in ALLOWED_TOOLS] == [
        sdk_tool.name for sdk_tool in refund_tools.SUPPORT_TOOLS
    ]
    assert options.permission_mode == "dontAsk"


def test_options_load_no_settings_and_no_hooks_of_the_computer():
    assert build_options().setting_sources == []


def test_two_hooks_run_before_process_refund_and_a_failure_blocks():
    matchers = build_options().hooks["PreToolUse"]
    assert len(matchers) == 1
    assert matchers[0].matcher == "mcp__ordering__process_refund"
    assert hook_names(matchers[0]) == ["require_customer", "limit_refund"]
    assert matchers[0].on_failure == "block"


def test_two_hooks_run_after_a_tool_call():
    matchers = build_options().hooks["PostToolUse"]
    assert [matcher.matcher for matcher in matchers] == [
        "mcp__ordering__get_customer",
        "mcp__ordering__.*",
    ]
    assert hook_names(matchers[0]) == ["remember_customer"]
    assert hook_names(matchers[1]) == ["normalize_result"]


def test_every_agent_has_a_gate_of_its_own():
    first = build_options().hooks["PreToolUse"][0].hooks[0].__self__
    second = build_options().hooks["PreToolUse"][0].hooks[0].__self__
    assert first is not second


def test_a_matcher_follows_the_rules_of_the_hooks_reference():
    refund_tool = "mcp__ordering__process_refund"
    assert matches(None, refund_tool)
    assert matches("*", refund_tool)
    assert matches(refund_tool, refund_tool)
    assert not matches("mcp__ordering__process", refund_tool)
    assert matches("Write|mcp__ordering__process_refund", refund_tool)
    assert matches("mcp__ordering__.*", refund_tool)
    assert not matches("mcp__ordering", refund_tool)
    assert not matches("mcp__research__.*", refund_tool)


def test_a_refund_without_a_verified_customer_is_blocked():
    session = new_session()
    outcome = refund(session, 5004, 78.90)
    assert outcome.denied
    assert outcome.reason == NOT_VERIFIED
    assert refund_tools.REFUNDS == []


def test_get_customer_is_never_blocked_by_the_gate():
    session = new_session()
    outcome = session.call("get_customer", {"email": DAVID})
    assert not outcome.denied
    assert outcome.data["customer"]["buyerId"] == "buyer-1002"


def test_a_refund_of_78_90_dollars_passes_for_a_verified_customer():
    session = new_session()
    session.call("get_customer", {"email": DAVID})
    session.call("lookup_order", {"order_id": 5004})
    outcome = refund(session, 5004, 78.90)
    assert not outcome.denied
    assert [one["amount"] for one in refund_tools.REFUNDS] == [78.90]


def test_the_model_reads_the_refund_in_one_format():
    session = new_session()
    session.call("get_customer", {"email": DAVID})
    outcome = refund(session, 5004, 78.90)
    assert outcome.raw["status"] == 1
    assert outcome.raw["processedAt"] == 1796203800
    assert outcome.changed
    assert outcome.data["status"] == "Refunded"
    assert outcome.data["processedAt"] == "2026-12-02T09:30:00Z"


def test_a_refund_of_677_99_dollars_is_blocked_and_sent_to_a_person():
    session = new_session()
    session.call("get_customer", {"email": MARIA})
    outcome = refund(session, 5005, 677.99)
    assert outcome.denied
    assert outcome.reason == ABOVE_LIMIT
    assert refund_tools.REFUNDS == []
    ticket = session.call("escalate_to_human", SUMMARY)
    assert not ticket.denied
    assert ticket.data["ticketId"] == "esc-0001"
    assert ticket.data["createdAt"] == "2026-12-02T09:30:00Z"
    assert refund_tools.ESCALATIONS[0]["summary"] == SUMMARY


def test_a_refund_for_the_order_of_another_customer_is_blocked():
    session = new_session()
    session.call("get_customer", {"email": OTHER_MARIA})
    outcome = refund(session, 5005, 80.00)
    assert outcome.denied
    assert outcome.reason == NOT_THEIR_ORDER
    assert refund_tools.REFUNDS == []


def test_a_customer_of_one_session_does_not_open_another_session():
    options = build_options()
    first = HookRunner(options, refund_tools.SUPPORT_TOOLS, "session-1")
    second = HookRunner(options, refund_tools.SUPPORT_TOOLS, "session-2")
    first.call("get_customer", {"email": DAVID})
    assert refund(second, 5004, 78.90).denied
    assert not refund(first, 5004, 78.90).denied


def test_a_hook_that_fails_blocks_the_refund():
    # The runner imitates the documented rule of on_failure="block".
    # This test proves our registration, not the SDK: no kept run
    # of this section holds a hook that failed.
    session = new_session()
    session.call("get_customer", {"email": DAVID})
    no_amount = {"order_id": 5004, "reason": REASON}
    outcome = session.call("process_refund", no_amount)
    assert outcome.denied
    assert outcome.reason == HOOK_FAILED
    assert refund_tools.REFUNDS == []


def test_without_the_hooks_nothing_stops_the_refund():
    options = build_options()
    options.hooks = {}  # the rules are only in the prompt now
    session = new_session(options)
    outcome = refund(session, 5005, 677.99)
    assert not outcome.denied
    assert [one["amount"] for one in refund_tools.REFUNDS] == [677.99]
    assert outcome.data["status"] == 1  # and nothing changes the format


def test_the_demo_prints_the_three_cases(capsys):
    demo.main()
    printed = capsys.readouterr().out
    assert printed.count("DENIED by a hook") == 2
    assert '"status": "Refunded"' in printed
    assert "Refunds that the tool recorded: [78.9]" in printed

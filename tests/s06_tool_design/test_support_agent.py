"""Tests of the options of the agent, and of the hooks with the new
tools. The runner of Section 5 stands in for the SDK."""

from eshopclaude.s05_workflow_control import refund_tools
from eshopclaude.s05_workflow_control.hook_runner import HookRunner
from eshopclaude.s06_tool_design import demo, support_tools
from eshopclaude.s06_tool_design.ordering_service import service
from eshopclaude.s06_tool_design.support_agent import (
    SYSTEM_PROMPT,
    build_options,
)

DAVID = "david.okafor@example.com"
MARIA = "maria.rossi@example.com"
REFUND_5004 = {"order_id": 5004, "amount": 59.00, "reason": "Broken."}


def runner() -> HookRunner:
    """One session: the hooks of the options, and the new tools."""
    return HookRunner(build_options(), support_tools.SUPPORT_TOOLS)


def test_the_options_hold_the_new_server_and_only_its_four_tools() -> None:
    options = build_options()
    assert options.mcp_servers == {"ordering": support_tools.support_server}
    assert options.tools == []
    assert options.allowed_tools == [
        "mcp__ordering__get_customer",
        "mcp__ordering__lookup_order",
        "mcp__ordering__process_refund",
        "mcp__ordering__escalate_to_human",
    ]
    assert options.permission_mode == "dontAsk"
    assert options.setting_sources == []


def test_every_tool_definition_is_loaded_at_the_start() -> None:
    assert build_options().env == {"ENABLE_TOOL_SEARCH": "false"}


def test_the_system_prompt_says_how_to_read_an_error() -> None:
    assert "isRetryable" in SYSTEM_PROMPT
    assert "500" not in SYSTEM_PROMPT  # the limit stays in the hook


def test_the_hooks_of_section_5_are_still_registered() -> None:
    hooks = build_options().hooks
    before = hooks["PreToolUse"][0]
    assert before.matcher == "mcp__ordering__process_refund"
    assert before.on_failure == "block"
    names = [hook.__name__ for hook in before.hooks]
    assert names == ["require_customer", "limit_refund"]
    after = [matcher.matcher for matcher in hooks["PostToolUse"]]
    assert after == ["mcp__ordering__get_customer", "mcp__ordering__.*"]


def test_the_gate_still_blocks_a_refund_before_the_customer() -> None:
    outcome = runner().call("process_refund", REFUND_5004)
    assert outcome.denied is True
    assert "Call get_customer first" in outcome.reason
    assert refund_tools.REFUNDS == []


def test_the_gate_reads_the_new_result_of_get_customer() -> None:
    """get_customer returns orderIds now. The gate still finds the ID."""
    one = runner()
    customer = one.call("get_customer", {"email": DAVID})
    assert customer.data["orderIds"] == [5003, 5004]
    refund = one.call("process_refund", REFUND_5004)
    assert refund.denied is False
    assert refund.data["status"] == "Refunded"  # one format, by the hook
    assert refund.changed is True
    assert [item["amount"] for item in refund_tools.REFUNDS] == [59.00]


def test_the_limit_hook_still_stops_a_refund_above_500_dollars() -> None:
    one = runner()
    one.call("get_customer", {"email": MARIA})
    refund = {"order_id": 5005, "amount": 677.99, "reason": "Damaged."}
    outcome = one.call("process_refund", refund)
    assert outcome.denied is True
    assert "escalate_to_human" in outcome.reason
    assert refund_tools.REFUNDS == []


def test_a_hook_decides_before_the_tool_and_the_tool_after_it() -> None:
    """The order of the two layers: the hooks, then the tool's own rules."""
    one = runner()
    refund = {"order_id": 5008, "amount": 24.99, "reason": "Broken."}
    before = one.call("process_refund", refund)
    assert before.denied is True  # the gate: no customer yet
    one.call("get_customer", {"email": "kenji.tanaka@example.com"})
    after = one.call("process_refund", refund)
    assert after.denied is False  # the hooks let it pass
    assert after.data["errorCategory"] == "business"  # the tool says no
    assert after.changed is False  # the format hook leaves an error alone
    assert refund_tools.REFUNDS == []


def test_a_failed_lookup_does_not_open_the_gate() -> None:
    one = runner()
    service.time_out("get_customer", times=1)
    failed = one.call("get_customer", {"email": DAVID})
    assert failed.data["errorCategory"] == "transient"
    outcome = one.call("process_refund", REFUND_5004)
    assert outcome.denied is True  # no customer was verified


def test_the_demo_shows_each_kind_of_failure_and_the_empty_result(
    capsys,
) -> None:
    demo.main()
    out = capsys.readouterr().out
    assert out.startswith("Prepared tool calls. No model is called")
    for kind in ("transient", "validation", "business", "permission"):
        assert f"errorCategory: {kind}" in out
    assert out.count("isRetryable: true") == 1
    assert out.count("ERROR") == 4
    assert "david.okafor@example\"" in out  # an input the schema allows
    assert '"orderIds": []' in out
    assert "Operation failed" in out
    assert out.rstrip().endswith("Refunds that the tool recorded: []")

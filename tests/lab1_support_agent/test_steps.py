"""Tests of the written steps of lab 1, and of its scenarios.

No test here calls a model or reads a kept live run.
"""

import re
from pathlib import Path

import pytest

from eshopclaude.lab1_support_agent import show_tools
from eshopclaude.lab1_support_agent.live_run import chosen
from eshopclaude.lab1_support_agent.scenarios import (
    BY_NAME,
    SCENARIOS,
    kept_name,
)
from eshopclaude.s05_workflow_control.hook_runner import HookRunner
from eshopclaude.s06_tool_design import support_tools
from eshopclaude.s06_tool_design.ordering_service import service
from eshopclaude.s06_tool_design.support_agent import build_options

ROOT = Path(__file__).resolve().parents[2]
LAB = ROOT / "labs" / "lab1"
STEPS = {
    1: "step1_tools.md",
    2: "step2_loop.md",
    3: "step3_errors.md",
    4: "step4_hook.md",
    5: "step5_two_concerns.md",
}
PARTS = [
    "## Goal",
    "## What you build",
    "## Reference code",
    "## Check, without a key",
    "## Recorded output",
    "## Look at",
]


def step_text(step: int) -> str:
    """The text of one step file."""
    return (LAB / STEPS[step]).read_text(encoding="utf-8")


def runner(name: str) -> HookRunner:
    """One session of the agent, prepared as the scenario says."""
    BY_NAME[name].prepare(service)
    return HookRunner(build_options(), support_tools.SUPPORT_TOOLS)


@pytest.mark.parametrize("step", sorted(STEPS))
def test_a_step_file_has_its_six_parts(step) -> None:
    text = step_text(step)
    assert text.startswith(f"# Lab 1, step {step}:")
    assert "**The exercise of the guide:**" in text
    positions = [text.index(part) for part in PARTS]
    assert positions == sorted(positions)


@pytest.mark.parametrize("step", sorted(STEPS))
def test_a_step_file_names_code_that_exists(step) -> None:
    paths = re.findall(r"`((?:src|tests)/[\w/.]+\.py)`", step_text(step))
    assert paths, "A step names its reference code."
    for path in paths:
        assert (ROOT / path).is_file(), path


def test_every_scenario_is_named_in_its_step_file() -> None:
    steps = [scenario.step for scenario in SCENARIOS]
    assert steps == [2, 3, 3, 3, 3, 3, 4, 5]
    for scenario in SCENARIOS:
        name = kept_name(scenario)
        assert f"`recorded/{name}.txt`" in step_text(scenario.step)
    assert "`recorded/step1_tools.txt`" in step_text(1)


def test_the_readme_of_the_lab_lists_every_step_and_the_command() -> None:
    text = (LAB / "README.md").read_text(encoding="utf-8")
    for file_name in STEPS.values():
        assert f"`{file_name}`" in text
    assert "python -m eshopclaude.lab1_support_agent.live_run" in text
    assert "lab1-support-agent" in text


def test_the_output_of_step_1_is_kept_and_is_current() -> None:
    kept = show_tools.KEPT.read_text(encoding="utf-8")
    assert kept == show_tools.tools_text()
    for tool in support_tools.SUPPORT_TOOLS:
        assert f"Tool: mcp__ordering__{tool.name}" in kept


def test_the_command_line_chooses_all_runs_a_step_or_one_run() -> None:
    assert len(chosen([])) == 8
    assert [one.name for one in chosen(["step3"])] == [
        "transient",
        "validation",
        "business",
        "permission",
        "no_orders",
    ]
    assert [one.name for one in chosen(["over_limit"])] == ["over_limit"]
    assert chosen(["step9"]) == []


# What each scenario prepares, proved with prepared calls


def test_transient_the_first_order_lookup_times_out_and_the_next_answers(
) -> None:
    one = runner("transient")
    first = one.call("lookup_order", {"order_id": 5001})
    assert first.data["errorCategory"] == "transient"
    assert first.data["isRetryable"] is True
    again = one.call("lookup_order", {"order_id": 5001})
    assert again.data["order"]["status"] == "Shipped"


def test_validation_the_email_of_the_message_is_not_valid() -> None:
    assert "david.okafor@example." in BY_NAME["validation"].question
    one = runner("validation")
    outcome = one.call("get_customer", {"email": "david.okafor@example"})
    assert outcome.data["errorCategory"] == "validation"


def test_business_the_policy_refuses_the_refund_of_order_5007() -> None:
    one = runner("business")
    one.call("get_customer", {"email": "kenji.tanaka@example.com"})
    refund = {"order_id": 5007, "amount": 89.00, "reason": "Broken key."}
    outcome = one.call("process_refund", refund)
    assert outcome.denied is False  # the hooks let it pass
    assert outcome.data["errorCategory"] == "business"
    assert outcome.data["policyPoint"] == 1


def test_permission_the_agent_cannot_refund_and_can_hand_over() -> None:
    one = runner("permission")
    one.call("get_customer", {"email": "david.okafor@example.com"})
    refund = {"order_id": 5004, "amount": 59.00, "reason": "Broken."}
    outcome = one.call("process_refund", refund)
    assert outcome.data["errorCategory"] == "permission"
    summary = {
        "customer_id": "buyer-1002",
        "root_cause": "The webcam of order 5004 arrived broken.",
        "refund_amount": 59.00,
        "recommended_action": "Refund 59.00 USD.",
    }
    ticket = one.call("escalate_to_human", summary)
    assert ticket.data["status"] == "Open"


def test_no_orders_the_customer_of_the_message_has_an_empty_list() -> None:
    one = runner("no_orders")
    outcome = one.call("get_customer", {"email": "lena.novak@example.com"})
    assert outcome.data["orderIds"] == []
    assert "errorCategory" not in outcome.data


def test_over_limit_the_hook_denies_the_refund_of_order_5005() -> None:
    one = runner("over_limit")
    one.call("get_customer", {"email": "maria.rossi@example.com"})
    refund = {"order_id": 5005, "amount": 677.99, "reason": "Damaged."}
    outcome = one.call("process_refund", refund)
    assert outcome.denied is True
    assert "escalate_to_human" in outcome.reason


def test_two_concerns_one_order_is_on_its_way_and_one_is_too_old() -> None:
    one = runner("two_concerns")
    customer = one.call("get_customer", {"email": "kenji.tanaka@example.com"})
    assert customer.data["orderIds"] == [5007, 5008]
    assert one.call("lookup_order", {"order_id": 5008}).data["order"][
        "status"
    ] == "Shipped"
    refund = {"order_id": 5007, "amount": 89.00, "reason": "Broken key."}
    assert one.call("process_refund", refund).data["policyPoint"] == 1

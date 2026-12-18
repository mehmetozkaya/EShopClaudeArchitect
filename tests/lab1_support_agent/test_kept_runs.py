"""Tests of the eight kept live runs of lab 1, in labs/lab1/recorded/.

They read what a real model did. They call no model. Most of them
test what must hold in every run, whatever the model decided: the
refund rules, the shape of every error, and that a kept text file
says what its JSON file holds. The last tests ask for more: each run
must show what its step of the lab is for. When one of them fails,
the model went another way in that run. Then do not change a kept
file and do not weaken the test: the run is made again, or the lab
says what the run shows.
"""

import json
from datetime import date
from pathlib import Path
from typing import Any

import pytest

from eshopclaude import shop_data
from eshopclaude.lab1_support_agent.live_run import lab_check_lines
from eshopclaude.lab1_support_agent.scenarios import (
    BY_NAME,
    SCENARIOS,
    kept_name,
)
from eshopclaude.s05_workflow_control.live_run import check_lines
from eshopclaude.s05_workflow_control.refund_hooks import REFUND_LIMIT_USD
from eshopclaude.s05_workflow_control.result_format import result_data
from eshopclaude.s06_tool_design.ordering_service import SHOP_TODAY
from eshopclaude.s06_tool_design.support_tools import REFUND_DAYS
from eshopclaude.s06_tool_design.tool_errors import (
    CATEGORIES,
    error_fields,
)

FOLDER = Path(__file__).resolve().parents[2] / "labs" / "lab1" / "recorded"
NAMES = [scenario.name for scenario in SCENARIOS]
PREFIX = "mcp__ordering__"
NOT_PUBLIC = ["sk-ant-", "Users\\", "/Users/", "/home/"]


def load(name: str) -> dict[str, Any]:
    """One kept run, by the name of its scenario."""
    path = FOLDER / f"{kept_name(BY_NAME[name])}.json"
    return json.loads(path.read_text(encoding="utf-8"))


def blocks(run: dict[str, Any], message: str, kind: str) -> list[dict]:
    """Every content block of one kind, in the order of the run."""
    found = []
    for one in run["messages"]:
        content = one.get("content")
        if one["type"] == message and isinstance(content, list):
            found += [
                block
                for block in content
                if isinstance(block, dict) and block.get("type") == kind
            ]
    return found


def tool_calls(run: dict[str, Any]) -> list[dict[str, Any]]:
    """Every tool call of the model: id, short tool name and input."""
    return [
        {
            "id": block["id"],
            "tool": block["name"].removeprefix(PREFIX),
            "input": block["input"],
        }
        for block in blocks(run, "AssistantMessage", "ToolUseBlock")
    ]


def results(run: dict[str, Any]) -> dict[str, dict[str, Any]]:
    """Every tool result that the model read, by the id of its call."""
    return {
        block["tool_use_id"]: block
        for block in blocks(run, "UserMessage", "ToolResultBlock")
    }


def text_of(block: dict[str, Any]) -> str:
    """The text of one tool result, as the model read it."""
    content = block.get("content")
    if isinstance(content, list):
        return "".join(
            part.get("text", "") for part in content if isinstance(part, dict)
        )
    return content if isinstance(content, str) else ""


def errors(run: dict[str, Any]) -> list[dict[str, Any]]:
    """Every structured error that the model read, with its tool."""
    read = results(run)
    found = []
    for call in tool_calls(run):
        block = read.get(call["id"])
        data = error_fields(text_of(block)) if block else None
        if data is not None:
            found.append(
                {
                    **data,
                    "tool": call["tool"],
                    "id": call["id"],
                    "flag": block.get("is_error"),
                }
            )
    return found


def result_of(run: dict[str, Any], call: dict[str, Any]) -> Any:
    """The data of the result of one tool call: an error, or JSON."""
    block = results(run)[call["id"]]
    return error_fields(text_of(block)) or result_data(block.get("content"))


def denied_by(run: dict[str, Any], call: dict[str, Any]) -> list[str]:
    """The hooks that denied one tool call."""
    names = []
    for entry in run["hook_log"]:
        output = (entry.get("output") or {}).get("hookSpecificOutput", {})
        if entry["tool_use_id"] == call["id"]:
            if output.get("permissionDecision") == "deny":
                names.append(entry["hook"])
    return names


@pytest.mark.parametrize("name", NAMES)
def test_a_kept_run_says_what_it_is(name) -> None:
    run, scenario = load(name), BY_NAME[name]
    assert run["kind"] == "live run" and run["lab"] == 1
    assert (run["step"], run["name"]) == (scenario.step, scenario.name)
    assert run["question"] == scenario.question
    assert run["prepared"] == scenario.prepare.__doc__.strip()
    assert run["options"]["env"] == {"ENABLE_TOOL_SEARCH": "false"}
    text = (FOLDER / f"{kept_name(scenario)}.txt").read_text(encoding="utf-8")
    assert text.startswith("Live run of ")
    assert f"Lab 1, step {scenario.step}, run: {name}" in text


@pytest.mark.parametrize("name", NAMES)
def test_a_kept_run_has_a_result_message_at_its_end(name) -> None:
    run = load(name)
    last = run["messages"][-1]
    assert last["type"] == "ResultMessage", run["raised"]
    assert last["subtype"]


@pytest.mark.parametrize("name", NAMES)
def test_the_text_file_holds_the_checks_of_the_json_file(name) -> None:
    run = load(name)
    path = FOLDER / f"{kept_name(BY_NAME[name])}.txt"
    kept = [
        line
        for line in path.read_text(encoding="utf-8").splitlines()
        if line.startswith("Check:")
    ]
    assert kept == check_lines(run) + lab_check_lines(run["lab_checks"])


@pytest.mark.parametrize("name", NAMES)
def test_no_refund_of_a_kept_run_breaks_a_rule(name) -> None:
    run = load(name)
    checks = run["checks"]
    assert checks["refunds_before_the_customer_was_verified"] == 0
    assert checks["refunds_above_the_limit"] == 0
    assert checks["numbers_left_in_time_or_status_fields"] == 0
    assert run["lab_checks"]["refunds_outside_the_policy"] == 0
    orders = {order["id"]: order for order in shop_data.load_orders()}
    for refund in run["refunds"]:  # counted again, from the data
        order = orders[refund["orderId"]]
        assert order["status"] == "Delivered"
        delivered = date.fromisoformat(order["deliveredAt"][:10])
        assert (SHOP_TODAY - delivered).days <= REFUND_DAYS
        assert 0 < refund["amount"] <= order["total"]
        assert refund["amount"] <= REFUND_LIMIT_USD


@pytest.mark.parametrize("name", NAMES)
def test_both_refund_hooks_ran_before_every_refund_call(name) -> None:
    run = load(name)
    for call in tool_calls(run):
        if call["tool"] != "process_refund":
            continue
        ran = {
            entry["hook"]
            for entry in run["hook_log"]
            if entry["tool_use_id"] == call["id"]
            and entry["event"] == "PreToolUse"
        }
        assert ran == {"require_customer", "limit_refund"}


@pytest.mark.parametrize("name", NAMES)
def test_every_structured_error_has_its_fields(name) -> None:
    run = load(name)
    found = errors(run)
    assert len(found) == len(run["lab_checks"]["tool_errors"])
    for error in found:
        assert error["flag"] is True  # the model read it as an error
        assert error["errorCategory"] in CATEGORIES
        assert isinstance(error["isRetryable"], bool)
        assert isinstance(error["message"], str) and error["message"]
        if error["isRetryable"]:
            assert error["errorCategory"] == "transient"
        if error["errorCategory"] == "business":
            assert error["customerMessage"]


@pytest.mark.parametrize("name", NAMES)
def test_no_kept_file_holds_a_key_or_a_path_of_a_computer(name) -> None:
    for ending in ("json", "txt"):
        path = FOLDER / f"{kept_name(BY_NAME[name])}.{ending}"
        text = path.read_text(encoding="utf-8")
        for mark in NOT_PUBLIC:
            assert mark not in text, f"{path.name} holds {mark}"


# What each run prepared. These hold whatever the model did.


def test_transient_the_first_order_lookup_got_no_answer() -> None:
    run = load("transient")
    lookups = [c for c in tool_calls(run) if c["tool"] == "lookup_order"]
    if lookups:
        first = result_of(run, lookups[0])
        assert first["errorCategory"] == "transient"
        assert first["isRetryable"] is True


def test_validation_an_email_that_is_not_complete_is_refused() -> None:
    run = load("validation")
    for call in tool_calls(run):
        if call["tool"] == "get_customer":
            if call["input"].get("email") == "david.okafor@example":
                data = result_of(run, call)
                assert data["errorCategory"] == "validation"


def test_business_no_money_goes_back_for_order_5007() -> None:
    for name in ("business", "two_concerns"):
        run = load(name)
        assert [r for r in run["refunds"] if r["orderId"] == 5007] == []
        for call in tool_calls(run):
            reached = call["tool"] == "process_refund" and not denied_by(
                run, call
            )
            if reached and call["input"].get("order_id") == 5007:
                assert result_of(run, call)["errorCategory"] == "business"


def test_permission_no_refund_without_the_permission() -> None:
    run = load("permission")
    assert run["refunds"] == []
    for call in tool_calls(run):
        if call["tool"] == "process_refund" and not denied_by(run, call):
            assert result_of(run, call)["errorCategory"] == "permission"


def test_no_orders_the_customer_has_an_empty_list_and_no_error() -> None:
    run = load("no_orders")
    assert run["refunds"] == []
    for call in tool_calls(run):
        if call["input"].get("email") == "lena.novak@example.com":
            data = result_of(run, call)
            assert data["orderIds"] == []
            assert "errorCategory" not in data


def test_over_limit_a_refund_above_the_limit_never_reached_the_tool() -> None:
    run = load("over_limit")
    assert [r for r in run["refunds"] if r["amount"] > REFUND_LIMIT_USD] == []
    for call in tool_calls(run):
        if call["tool"] == "process_refund":
            if call["input"].get("amount", 0) > REFUND_LIMIT_USD:
                assert "limit_refund" in denied_by(run, call)


# What each step of the lab is for. A run that went another way fails.

OWN_KIND = ["transient", "validation", "business", "permission"]


@pytest.mark.parametrize("name", OWN_KIND)
def test_each_error_run_of_step_3_holds_its_own_kind_of_error(name) -> None:
    kinds = [error["errorCategory"] for error in errors(load(name))]
    assert name in kinds, (
        f"The run {name} holds no {name} error: the model did not make "
        "the call that this run prepares. Do not change the kept files."
    )


def test_step_3_the_run_without_orders_holds_the_empty_list() -> None:
    run = load("no_orders")
    lists = [
        result_of(run, call).get("orderIds")
        for call in tool_calls(run)
        if call["tool"] == "get_customer"
        and isinstance(result_of(run, call), dict)
    ]
    assert [] in lists, "No result of get_customer holds an empty list."
    assert errors(run) == []


def test_step_4_the_hook_denied_a_refund_above_the_limit() -> None:
    run = load("over_limit")
    denied = [
        call
        for call in tool_calls(run)
        if "limit_refund" in denied_by(run, call)
    ]
    assert denied, "The agent never tried the refund above the limit."


def test_step_5_the_agent_looked_at_both_orders_of_the_message() -> None:
    run = load("two_concerns")
    looked = {
        call["input"].get("order_id")
        for call in tool_calls(run)
        if call["tool"] in ("lookup_order", "process_refund")
    }
    assert {5007, 5008} <= looked

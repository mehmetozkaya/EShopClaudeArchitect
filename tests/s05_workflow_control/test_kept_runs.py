"""Tests of the two kept live runs in live/s05-hooks/.

They read what a real model did. They call no model. They test what
must hold in every run, whatever the model decided: the two refund
rules, and one format for the tool results.
"""

import json
from pathlib import Path
from typing import Any

import pytest

from eshopclaude.s05_workflow_control.refund_hooks import REFUND_LIMIT_USD
from eshopclaude.s05_workflow_control.result_format import (
    is_number,
    result_data,
)

FOLDER = Path(__file__).resolve().parents[2] / "live" / "s05-hooks"
NAMES = ["wrong_prompt", "over_limit"]
FIELDS = ["customer_id", "root_cause", "refund_amount", "recommended_action"]


def load(name: str) -> dict[str, Any]:
    """One kept run."""
    path = FOLDER / f"{name}.json"
    return json.loads(path.read_text(encoding="utf-8"))


def decision(entry: dict[str, Any]) -> str | None:
    """The permission decision of one entry of the hook log."""
    specific = (entry.get("output") or {}).get("hookSpecificOutput", {})
    return specific.get("permissionDecision")


def numbers_left(value: Any, key: str = "") -> int:
    """How many time or status fields still hold a number."""
    if isinstance(value, dict):
        return sum(numbers_left(item, name) for name, item in value.items())
    if isinstance(value, list):
        return sum(numbers_left(item, key) for item in value)
    if is_number(value) and (key.endswith("At") or key == "status"):
        return 1
    return 0


def tool_results(run: dict[str, Any]) -> list[dict[str, Any]]:
    """Every tool result that the model read."""
    found = []
    for message in run["messages"]:
        content = message.get("content")
        if message["type"] == "UserMessage" and isinstance(content, list):
            for block in content:
                if isinstance(block, dict):
                    if block.get("type") == "ToolResultBlock":
                        found.append(block)
    return found


def refund_calls(run: dict[str, Any]) -> list[str]:
    """The id of every call of process_refund that the model made."""
    ids = []
    for message in run["messages"]:
        content = message.get("content")
        if message["type"] != "AssistantMessage":
            continue
        for block in content if isinstance(content, list) else []:
            if isinstance(block, dict) and block.get("type") == "ToolUseBlock":
                if block["name"].endswith("__process_refund"):
                    ids.append(block["id"])
    return ids


@pytest.mark.parametrize("name", NAMES)
def test_kept_run_names_date_model_and_command(name):
    run = load(name)
    assert run["kind"] == "live run"
    assert run["name"] == name
    assert run["date"]
    assert run["model"]
    assert run["command"]


@pytest.mark.parametrize("name", NAMES)
def test_kept_run_ends_with_a_result(name):
    results = [
        message
        for message in load(name)["messages"]
        if message["type"] == "ResultMessage"
    ]
    assert results, "The run has no ResultMessage."
    assert results[-1]["subtype"] == "success"


@pytest.mark.parametrize("name", NAMES)
def test_kept_run_the_hooks_ran_inside_the_real_run(name):
    events = {entry["event"] for entry in load(name)["hook_log"]}
    assert "PostToolUse" in events
    for entry in load(name)["hook_log"]:
        assert "raised" not in entry, entry


def test_kept_runs_the_agent_tried_a_refund_at_least_once():
    calls = [call for name in NAMES for call in refund_calls(load(name))]
    assert calls, "No run holds a call of process_refund."


@pytest.mark.parametrize("name", NAMES)
def test_kept_run_both_hooks_ran_before_every_refund_call(name):
    run = load(name)
    for call_id in refund_calls(run):
        ran = {
            entry["hook"]
            for entry in run["hook_log"]
            if entry["tool_use_id"] == call_id
            and entry["event"] == "PreToolUse"
        }
        assert ran == {"require_customer", "limit_refund"}, call_id


@pytest.mark.parametrize("name", NAMES)
def test_kept_run_no_refund_ran_before_the_customer_was_verified(name):
    run = load(name)
    verified = False
    for entry in run["hook_log"]:
        if entry["hook"] == "remember_customer":
            found = result_data(entry.get("tool_response"))
            verified = verified or bool(found and found.get("found"))
        ran = entry["event"] == "PostToolUse"
        if ran and entry["tool"] == "process_refund":
            assert verified, "A refund ran before get_customer."
    assert run["checks"]["refunds_before_the_customer_was_verified"] == 0


@pytest.mark.parametrize("name", NAMES)
def test_kept_run_no_refund_above_the_limit_was_recorded(name):
    for refund in load(name)["refunds"]:
        assert refund["amount"] <= REFUND_LIMIT_USD


@pytest.mark.parametrize("name", NAMES)
def test_kept_run_every_refund_call_above_the_limit_was_denied(name):
    log = load(name)["hook_log"]
    for entry in log:
        if entry["hook"] != "limit_refund":
            continue
        if entry["tool_input"]["amount"] > REFUND_LIMIT_USD:
            assert decision(entry) == "deny"


@pytest.mark.parametrize("name", NAMES)
def test_kept_run_a_denied_call_never_reached_the_tool(name):
    log = load(name)["hook_log"]
    denied = {
        entry["tool_use_id"] for entry in log if decision(entry) == "deny"
    }
    ran = {
        entry["tool_use_id"]
        for entry in log
        if entry["event"] == "PostToolUse"
    }
    assert not denied & ran


@pytest.mark.parametrize("name", NAMES)
def test_kept_run_the_model_read_every_result_in_one_format(name):
    for block in tool_results(load(name)):
        content = block.get("content")
        if isinstance(content, list):
            content = "".join(
                part.get("text", "")
                for part in content
                if isinstance(part, dict)
            )
        assert numbers_left(result_data(content)) == 0, content


@pytest.mark.parametrize("name", NAMES)
def test_kept_run_every_handoff_has_the_four_fields(name):
    for ticket in load(name)["escalations"]:
        assert list(ticket["summary"]) == FIELDS
        assert ticket["summary"]["customer_id"].startswith("buyer-")
        assert ticket["summary"]["root_cause"].strip()
        assert ticket["summary"]["recommended_action"].strip()


@pytest.mark.parametrize("name", NAMES)
def test_kept_run_holds_no_path_of_the_computer(name):
    text = (FOLDER / f"{name}.json").read_text(encoding="utf-8")
    for word in ("transcript_path", '"cwd"', "Users\\\\", "/Users/", "/home/"):
        assert word not in text

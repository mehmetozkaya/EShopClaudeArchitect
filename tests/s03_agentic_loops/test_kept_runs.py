"""Tests of the kept live runs in live/s03-sdk-agent/.

They read what a real model did. They call no model.
"""

import json
from pathlib import Path
from typing import Any

FOLDER = Path(__file__).resolve().parents[2] / "live" / "s03-sdk-agent"


def load(name: str) -> dict[str, Any]:
    """One kept run."""
    return json.loads((FOLDER / name).read_text(encoding="utf-8"))


def last_result(run: dict[str, Any]) -> dict[str, Any]:
    """The last message of the run with the type ResultMessage."""
    results = [
        message
        for message in run["messages"]
        if message["type"] == "ResultMessage"
    ]
    assert results, "The run has no ResultMessage."
    return results[-1]


def tool_call_names(run: dict[str, Any]) -> list[str]:
    """The names of every tool call of the run, in order."""
    return [
        block["name"]
        for message in run["messages"]
        if message["type"] == "AssistantMessage"
        for block in message["content"]
        if block["type"] == "ToolUseBlock"
    ]


def test_kept_run_of_the_order_question_names_date_model_and_command():
    run = load("order_question.json")
    assert run["kind"] == "live run"
    assert run["date"]
    assert run["model"]
    assert run["command"]


def test_kept_run_of_the_order_question_ends_with_a_success_result():
    run = load("order_question.json")
    assert last_result(run)["subtype"] == "success"
    assert run["raised"] is None


def test_kept_run_of_the_order_question_calls_lookup_order_by_its_full_name():
    run = load("order_question.json")
    assert "mcp__ordering__lookup_order" in tool_call_names(run)


def test_kept_run_with_turn_limit_one_ends_with_error_max_turns():
    run = load("turn_limit.json")
    assert last_result(run)["subtype"] == "error_max_turns"

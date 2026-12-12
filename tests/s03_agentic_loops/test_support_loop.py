"""Tests of the support loop of section 3, with the model as a script."""

import json
from pathlib import Path
from typing import Any

import pytest

from eshopclaude.scripted_model import ScriptedModel
from eshopclaude.s03_agentic_loops.loop import (
    LoopLimitReached,
    run_support_loop,
)
from eshopclaude.s03_agentic_loops.tools import TOOLS
from eshopclaude.s03_agentic_loops.wrong_loop import run_wrong_loop

PREPARED = Path(__file__).parent / "prepared" / "where_is_my_order.json"
USER_MESSAGE = (
    "Hi, I am Anna Keller, anna.keller@example.com. "
    "Where is my order 5001?"
)


def response(content: list[dict[str, Any]], stop_reason: str) -> dict:
    """One short response in the JSON shape of the API."""
    return {
        "id": "msg_test",
        "type": "message",
        "role": "assistant",
        "model": "claude-opus-5-5",
        "content": content,
        "stop_reason": stop_reason,
        "stop_sequence": None,
        "usage": {"input_tokens": 0, "output_tokens": 0},
    }


def test_correct_loop_ends_on_end_turn_after_two_tool_turns() -> None:
    model = ScriptedModel.load(PREPARED)
    result = run_support_loop(model.create, USER_MESSAGE)
    assert result.completed
    assert result.response.stop_reason == "end_turn"
    assert result.tool_turns == 2
    assert len(model.requests) == 3


def test_history_alternates_user_and_assistant() -> None:
    model = ScriptedModel.load(PREPARED)
    result = run_support_loop(model.create, USER_MESSAGE)
    roles = [message["role"] for message in result.messages]
    assert roles == [
        "user", "assistant", "user", "assistant", "user", "assistant",
    ]


def test_tool_results_answer_each_tool_use_with_same_id() -> None:
    model = ScriptedModel.load(PREPARED)
    messages = run_support_loop(model.create, USER_MESSAGE).messages
    for index in (2, 4):
        results = messages[index]["content"]
        tool_uses = [
            block for block in messages[index - 1]["content"]
            if block.type == "tool_use"
        ]
        assert all(item["type"] == "tool_result" for item in results)
        assert [item["tool_use_id"] for item in results] == [
            block.id for block in tool_uses
        ]
    first = json.loads(messages[2]["content"][0]["content"])
    second = json.loads(messages[4]["content"][0]["content"])
    assert first["customer"]["buyerId"] == "buyer-1001"
    assert second["order"]["status"] == "Shipped"


def test_second_request_holds_first_tool_result() -> None:
    model = ScriptedModel.load(PREPARED)
    run_support_loop(model.create, USER_MESSAGE)
    last_message = model.requests[1]["messages"][-1]
    assert last_message["role"] == "user"
    block = last_message["content"][0]
    assert block["tool_use_id"] == "toolu_prepared_01"
    assert "buyer-1001" in block["content"]


def test_max_tokens_ends_loop_without_completing() -> None:
    text = {"type": "text", "text": "Your order 5001 was"}
    model = ScriptedModel([response([text], "max_tokens")])
    result = run_support_loop(model.create, USER_MESSAGE)
    assert not result.completed
    assert result.tool_turns == 0
    assert len(model.requests) == 1


def test_endless_tool_requests_reach_safety_limit() -> None:
    tool_use = {
        "type": "tool_use",
        "id": "toolu_again",
        "name": "lookup_order",
        "input": {"order_id": 5001},
    }
    model = ScriptedModel([response([tool_use], "tool_use")] * 10)
    with pytest.raises(LoopLimitReached):
        run_support_loop(model.create, USER_MESSAGE, max_tool_turns=3)


def test_wrong_loop_stops_at_first_text_without_tools() -> None:
    model = ScriptedModel.load(PREPARED)
    result = run_wrong_loop(model.create, USER_MESSAGE)
    assert len(model.requests) == 1
    assert result.tool_turns == 0
    assert "shipped" not in result.answer.lower()


def test_tool_definitions_have_description_and_schema() -> None:
    assert len(TOOLS) == 2
    for tool in TOOLS:
        assert tool["name"]
        sentences = [
            part for part in tool["description"].split(".")
            if part.strip()
        ]
        assert len(sentences) >= 3
        schema = tool["input_schema"]
        assert schema["required"]
        for field in schema["required"]:
            assert field in schema["properties"]


def test_cut_off_tool_call_at_max_tokens_runs_no_tool() -> None:
    tool_use = {
        "type": "tool_use",
        "id": "toolu_cut_off",
        "name": "lookup_order",
        "input": {"order_id": 5001},
    }
    model = ScriptedModel([response([tool_use], "max_tokens")])
    result = run_support_loop(model.create, USER_MESSAGE)
    assert not result.completed
    assert result.tool_turns == 0
    assert len(result.messages) == 2
    assert len(model.requests) == 1


def test_failing_tool_gets_error_result_and_loop_goes_on() -> None:
    tool_use = {
        "type": "tool_use",
        "id": "toolu_unknown",
        "name": "cancel_order",
        "input": {"order_id": 5001},
    }
    text = {"type": "text", "text": "I cannot cancel orders."}
    model = ScriptedModel([
        response([tool_use], "tool_use"),
        response([text], "end_turn"),
    ])
    result = run_support_loop(model.create, USER_MESSAGE)
    results = result.messages[2]["content"]
    assert len(results) == 1
    assert results[0]["tool_use_id"] == "toolu_unknown"
    assert results[0]["is_error"] is True
    assert result.completed
    assert len(model.requests) == 2


def test_wrong_loop_runs_tools_until_first_text() -> None:
    get_customer = {
        "type": "tool_use",
        "id": "toolu_customer",
        "name": "get_customer",
        "input": {"email": "anna.keller@example.com"},
    }
    text = {"type": "text", "text": "Let me look up your order."}
    lookup_order = {
        "type": "tool_use",
        "id": "toolu_order",
        "name": "lookup_order",
        "input": {"order_id": 5001},
    }
    model = ScriptedModel([
        response([get_customer], "tool_use"),
        response([text, lookup_order], "tool_use"),
    ])
    result = run_wrong_loop(model.create, USER_MESSAGE)
    assert result.tool_turns == 1
    assert len(model.requests) == 2
    last = result.messages[-1]
    assert last["role"] == "assistant"
    assert any(
        block.type == "tool_use" and block.id == "toolu_order"
        for block in last["content"]
    )

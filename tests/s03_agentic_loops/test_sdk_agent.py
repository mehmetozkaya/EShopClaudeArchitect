"""Tests of the support agent with the Agent SDK. No test calls a model."""

import asyncio
import json
from typing import Any

from eshopclaude.s03_agentic_loops.loop import SYSTEM_PROMPT
from eshopclaude.s03_agentic_loops.sdk_agent import build_options
from eshopclaude.s03_agentic_loops.sdk_tools import (
    get_customer_tool,
    lookup_order_tool,
)
from eshopclaude.s03_agentic_loops.tools import TOOLS


def call(sdk_tool: Any, args: dict[str, Any]) -> dict[str, Any]:
    """Run the async handler of an SDK tool and return its result."""
    return asyncio.run(sdk_tool.handler(args))


def only_json(result: dict[str, Any]) -> dict[str, Any]:
    """The JSON of the one text block of a tool result."""
    assert len(result["content"]) == 1
    block = result["content"][0]
    assert block["type"] == "text"
    return json.loads(block["text"])


def test_sdk_tools_reuse_the_definitions_of_tools():
    for sdk_tool, definition in zip(
        [get_customer_tool, lookup_order_tool], TOOLS
    ):
        assert sdk_tool.name == definition["name"]
        assert sdk_tool.description == definition["description"]
        assert sdk_tool.input_schema == definition["input_schema"]


def test_get_customer_tool_returns_the_buyer_id():
    result = call(get_customer_tool, {"email": "anna.keller@example.com"})
    assert only_json(result)["customer"]["buyerId"] == "buyer-1001"


def test_lookup_order_tool_returns_the_status():
    result = call(lookup_order_tool, {"order_id": 5001})
    assert only_json(result)["order"]["status"] == "Shipped"


def test_options_hold_one_mcp_server_named_ordering():
    assert list(build_options().mcp_servers) == ["ordering"]


def test_options_have_no_built_in_tool_and_pre_approve_two_tools():
    options = build_options()
    assert options.tools == []
    assert sorted(options.allowed_tools) == [
        "mcp__ordering__get_customer",
        "mcp__ordering__lookup_order",
    ]
    assert options.permission_mode == "dontAsk"


def test_options_hold_the_system_prompt_and_the_turn_limit():
    options = build_options()
    assert options.system_prompt == SYSTEM_PROMPT
    assert options.max_turns == 8
    assert build_options(1).max_turns == 1

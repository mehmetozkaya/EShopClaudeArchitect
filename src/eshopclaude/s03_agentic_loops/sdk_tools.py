"""The two tools of the support agent, as tools of the Claude Agent SDK.

They reuse the name, the description and the input schema of the
definitions in tools.py: the same tools, one definition. One MCP
server holds both, and it runs inside the program.
"""

import json
from typing import Any

from claude_agent_sdk import create_sdk_mcp_server, tool

from eshopclaude.s03_agentic_loops.tools import (
    TOOLS,
    get_customer,
    lookup_order,
)

DEFINITIONS = {definition["name"]: definition for definition in TOOLS}
SERVER_NAME = "ordering"


def _text_result(result: dict[str, Any]) -> dict[str, Any]:
    """Wrap a result as one text block of JSON."""
    return {"content": [{"type": "text", "text": json.dumps(result)}]}


@tool(
    DEFINITIONS["get_customer"]["name"],
    DEFINITIONS["get_customer"]["description"],
    DEFINITIONS["get_customer"]["input_schema"],
)
async def get_customer_tool(args: dict[str, Any]) -> dict[str, Any]:
    """Find one customer by email."""
    return _text_result(get_customer(args["email"]))


@tool(
    DEFINITIONS["lookup_order"]["name"],
    DEFINITIONS["lookup_order"]["description"],
    DEFINITIONS["lookup_order"]["input_schema"],
)
async def lookup_order_tool(args: dict[str, Any]) -> dict[str, Any]:
    """Find one order by its order number."""
    return _text_result(lookup_order(args["order_id"]))


ordering_server = create_sdk_mcp_server(
    name=SERVER_NAME,
    version="1.0.0",
    tools=[get_customer_tool, lookup_order_tool],
)

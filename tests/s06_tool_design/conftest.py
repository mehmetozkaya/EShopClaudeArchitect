"""Shared set-up of the tests of Section 6. No test calls a model."""

import asyncio
from typing import Any

import pytest

from eshopclaude.s05_workflow_control import refund_tools
from eshopclaude.s06_tool_design import support_tools
from eshopclaude.s06_tool_design.ordering_service import service
from eshopclaude.s06_tool_design.tool_errors import is_error, result_json

FIXED_TIME = 1796722200  # 2026-12-08T09:30:00Z
TOOLS = {tool.name: tool for tool in support_tools.SUPPORT_TOOLS}


@pytest.fixture(autouse=True)
def clean_start(monkeypatch):
    """Every test starts with a service that answers, and no refund."""
    service.reset()
    refund_tools.REFUNDS.clear()
    refund_tools.ESCALATIONS.clear()
    monkeypatch.setattr(refund_tools, "clock", lambda: FIXED_TIME)
    yield
    service.reset()
    refund_tools.REFUNDS.clear()
    refund_tools.ESCALATIONS.clear()


@pytest.fixture
def call():
    """Call the handler of one tool directly.

    In a run the SDK first checks the input against the schema of the
    tool. An input of the wrong type never reaches the handler there.
    """

    def run(name: str, tool_input: dict[str, Any]) -> tuple[bool, Any]:
        result = asyncio.run(TOOLS[name].handler(dict(tool_input)))
        return is_error(result), result_json(result)

    return run

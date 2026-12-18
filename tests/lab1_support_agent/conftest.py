"""Shared set-up of the tests of lab 1. No test calls a model."""

import pytest

from eshopclaude.s05_workflow_control import refund_tools
from eshopclaude.s06_tool_design.ordering_service import service

FIXED_TIME = 1796722200  # 2026-12-08T09:30:00Z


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

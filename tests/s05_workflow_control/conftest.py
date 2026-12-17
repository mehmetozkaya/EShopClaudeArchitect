"""Shared set-up of the tests of Section 5. No test calls a model."""

import pytest

from eshopclaude.s05_workflow_control import refund_tools

FIXED_TIME = 1796203800  # 2026-12-02T09:30:00Z


@pytest.fixture(autouse=True)
def clean_ledgers(monkeypatch):
    """Every test starts with no refund, no ticket and a fixed clock."""
    refund_tools.REFUNDS.clear()
    refund_tools.ESCALATIONS.clear()
    monkeypatch.setattr(refund_tools, "clock", lambda: FIXED_TIME)
    yield
    refund_tools.REFUNDS.clear()
    refund_tools.ESCALATIONS.clear()

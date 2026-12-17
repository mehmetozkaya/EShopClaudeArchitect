"""Tests of the kept live run in live/s04-coordinator/.

They read what a real model did. They call no model.
"""

import json
from pathlib import Path
from typing import Any

from eshopclaude.s04_coordinators.agents import AGENTS

FOLDER = Path(__file__).resolve().parents[2] / "live" / "s04-coordinator"
SUBAGENT_TOOL_NAMES = ("Agent", "Task")


def load() -> dict[str, Any]:
    """The kept run of the research question."""
    path = FOLDER / "research_question.json"
    return json.loads(path.read_text(encoding="utf-8"))


def blocks(run: dict[str, Any], kind: str) -> list[dict[str, Any]]:
    """Every content block of one kind, with the parent of its message."""
    found = []
    for message in run["messages"]:
        content = message.get("content")
        if not isinstance(content, list):
            continue
        for block in content:
            if isinstance(block, dict) and block.get("type") == kind:
                parent = message.get("parent_tool_use_id")
                found.append({**block, "parent": parent})
    return found


def subagent_calls(run: dict[str, Any]) -> list[dict[str, Any]]:
    """The calls with which the coordinator itself starts a subagent."""
    return [
        block
        for block in blocks(run, "ToolUseBlock")
        if block["name"] in SUBAGENT_TOOL_NAMES and block["parent"] is None
    ]


def test_kept_run_names_date_model_and_command():
    run = load()
    assert run["kind"] == "live run"
    assert run["date"]
    assert run["model"]
    assert run["command"]


def test_kept_run_ends_with_a_success_result():
    run = load()
    results = [
        message
        for message in run["messages"]
        if message["type"] == "ResultMessage"
    ]
    assert results, "The run has no ResultMessage."
    assert results[-1]["subtype"] == "success"
    assert run["raised"] is None


def test_kept_run_starts_both_subagents():
    kinds = [call["input"]["subagent_type"] for call in subagent_calls(load())]
    assert set(kinds) == {"catalog-searcher", "document-analyst"}


def test_kept_run_starts_both_subagents_in_one_response():
    assert load()["checks"]["started_in_one_response"] is True


def test_kept_run_gives_each_subagent_a_prompt_of_its_own():
    prompts = [call["input"]["prompt"] for call in subagent_calls(load())]
    assert all(prompt.strip() for prompt in prompts)
    assert len(set(prompts)) == len(prompts)


def test_kept_run_each_subagent_uses_only_the_tools_of_its_role():
    run = load()
    kind_of = {
        call["id"]: call["input"]["subagent_type"]
        for call in subagent_calls(run)
    }
    used = [
        block
        for block in blocks(run, "ToolUseBlock")
        if block["parent"] in kind_of
    ]
    assert used, "No subagent called a tool."
    for block in used:
        allowed = AGENTS[kind_of[block["parent"]]].tools
        assert block["name"] in allowed


def test_kept_run_each_report_comes_back_as_the_result_of_its_call():
    run = load()
    results = {
        block["tool_use_id"]: block
        for block in blocks(run, "ToolResultBlock")
        if block["parent"] is None
    }
    for call in subagent_calls(run):
        assert call["id"] in results
        assert results[call["id"]]["content"]


def test_kept_run_has_no_tool_result_with_an_error():
    run = load()
    results = blocks(run, "ToolResultBlock")
    assert results, "The run has no tool result."
    assert [block for block in results if block.get("is_error")] == []
    assert run["checks"]["tool_results_with_an_error"] == 0


def test_kept_run_the_coordinator_calls_no_research_tool_itself():
    assert load()["checks"]["tools_called_by_coordinator"] == []

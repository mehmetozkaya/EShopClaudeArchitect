"""Tests of the two kept live runs in live/s04-context-passing/.

They read what a real model did. They call no model, and they say
nothing about the words of an answer.
"""

import json
from pathlib import Path
from typing import Any

from eshopclaude.s04_coordinators.findings import load_findings
from eshopclaude.s04_coordinators.subagent_prompt import (
    WEAK_PROMPT,
    build_subagent_prompt,
    missing_from_prompt,
)

FOLDER = (
    Path(__file__).resolve().parents[2] / "live" / "s04-context-passing"
)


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


def test_kept_run_of_each_prompt_names_date_model_and_command():
    for name in ["weak_prompt.json", "full_prompt.json"]:
        run = load(name)
        assert run["kind"] == "live run"
        assert run["date"] and run["model"] and run["command"]


def test_kept_run_of_each_prompt_ends_with_a_success_result():
    for name in ["weak_prompt.json", "full_prompt.json"]:
        run = load(name)
        assert last_result(run)["subtype"] == "success"
        assert last_result(run)["result"]
        assert run["raised"] is None


def test_kept_run_of_the_weak_prompt_got_no_finding():
    run = load("weak_prompt.json")
    assert run["prompt"] == WEAK_PROMPT
    assert run["checks"]["findings_in_prompt"] == 0


def test_kept_run_of_the_full_prompt_got_every_finding():
    run = load("full_prompt.json")
    findings = load_findings()
    assert run["prompt"] == build_subagent_prompt(findings)
    assert missing_from_prompt(run["prompt"], findings) == []
    assert run["checks"]["findings_in_prompt"] == 6

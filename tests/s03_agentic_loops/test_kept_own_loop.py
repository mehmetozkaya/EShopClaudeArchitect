"""Tests of the kept live run of our own loop.

They check what the loop guarantees, and not what the model wrote.
"""

import json
from pathlib import Path

import pytest

from eshopclaude.s03_agentic_loops import live_loop

FOLDER = Path(__file__).resolve().parents[2] / "live" / "s03-own-loop"


@pytest.fixture(scope="module")
def run():
    path = FOLDER / "order_question.json"
    return json.loads(path.read_text(encoding="utf-8"))


def test_the_kept_text_is_the_text_of_the_kept_run(run):
    kept = (FOLDER / "order_question.txt").read_text(encoding="utf-8")
    assert kept == live_loop.run_to_text(run)
    assert run["kind"] == "live run"
    assert run["command"] == live_loop.COMMAND
    assert run["question"] == live_loop.QUESTION


def test_only_the_stop_reason_ended_the_kept_run(run):
    reasons = [one["stop_reason"] for one in run["responses"]]
    assert set(reasons[:-1]) == {"tool_use"}
    assert reasons[-1] == run["stop_reason"] == "end_turn"
    assert run["completed"] is True
    assert run["tool_turns"] == len(reasons) - 1


def test_every_tool_call_got_its_result_in_order(run):
    for response, results in zip(run["responses"], run["tool_results"]):
        calls = [
            block["id"] for block in response["content"]
            if block["type"] == "tool_use"
        ]
        assert calls
        assert [one["tool_use_id"] for one in results] == calls
    assert len(run["tool_results"]) == run["tool_turns"]


def test_the_kept_files_hold_no_key_and_no_path(run):
    for ending in ("json", "txt"):
        path = FOLDER / f"order_question.{ending}"
        text = path.read_text(encoding="utf-8")
        for private in ("sk-ant", "Users\\", "/home/", "/Users/"):
            assert private not in text
        assert "signature" not in text

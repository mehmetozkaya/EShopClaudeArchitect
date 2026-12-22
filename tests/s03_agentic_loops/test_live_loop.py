"""Tests of the live run of our own loop, with the model as a script.

No test here calls a model, and none needs the package anthropic.
"""

import json
import runpy
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

from eshopclaude import settings
from eshopclaude.s03_agentic_loops import live_loop
from eshopclaude.s03_agentic_loops.loop import MAX_TOKENS, run_support_loop
from eshopclaude.scripted_model import ScriptedModel

ROOT = Path(__file__).resolve().parents[2]
PREPARED = Path(__file__).parent / "prepared" / "where_is_my_order.json"
SETTINGS = ROOT / "src" / "eshopclaude" / "settings.py"
DATE = "2026-01-01T00:00:00Z"


@pytest.fixture
def scripted_run():
    """The run of live_loop.py, with prepared responses."""
    model = ScriptedModel.load(PREPARED)
    return live_loop.make_run(model.create, "0.0.0", DATE), model


def test_the_run_uses_our_own_loop_and_the_model_of_the_settings(
    scripted_run,
):
    run, model = scripted_run
    assert len(model.requests) == 3
    for request in model.requests:
        assert request["model"] == settings.MODEL
        assert request["max_tokens"] == MAX_TOKENS
    assert run["tool_turns"] == 2 and run["completed"]
    reasons = [one["stop_reason"] for one in run["responses"]]
    assert reasons == ["tool_use", "tool_use", "end_turn"]


def test_the_text_of_a_run_has_one_line_for_each_event(scripted_run):
    run, _ = scripted_run
    text = live_loop.run_to_text(run)
    lines = text.splitlines()
    starts = [
        "Live run of ", "Command: ", "Request: model=", "User: ",
        "Response 1: stop_reason=tool_use",
    ]
    for line, start in zip(lines, starts):
        assert line.startswith(start)
    assert text.count("Assistant, tool call: ") == 2
    assert text.count("Tool result: ") == 2
    assert lines[-2] == (
        "Result: stop_reason=end_turn, tool_turns=2, completed=True"
    )
    assert lines[-1].startswith("Tokens: input=")


def test_a_run_is_kept_in_two_files(scripted_run, tmp_path):
    run, _ = scripted_run
    text = live_loop.keep(run, tmp_path)
    assert (tmp_path / "order_question.txt").read_text("utf-8") == text
    kept = json.loads((tmp_path / "order_question.json").read_text("utf-8"))
    assert kept == run


def test_a_thinking_block_goes_back_unchanged():
    """The API needs the thinking blocks back as they came."""
    thinking = SimpleNamespace(type="thinking", thinking="", signature="abc")
    call = SimpleNamespace(
        type="tool_use", id="toolu_1", name="lookup_order",
        input={"order_id": 5001},
    )
    end = SimpleNamespace(type="text", text="Your order was shipped.")
    answers = [
        SimpleNamespace(stop_reason="tool_use", content=[thinking, call]),
        SimpleNamespace(stop_reason="end_turn", content=[end]),
    ]
    requests = []

    def create_message(**request):
        requests.append(list(request["messages"]))
        return answers[len(requests) - 1]

    result = run_support_loop(create_message, "Where is my order 5001?")
    assert result.answer == "Your order was shipped."
    assert requests[1][1]["content"] == [thinking, call]
    assert live_loop.block_to_dict(thinking) == {
        "type": "thinking", "content": "(not kept)",
    }


def test_without_a_key_the_run_stops(monkeypatch, capsys):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    assert live_loop.main() == 1
    assert "ANTHROPIC_API_KEY is not set" in capsys.readouterr().out


def test_without_the_package_the_run_says_what_to_install(
    monkeypatch, capsys
):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "not-a-key")
    monkeypatch.setitem(sys.modules, "anthropic", None)
    assert live_loop.main() == 1
    assert '".[live]"' in capsys.readouterr().out


@pytest.mark.parametrize(
    ("value", "model"),
    [
        (None, settings.DEFAULT_MODEL),
        ("", settings.DEFAULT_MODEL),
        ("claude-sonnet-5-6", "claude-sonnet-5-6"),
    ],
)
def test_one_variable_sets_the_model(value, model, monkeypatch):
    if value is None:
        monkeypatch.delenv("ANTHROPIC_MODEL", raising=False)
    else:
        monkeypatch.setenv("ANTHROPIC_MODEL", value)
    assert runpy.run_path(str(SETTINGS))["MODEL"] == model


def test_only_the_settings_file_names_a_model():
    named = [
        path.relative_to(ROOT).as_posix()
        for path in (ROOT / "src").rglob("*.py")
        if '"claude-opus-' in path.read_text(encoding="utf-8")
        or '"claude-sonnet-' in path.read_text(encoding="utf-8")
        or '"claude-haiku-' in path.read_text(encoding="utf-8")
    ]
    assert named == ["src/eshopclaude/settings.py"]

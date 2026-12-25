"""Tests of the script of the live runs, with prepared answers.

No test here calls a model, and none needs the package anthropic.
"""

import json
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

from eshopclaude.s12_context_escalation import compare_runs, live_run
from eshopclaude.s12_context_escalation.context_builder import split_history
from eshopclaude.s12_context_escalation.long_case import QUESTION, replay
from eshopclaude.scripted_model import ScriptedModel

PREPARED = Path(__file__).with_name("prepared_responses.json")
DATE = "2026-01-01T00:00:00Z"


@pytest.fixture
def model():
    return ScriptedModel.load(PREPARED)


@pytest.fixture
def runs(model):
    first = live_run.make_run(
        model.create, "without_facts", None, "0.0.0", DATE
    )
    second = live_run.make_run(
        model.create, "with_facts", first["summaries"], "0.0.0", DATE
    )
    return {"without_facts": first, "with_facts": second}


def test_the_first_run_writes_three_summaries_and_answers(model, runs):
    first = runs["without_facts"]
    assert len(model.requests) == 5
    assert [one["messages"] for one in first["summaries"]] == [
        "1 to 12", "13 to 24", "25 to 36",
    ]
    for number, sent in enumerate(model.requests[1:3]):
        so_far = first["summaries"][number]["text"]
        assert so_far in sent["messages"][0]["content"]
    assert first["summaries"][0]["words"] == 14
    assert "thinking" not in json.dumps(first)


def test_every_older_message_goes_into_one_summary(model, runs):
    older, _ = split_history(replay().messages)
    sent = "".join(
        one["messages"][0]["content"] for one in model.requests[:3]
    )
    for message in older:
        if isinstance(message["content"], str):
            assert sent.count(message["content"]) == 1
    assert sent.count("Tool result: ") == 8


def test_the_two_answers_get_requests_that_differ_in_the_block_only(
    model, runs
):
    without, with_block = model.requests[3], model.requests[4]
    block = replay().facts.to_text() + "\n\n"
    context = with_block["messages"][0]["content"][0]
    assert context["text"].startswith(block)
    context["text"] = context["text"][len(block):]
    assert without == with_block
    assert without["messages"][-1]["content"] == QUESTION
    assert runs["with_facts"]["summaries"] == (
        runs["without_facts"]["summaries"]
    )


def test_the_answer_builds_on_the_last_summary(runs):
    first = runs["without_facts"]
    assert first["summaries"][-1]["text"] in first["context"]
    assert first["summaries"][0]["text"] not in first["context"]


def test_a_block_with_thinking_has_no_text_and_is_left_out():
    answer = SimpleNamespace(
        model="a-prepared-model", stop_reason="end_turn",
        content=[
            SimpleNamespace(type="thinking", thinking="..."),
            SimpleNamespace(type="text", text="The answer."),
        ],
        usage=SimpleNamespace(input_tokens=1, output_tokens=2),
    )
    assert live_run.ask(lambda: answer, {})["text"] == "The answer."


def test_the_text_shows_the_summaries_the_context_and_the_answer(runs):
    runs["without_facts"]["sizes"] = {"order_full": 900, "order_trimmed": 90}
    text = live_run.run_to_text(runs["without_facts"])
    assert text.splitlines()[0] == (
        f"Live run of {DATE}, model a-prepared-model, anthropic 0.0.0"
    )
    assert "Sizes in tokens: order_full=900, order_trimmed=90" in text
    assert "--- Summary, round 3: messages 25 to 36, 22 words" in text
    assert "Then the latest 4 messages" in text
    assert "# Case facts" not in text
    text = live_run.run_to_text(runs["with_facts"])
    assert "The summary is the kept one of the run without_facts." in text
    assert "# Case facts" in text and "paid 249.00 dollars" in text


def test_the_table_counts_the_values(runs):
    lines = compare_runs.table(runs)
    rows = {line[:24].strip(): line[37:].split() for line in lines}
    assert rows["5011: paid"] == ["-", "-", "yes"]
    assert rows["5013: needed before"] == ["-", "-", "yes"]
    assert lines[-1].split() == [
        "together", "0", "of", "14", "0", "of", "14", "14", "of", "14",
    ]


def test_the_checks_name_what_is_missing(runs):
    assert live_run.check_of(runs["with_facts"]) == [
        "Check: 14 of 14 exact values stand in the answer",
        "Check: missing: none",
        "Check: amounts that the case does not have: none",
    ]
    lines = live_run.check_of(runs["without_facts"])
    assert lines[0].startswith("Check: 0 of 14")
    assert "5011: order number, 5011: ordered" in lines[1]


# What counts as the same value


@pytest.mark.parametrize("value, text, found", [
    ("2026-12-06", "ordered on 6 December 2026", True),
    ("2026-12-06", "ordered on December 6", True),
    ("2026-12-06", "ordered on 6 Dec 2026", True),
    ("2026-12-06", "ordered on 2026-12-06.", True),
    ("2026-12-06", "ordered on 26 December 2026", False),
    ("2026-12-06", "ordered on 6 November 2026", False),
    ("34.95", "you get 34.95 dollars back.", True),
    ("34.95", "you get 134.95 dollars back", False),
    ("34.95", "you get 34.955 back", False),
    ("30.00", "you get 30 dollars back", True),
    ("30.00", "you get $30.", True),
    ("30.00", "within 30 days", False),
    ("30.00", "you get 230.00 dollars", False),
    ("5011", "your order #5011:", True),
    ("5011", "the parcel 95011", False),
])
def test_a_value_counts_only_as_a_whole(value, text, found):
    assert compare_runs.stands_in(value, text) is found


def test_an_amount_that_the_case_does_not_have_is_named():
    answer = "You paid 69.90 dollars. You get 36.95 back, and 36.95 again."
    assert compare_runs.other_amounts(answer) == ["36.95"]
    assert compare_runs.other_amounts("34.95, 219.00 and 1 year") == []


# Runs that are not kept


def test_an_answer_that_was_cut_off_is_not_kept(model):
    model.responses[1]["stop_reason"] = "max_tokens"
    with pytest.raises(live_run.RunFailed, match="max_tokens"):
        live_run.make_run(model.create, "without_facts", None, "0", DATE)


def test_an_answer_without_text_is_not_kept(model):
    model.responses[0]["content"] = [{"type": "thinking"}]
    with pytest.raises(live_run.RunFailed, match="end_turn"):
        live_run.make_run(model.create, "without_facts", None, "0", DATE)


# The whole script, with a stand-in for the package anthropic


@pytest.fixture
def script(model, monkeypatch, tmp_path):
    """The script with a stand-in: it keeps its files in tmp_path."""

    class APIError(Exception):
        """Every error of the stand-in."""

    counted = []

    def count_tokens(**request):
        counted.append(request)
        size = len(request["messages"][0]["content"]) // 4
        return SimpleNamespace(input_tokens=size)

    messages = SimpleNamespace(create=model.create, count_tokens=count_tokens)
    sdk = SimpleNamespace(
        __version__="0.0.0", APIError=APIError,
        Anthropic=lambda: SimpleNamespace(messages=messages),
    )
    monkeypatch.setitem(sys.modules, "anthropic", sdk)
    monkeypatch.setenv("ANTHROPIC_API_KEY", "not-a-key")
    monkeypatch.setattr(live_run, "FOLDER", tmp_path)
    monkeypatch.setattr(compare_runs, "FOLDER", tmp_path)

    def fail(**request):
        raise APIError("overloaded")

    return SimpleNamespace(
        folder=tmp_path, messages=messages, fail=fail, counted=counted
    )


def kept(script):
    return sorted(path.name for path in script.folder.iterdir())


def test_the_script_makes_both_runs(script, capsys):
    assert live_run.main(["without_facts"]) == 0
    assert kept(script) == ["without_facts.json", "without_facts.txt"]
    sizes = compare_runs.load_run("without_facts", script.folder)["sizes"]
    assert list(sizes) == [
        "order_full", "history_full", "order_trimmed", "history_trimmed",
    ]
    assert sizes["order_full"] > 5 * sizes["order_trimmed"]
    assert sizes["history_full"] > sizes["history_trimmed"]
    assert len(script.counted) == 4
    assert live_run.main(["with_facts"]) == 0
    assert len(kept(script)) == 4
    printed = capsys.readouterr().out
    assert "Check: 14 of 14 exact values stand in the answer" in printed
    assert "Kept: live/s12-case-facts/with_facts" in printed
    assert compare_runs.main() == 0
    assert "14 of 14" in capsys.readouterr().out


def test_the_second_run_needs_the_first_one(script, capsys):
    assert live_run.main(["with_facts"]) == 1
    assert "Make the run without_facts first." in capsys.readouterr().out
    assert kept(script) == []
    assert compare_runs.main() == 1
    assert "A kept run is missing" in capsys.readouterr().out


def test_both_runs_ask_the_same_model(script, monkeypatch, capsys):
    assert live_run.main(["without_facts"]) == 0
    monkeypatch.setattr(live_run, "MODEL", "another-model")
    assert live_run.main(["with_facts"]) == 1
    assert "Use the same model for both." in capsys.readouterr().out
    assert len(kept(script)) == 2


def test_an_error_of_the_api_keeps_nothing(script, capsys):
    script.messages.create = script.fail
    assert live_run.main(["without_facts"]) == 1
    assert "nothing was kept. overloaded" in capsys.readouterr().out
    assert kept(script) == []


def test_an_error_while_counting_comes_before_every_paid_request(
    script, model
):
    script.messages.count_tokens = script.fail
    assert live_run.main(["without_facts"]) == 1
    assert kept(script) == [] and model.requests == []


@pytest.mark.parametrize("arguments", [[], ["both"], ["with_facts", "x"]])
def test_the_script_names_the_two_runs(arguments, capsys):
    assert live_run.main(arguments) == 2
    assert "without_facts or with_facts" in capsys.readouterr().out


def test_the_script_needs_a_key(monkeypatch, capsys):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    assert live_run.main(["without_facts"]) == 1
    assert "ANTHROPIC_API_KEY is not set" in capsys.readouterr().out

"""Tests of the script of the two live runs, with a prepared answer.

No test here calls a model, and none needs the package anthropic.
"""

import json
from types import SimpleNamespace

import pytest

from eshopclaude.s10_prompt_precision import compare_runs, live_run
from eshopclaude.s10_prompt_precision.review import (
    known_problems,
    review_request,
)

DATE = "2026-01-01T00:00:00Z"
ANSWER = (
    "services/basket/vouchers.py:35\n"
    "Category: comments\n"
    "Severity: important\n"
    "Issue: The last day is refused.\n"
    "Suggested fix: Use > in the place of >=.\n\n"
    "services/basket/vouchers.py:31\n"
    "The name v is short.\n"
)


def prepared(text: str = ANSWER, stop_reason: str = "end_turn"):
    """A stand-in for messages.create, with one prepared answer."""
    requests = []

    def create(**request):
        requests.append(request)
        blocks = [
            SimpleNamespace(type="thinking", thinking="", signature="abc"),
            SimpleNamespace(type="text", text=text),
        ]
        return SimpleNamespace(
            model="a-prepared-model",
            stop_reason=stop_reason,
            content=blocks,
            usage=SimpleNamespace(input_tokens=100, output_tokens=50),
        )

    return create, requests


def make(name: str = "second_prompt", **changes):
    create, requests = prepared(**changes)
    return live_run.make_run(create, name, "0.0.0", DATE), requests


@pytest.mark.parametrize("name", live_run.NAMES)
def test_a_run_sends_the_request_and_keeps_the_answer(name):
    run, requests = make(name)
    assert requests == [review_request(name)] == [run["request"]]
    assert run["answer"] == ANSWER.strip()
    assert "findings" not in run and "checks" not in run  # only raw data
    assert "signature" not in json.dumps(run)


def test_the_checks_count_and_do_not_judge():
    assert live_run.checks_of(ANSWER) == [
        "Check: findings: 2",
        "Check: finding 1: services/basket/vouchers.py:35",
        "Check: finding 2: services/basket/vouchers.py:31",
        "Check: findings that name no line of the change: 0",
        "Check: findings with the severity important or nit: 1",
        "Check: findings with a fix in a field of its own: 1",
    ]


@pytest.mark.parametrize(
    "answer",
    ["services/basket/vouchers.py:99\nX.", "services/basket/items.py:3\nX."],
)
def test_a_place_outside_the_change_is_counted(answer):
    assert "Check: findings that name no line of the change: 1" in (
        live_run.checks_of(answer)
    )


def test_an_answer_that_the_script_cannot_read_is_named():
    (line,) = live_run.checks_of("There are two problems with the dates.")
    assert "reads no finding" in line
    (line,) = live_run.checks_of("No findings.")
    assert "says that there is no finding" in line


@pytest.mark.parametrize(
    "changes",
    [{"stop_reason": "max_tokens"}, {"stop_reason": "refusal"}, {"text": ""}],
)
def test_an_answer_that_is_not_complete_is_not_kept(changes):
    with pytest.raises(live_run.RunFailed, match="second_prompt"):
        make(**changes)


def test_a_run_is_kept_in_two_files(tmp_path):
    run, _ = make()
    text = live_run.keep(run, tmp_path)
    assert (tmp_path / "second_prompt.txt").read_text("utf-8") == text
    kept = json.loads((tmp_path / "second_prompt.json").read_text("utf-8"))
    assert kept == run
    assert text.splitlines()[0].startswith("Live run of ")
    assert "Run: second_prompt, system prompt: prompts/second_review.md" in (
        text
    )
    assert text.splitlines()[-1].startswith("Result: stop_reason=")


def test_without_a_key_the_script_stops(monkeypatch, capsys):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    assert live_run.main() == 1
    assert "ANTHROPIC_API_KEY is not set" in capsys.readouterr().out


# The comparison of two runs, with prepared labels


def label(run, finding, label_, problem=None, reason="A reason."):
    return {
        "run": run, "finding": finding, "label": label_,
        "problem": problem, "reason": reason,
    }


GOOD = [
    label("first_prompt", 1, "accepted", "last_day_refused"),
    label("first_prompt", 2, "dismissed"),
    label("second_prompt", 1, "accepted", "last_day_refused"),
    label("second_prompt", 2, "accepted"),
]


def runs():
    return {name: make(name)[0] for name in live_run.NAMES}


def test_every_finding_needs_one_label():
    assert compare_runs.label_problems(GOOD, runs()) == []
    assert compare_runs.label_problems(GOOD[1:], runs()) == [
        "first_prompt: 2 findings, and labels for [2]"
    ]
    twice = [*GOOD, GOOD[0]]
    assert len(compare_runs.label_problems(twice, runs())) == 1


@pytest.mark.parametrize(
    ("wrong", "text"),
    [
        (label("first_prompt", 1, "maybe"), "no such label"),
        (label("first_prompt", 1, "accepted", "price"), "no such problem"),
        (
            label("first_prompt", 1, "dismissed", "last_day_refused"),
            "false positive",
        ),
        (label("first_prompt", 1, "accepted", None, " "), "no reason"),
    ],
)
def test_a_wrong_label_is_named(wrong, text):
    problems = compare_runs.label_problems([wrong, *GOOD[1:]], runs())
    assert len(problems) == 1 and text in problems[0]


def test_an_answer_that_nobody_can_count_is_a_problem():
    unread = {**runs(), "first_prompt": {"answer": "Two problems."}}
    problems = compare_runs.label_problems(GOOD[2:], unread)
    assert problems == [
        "first_prompt: the script reads no finding in the answer"
    ]


def test_the_comparison_needs_labels_that_fit(tmp_path, monkeypatch, capsys):
    labels = tmp_path / "run_labels.json"
    monkeypatch.setattr(compare_runs, "RUN_LABELS", labels)
    monkeypatch.setattr(compare_runs, "FOLDER", tmp_path)
    assert compare_runs.main() == 1
    assert "Not there yet: run_labels.json" in capsys.readouterr().out
    for name in live_run.NAMES:
        live_run.keep(runs()[name], tmp_path)
    labels.write_text(json.dumps(GOOD[1:]), encoding="utf-8")
    assert compare_runs.main() == 1
    printed = capsys.readouterr().out
    assert "do not fit" in printed and "all findings" not in printed
    labels.write_text(json.dumps(GOOD), encoding="utf-8")
    assert compare_runs.main() == 0
    assert "all findings" in capsys.readouterr().out


def test_the_comparison_counts_each_run():
    lines = compare_runs.compare(GOOD).splitlines()
    assert lines[0].split() == ["first", "prompt", "second", "prompt"]
    rows = {line[:24].strip(): line[24:].split() for line in lines[1:]}
    assert rows["last_day_refused"] == ["found", "found"]
    for one in known_problems()[1:]:
        assert rows[one["id"]] == ["not", "found", "not", "found"]
    assert rows["accepted, not planned"] == ["0", "1"]
    assert rows["dismissed"] == ["1", "0"]
    assert rows["all findings"] == ["2", "2"]

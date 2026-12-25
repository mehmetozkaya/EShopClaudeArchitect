"""Tests of the two kept live runs of the long case.

They check what the script guarantees, and that the README says about
the runs only what they hold.
"""

from pathlib import Path

import pytest

from eshopclaude.s12_context_escalation import compare_runs, live_run
from eshopclaude.s12_context_escalation.compare_runs import (
    FOLDER,
    RUNS,
    asked_facts,
    load_run,
    other_amounts,
    stands_in,
)
from eshopclaude.s12_context_escalation.long_case import QUESTION, replay

README = Path(live_run.__file__).with_name("README.md")


@pytest.fixture(scope="module")
def runs():
    return {name: load_run(name, FOLDER) for name in RUNS}


def missing_in(text):
    return [
        name for name, value in asked_facts().items()
        if not stands_in(value, text)
    ]


@pytest.mark.parametrize("name", RUNS)
def test_a_live_run_is_kept_as_it_came(name, runs):
    run = runs[name]
    assert run["kind"] == "live run"
    assert run["command"] == f"{live_run.COMMAND} {name}"
    assert run["question"] == QUESTION
    text = (FOLDER / f"{name}.txt").read_text(encoding="utf-8")
    assert text == live_run.run_to_text(run)


def test_the_two_requests_differ_in_the_case_facts_only(runs):
    without, with_facts = (runs[name] for name in RUNS)
    for field in ("asked_model", "model", "summaries", "latest_messages"):
        assert without[field] == with_facts[field]
    block = replay().facts.to_text()
    assert "# Case facts" not in without["context"]
    assert with_facts["context"] == f"{block}\n\n{without['context']}"


def test_the_kept_files_hold_no_key_and_no_path():
    for path in FOLDER.iterdir():
        text = path.read_text(encoding="utf-8")
        for private in ("sk-ant", "Users\\", "/home/", "/Users/", "req_"):
            assert private not in text


def test_four_values_are_missing_without_the_case_facts(runs):
    run = runs["without_facts"]
    four = ["5011: ordered", "5011: paid", "5012: ordered", "5012: paid"]
    assert missing_in(run["answer"]) == four
    assert missing_in(run["summaries"][-1]["text"]) == four
    # the model says so, and it invents nothing
    assert run["answer"].count(": missing\n") == 4
    assert other_amounts(run["answer"]) == ["64.95"]
    assert 34.95 + 30.00 == pytest.approx(64.95)


def test_the_third_summary_lost_two_values_that_the_second_one_had(runs):
    first, second, third = (
        one["text"] for one in runs["without_facts"]["summaries"]
    )
    for name in ("5012: ordered", "5012: paid"):
        assert name not in missing_in(second)
        assert name in missing_in(third)
    # the first order: no summary ever had its day and its price
    for text in (first, second, third):
        assert {"5011: ordered", "5011: paid"} <= set(missing_in(text))


def test_with_the_case_facts_every_value_stands_at_its_order(runs):
    answer = runs["with_facts"]["answer"]
    assert missing_in(answer) == [] == other_amounts(answer)
    entries = {part[:4]: part for part in answer.split("\nOrder ")[1:]}
    assert list(entries) == ["5011", "5012", "5013"]
    for name, value in asked_facts().items():
        assert stands_in(value, entries[name[:4]]), name


def test_the_readme_says_what_the_runs_hold(runs, capsys):
    text = README.read_text(encoding="utf-8")
    assert compare_runs.main() == 0
    assert capsys.readouterr().out.rstrip("\n") in text
    without, with_facts = (runs[name] for name in RUNS)
    sizes = without["sizes"]
    more = with_facts["input_tokens"] - without["input_tokens"]
    words = [str(one["words"]) for one in without["summaries"]]
    for said in (
        f"{sizes['order_full']} tokens", f"{sizes['order_trimmed']} tokens",
        f"{sizes['history_full']:,}", f"{sizes['history_trimmed']:,}",
        f"{more} tokens", f"{words[0]}, {words[1]} and {words[2]} words",
    ):
        assert said in text, said

"""Tests of the two kept live runs, and of our labels for them.

They check what the script guarantees, that every finding has its
label, and that the README says about the runs only what they hold.
"""

import json

import pytest

from eshopclaude.s10_prompt_precision import compare_runs, live_run
from eshopclaude.s10_prompt_precision.review import (
    HERE,
    findings_of,
    known_problems,
    review_request,
    severity_of,
)


@pytest.fixture(scope="module")
def runs():
    return {name: compare_runs.load_run(name) for name in live_run.NAMES}


@pytest.mark.parametrize("name", live_run.NAMES)
def test_a_live_run_is_kept_as_it_came(name, runs):
    run = runs[name]
    text = (live_run.FOLDER / f"{name}.txt").read_text(encoding="utf-8")
    assert run["kind"] == "live run" and run["name"] == name
    assert run["command"] == live_run.COMMAND
    assert text == live_run.run_to_text(run)
    assert run["stop_reason"] == "end_turn"
    assert findings_of(run["answer"])


@pytest.mark.parametrize("name", live_run.NAMES)
def test_a_kept_run_used_the_prompt_and_the_change_of_this_folder(
    name, runs
):
    kept = dict(runs[name]["request"])
    now = review_request(name)
    assert kept.pop("model") == runs[name]["model"]
    now.pop("model")  # the variable ANTHROPIC_MODEL can change it
    assert kept == now


def test_both_runs_used_the_same_model(runs):
    assert len({run["model"] for run in runs.values()}) == 1


def test_the_kept_files_hold_no_key_and_no_path():
    for name in live_run.NAMES:
        for ending in ("json", "txt"):
            path = live_run.FOLDER / f"{name}.{ending}"
            text = path.read_text(encoding="utf-8")
            for private in ("sk-ant", "Users\\", "/home/", "/Users/"):
                assert private not in text
            assert "signature" not in text


def test_every_finding_of_both_runs_has_one_label(runs):
    labels = compare_runs.load_labels()
    assert compare_runs.label_problems(labels, runs) == []


def test_a_label_names_a_known_problem_at_its_place(runs):
    places = {one["id"]: one for one in known_problems()}
    for one in compare_runs.load_labels():
        if one["problem"] is None:
            continue
        answer = runs[one["run"]]["answer"]
        finding = findings_of(answer)[one["finding"] - 1]
        known = places[one["problem"]]
        near = [abs(finding["line"] - line) for line in known["lines"]]
        in_the_tests = finding["file"].endswith("test_vouchers.py")
        assert min(near) <= 3 or in_the_tests


def test_the_comparison_is_the_one_of_the_readme(capsys):
    assert compare_runs.main() == 0
    printed = capsys.readouterr().out.rstrip("\n")
    readme = (HERE / "README.md").read_text(encoding="utf-8")
    assert printed in readme


def test_the_labels_are_plain_data():
    text = compare_runs.RUN_LABELS.read_text(encoding="utf-8")
    for one in json.loads(text):
        assert list(one) == ["run", "finding", "label", "problem", "reason"]


def test_the_runs_hold_what_the_readme_says_about_them(runs):
    labels = compare_runs.load_labels()
    assert {one["label"] for one in labels} == {"accepted"}
    named = {
        name: {one["problem"] for one in labels if one["run"] == name}
        for name in live_run.NAMES
    }
    important = {"last_day_refused", "second_voucher", "email_in_log"}
    assert named["first_prompt"] == important
    assert named["second_prompt"] == important | {"no_test_for_minimum"}
    first = findings_of(runs["first_prompt"]["answer"])
    assert [severity_of(one) for one in first] == ["", "", ""]
    severities = {one["id"]: one["severity"] for one in known_problems()}
    second = findings_of(runs["second_prompt"]["answer"])
    labeled = [one for one in labels if one["run"] == "second_prompt"]
    for one, finding in zip(labeled, second, strict=True):
        assert severity_of(finding) == severities[one["problem"]]
        assert {"category", "severity", "issue", "fix"} <= set(
            finding["fields"]
        )

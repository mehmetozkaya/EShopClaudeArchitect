"""Tests of the count of the dismissed findings."""

from collections import Counter

import pytest

from eshopclaude.s10_prompt_precision.count_dismissed import (
    LABELS,
    LIMIT,
    MIN_DECISIONS,
    above_the_limit,
    count,
    load,
    main,
    report,
    share,
    verdict,
)
from eshopclaude.s10_prompt_precision.review import HERE


def some(category: str, accepted: int, dismissed: int, opened: int = 0):
    """Labeled findings of one category."""
    labels = (
        ["accepted"] * accepted + ["dismissed"] * dismissed
        + ["open"] * opened
    )
    return [{"category": category, "label": label} for label in labels]


def test_the_labeled_file_has_42_findings_with_one_label_each():
    findings = load()
    assert [one["id"] for one in findings] == list(range(1, 43))
    for one in findings:
        assert list(one) == [
            "id", "pull_request", "category", "file", "issue", "label",
        ]
        assert one["label"] in LABELS and one["issue"].endswith(".")
    assert len({one["pull_request"] for one in findings}) == 12
    assert len({one["issue"] for one in findings}) == 42


def test_the_count_per_category_is_right_for_the_labeled_file():
    assert count(load()) == {
        "style": {"accepted": 1, "dismissed": 11, "open": 0},
        "comments": {"accepted": 2, "dismissed": 8, "open": 1},
        "behavior": {"accepted": 8, "dismissed": 1, "open": 1},
        "tests": {"accepted": 4, "dismissed": 1, "open": 0},
        "customer data": {"accepted": 4, "dismissed": 0, "open": 0},
    }
    labels = Counter(one["label"] for one in load())
    assert labels == {"dismissed": 21, "accepted": 19, "open": 2}


def test_two_categories_are_above_the_limit():
    assert above_the_limit(count(load())) == ["style", "comments"]


def test_a_large_category_is_judged_by_its_share():
    counts = count(some("behavior", 20, 6) + some("comments", 1, 5))
    assert counts["behavior"]["dismissed"] > counts["comments"]["dismissed"]
    assert above_the_limit(counts) == ["comments"]


@pytest.mark.parametrize(
    ("accepted", "dismissed", "opened", "expected"),
    [
        (3, 3, 0, "keep"),  # exactly half is not above the limit
        (3, 4, 0, "above the limit"),
        (2, 3, 9, "above the limit"),  # open findings do not count
        (0, 4, 9, "too few decisions"),
        (0, 0, 6, "too few decisions"),
        (0, 5, 0, "above the limit"),
        (5, 0, 0, "keep"),
    ],
)
def test_the_verdict_on_one_category(accepted, dismissed, opened, expected):
    one = count(some("tests", accepted, dismissed, opened))["tests"]
    assert verdict(one) == expected


def test_a_category_without_a_decision_has_the_share_zero():
    assert share({"accepted": 0, "dismissed": 0, "open": 3}) == 0.0


def test_the_report_is_the_one_of_the_readme(capsys):
    assert main() == 0
    printed = capsys.readouterr().out.strip()
    readme = (HERE / "README.md").read_text(encoding="utf-8")
    assert printed in readme
    assert "Without comments and style: 2 of 18 findings" in printed
    assert "3 accepted findings are missing too" in printed
    assert LIMIT == 0.5 and MIN_DECISIONS == 5


def test_the_report_without_a_noisy_category_ends_after_the_table():
    text = report(some("behavior", 9, 1))
    assert text.splitlines()[-1].startswith("behavior")
    assert "Without" not in text


def test_the_accepted_comment_findings_are_the_new_criterion():
    accepted = [
        one["issue"] for one in load()
        if one["category"] == "comments" and one["label"] == "accepted"
    ]
    assert len(accepted) == 2
    for issue in accepted:
        assert issue.startswith("The comment says") and "The code" in issue

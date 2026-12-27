"""Step 5: two sources, two numbers, and both in the right part."""

import pytest

from eshopclaude.lab4_research_pipeline.follow import (
    claims_in,
    parts_of,
    wrong_places,
)
from eshopclaude.s13_reliability.merge import (
    CHANGED,
    ESTABLISHED,
    ONE_SOURCE,
)

TERMS = "10 days: harbor_dock_terms.md, 2026-11-10, supply terms"
SURVEY = "17 days: docking_station_delivery_survey.md, 2026-12-17, a survey"


@pytest.fixture(name="claims")
def claims_fixture(records, as_report):
    return claims_in("".join(as_report(one) for one in records.values()))


@pytest.fixture(name="harbor")
def harbor_fixture(claims):
    """The two delivery times of Harbor Dock."""
    return [
        one
        for one in claims
        if one.supplier == "Harbor Dock" and one.topic == "delivery time"
    ]


def values(claims):
    return sorted(one.value for one in claims)


def test_the_report_of_the_merge_is_right(claims, written):
    assert len(claims) == 9
    assert wrong_places(claims, written(claims)) == []


def test_both_numbers_stand_under_contested(harbor):
    report = f"CONTESTED\n- {TERMS}\n- {SURVEY}\n"
    assert wrong_places(harbor, report) == []


@pytest.mark.parametrize(
    ("line", "lost"), [(TERMS, [17]), (SURVEY, [10])]
)
def test_a_report_that_picks_one_number_is_found(harbor, line, lost):
    assert values(wrong_places(harbor, f"CONTESTED\n- {line}\n")) == lost


@pytest.mark.parametrize("head", [ESTABLISHED, CHANGED, ONE_SOURCE])
def test_a_conflict_in_another_part_is_found(harbor, head):
    report = f"{head.upper()}\n- {TERMS}\n- {SURVEY}\n\nCONTESTED\nnone\n"
    assert values(wrong_places(harbor, report)) == [10, 17]


def test_a_mean_value_is_found(harbor):
    line = "13.5 days: harbor_dock_terms.md, 2026-11-10, and a survey"
    assert values(wrong_places(harbor, f"CONTESTED\n- {line}\n")) == [10, 17]


def test_a_number_without_its_source_is_found(harbor):
    report = f"CONTESTED\n- {TERMS}\n- 17 days on average\n"
    assert values(wrong_places(harbor, report)) == [17]


def test_a_report_without_heads_is_found(harbor):
    assert len(wrong_places(harbor, f"{TERMS}\n{SURVEY}\n")) == 2


def test_one_source_less_and_the_conflict_is_gone(harbor):
    """Before the survey, the same 10 days belong to another part."""
    terms = [one for one in harbor if one.value == 10]
    assert wrong_places(terms, f"ONE SOURCE ONLY\n- {TERMS}\n") == []
    assert wrong_places(terms, f"CONTESTED\n- {TERMS}\n") == terms


@pytest.mark.parametrize(
    "head", ["CONTESTED", "## Contested", "**CONTESTED:**"]
)
def test_a_head_can_have_another_form(head):
    assert parts_of(f"{head}\na line\n") == {"contested": "a line\n"}

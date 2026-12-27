"""Tests of the kept live run of the 90 documents.

They check what the script guarantees, and that the README says about
the run only what it holds.
"""

import json
from pathlib import Path

import pytest

from eshopclaude.s13_reliability import live_run, routing_demo
from eshopclaude.s13_reliability.accuracy import BANDS, accuracy
from eshopclaude.s13_reliability.documents import (
    all_documents,
    labeled_documents,
    new_documents,
)
from eshopclaude.s13_reliability.routing import GOAL, review_queue

FOLDER = live_run.FOLDER
README = Path(live_run.__file__).with_name("README.md")
WEAK = ("scan", "order_number")
TOP = BANDS[0]


@pytest.fixture(name="run", scope="module")
def run_fixture():
    text = (FOLDER / "readings.json").read_text(encoding="utf-8")
    return json.loads(text)


@pytest.fixture(name="kept", scope="module")
def kept_fixture(run):
    """The complete records, both parts checked, and the limits."""
    records = routing_demo.good_records(run)
    labeled = routing_demo.check_all(labeled_documents(), records)
    new = routing_demo.check_all(new_documents(), records)
    return records, labeled, new, routing_demo.limits_of(labeled)


def names(checked):
    return [one.reading.document for one in checked]


def wrong(checked):
    return [one for one in checked if not one.right]


def test_the_live_run_is_kept_as_it_came(run):
    assert run["kind"] == "live run"
    assert run["command"] == live_run.COMMAND
    assert list(run["documents"]) == list(all_documents())
    text = (FOLDER / "readings.txt").read_text(encoding="utf-8")
    assert text == live_run.run_to_text(run)


def test_the_kept_files_hold_no_key_no_id_and_no_path():
    assert {one.name for one in FOLDER.iterdir()} <= {
        "readings.json", "readings.txt", live_run.SENT,
    }
    for name in ("readings.json", "readings.txt"):
        text = (FOLDER / name).read_text(encoding="utf-8")
        for private in (
            "sk-ant", "msgbatch_", "msg_", "toolu_", "req_",
            "Users\\", "/home/", "/Users/",
        ):
            assert private not in text


def test_every_document_has_a_complete_record(run, kept):
    records, labeled, new, _ = kept
    assert len(records) == 90
    assert not any(one["errors"] for one in run["documents"].values())
    assert (len(labeled), len(new)) == (360, 180)


def test_the_weak_place_is_one_cell(kept):
    _, labeled, _, limits = kept
    assert f"{accuracy(labeled):.1%}" == "98.6%"
    assert {one.reading.cell for one in wrong(labeled)} == {WEAK}
    assert len(wrong(labeled)) == 5
    assert [cell for cell, limit in limits.items() if limit is None] == [WEAK]
    assert set(limits.values()) == {None, TOP}


def test_the_confidence_does_not_help_in_this_cell(kept):
    _, labeled, _, _ = kept
    cell = [one for one in labeled if one.reading.cell == WEAK]
    said = [one.reading.confidence for one in wrong(cell)]
    assert said == [0.65, 0.95, 0.95, 0.95, 0.95]
    high = [one for one in cell if one.reading.confidence >= TOP]
    low = [one for one in cell if one.reading.confidence < BANDS[1]]
    assert (len(high) - len(wrong(high)), len(high)) == (8, 12)
    assert (len(low) - len(wrong(low)), len(low)) == (6, 7)
    one = next(one for one in high if one.reading.document == "scan-17")
    paper = all_documents()["scan-17"].paper["order_number"]
    assert (one.reading.value, paper) == ("PO-8017", "PO-8077")


def test_one_limit_for_all_values_lets_a_wrong_number_pass(kept):
    _, labeled, new, _ = kept
    high = [one for one in labeled if one.reading.confidence >= TOP]
    assert (len(high) - len(wrong(high)), len(high)) == (331, 335)
    assert accuracy(high) >= GOAL  # so this limit would look safe
    passed = wrong(one for one in new if one.reading.confidence >= TOP)
    assert [(one.reading.document, one.reading.value) for one in passed] == [
        ("scan-27", "PO-8687")
    ]


def test_a_person_sees_the_four_wrong_values_of_the_next_day(kept):
    records, _, new, limits = kept
    routed = routing_demo.route_all(new_documents(), records, limits)
    queue = [one.reading for one in review_queue(routed)]
    assert (len(queue), len(routed)) == (26, 180)
    assert sum(one.kind == "scan" for one in queue) == 20
    assert names(wrong(new)) == ["scan-21", "scan-23", "scan-26", "scan-27"]
    assert all(one.reading in queue for one in wrong(new))
    number = records["scan-23"]["invoice_number"]
    assert number == {"value": "AP-2026-528#", "confidence": 0.10}
    # two documents of this day contradict themselves
    for name in ("email-21", "scan-24"):
        assert sum(one.document == name for one in queue) == 6


def test_the_model_named_the_documents_that_contradict_themselves(kept):
    records, *_ = kept
    found = {
        name for name, one in records.items() if one["conflict_detected"]
    }
    assert found == {"pdf-14", "pdf-18", "scan-04", "email-21", "scan-24"}


def test_the_readme_says_what_the_run_holds(run, capsys):
    text = README.read_text(encoding="utf-8")
    assert routing_demo.main() == 0
    assert capsys.readouterr().out.rstrip("\n") in text
    assert f"cost {run['price']:.2f} US dollars" in text

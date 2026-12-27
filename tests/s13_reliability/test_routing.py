"""The limits, the two ways, the queue and the sample."""

import copy

import pytest

from eshopclaude.s13_reliability.accuracy import Checked, Reading
from eshopclaude.s13_reliability.routing import (
    BELOW,
    CONFLICT,
    LOST,
    NO_LIMIT,
    Routed,
    lost_values,
    reason_for_a_person,
    review_queue,
    route,
    safe_limit,
    stratified_sample,
)
from eshopclaude.s13_reliability.routing_demo import (
    KEPT,
    check_all,
    lab3_lines,
    limits_of,
    main,
    report,
    route_all,
)
from eshopclaude.s13_reliability.documents import (
    FIELDS,
    labeled_documents,
    make,
    new_documents,
)


def reading(confidence=0.99, field="due_date", kind="pdf", value="x"):
    return Reading("doc", kind, field, value, confidence)


def cell(*rows):
    """Checked readings from pairs: how many, confidence, right."""
    return [
        Checked(reading(confidence), right)
        for count, confidence, right in rows
        for _ in range(count)
    ]


LIMITS = {("pdf", "due_date"): 0.90, ("scan", "order_number"): None}


def test_the_limit_goes_down_as_long_as_every_band_proves_itself():
    assert safe_limit(cell((10, 0.99, True), (10, 0.80, True))) == 0.70
    assert safe_limit(cell((10, 0.99, True), (10, 0.80, False))) == 0.95


def test_a_band_with_few_readings_proves_nothing():
    assert safe_limit(cell((11, 0.99, True), (9, 0.80, True))) == 0.95
    assert safe_limit(cell((9, 0.99, True))) is None


def test_one_lucky_low_value_does_not_pull_the_limit_down():
    assert safe_limit(cell((19, 0.99, True), (1, 0.50, True))) == 0.95


def test_below_the_lowest_band_nothing_is_safe():
    assert safe_limit(cell((10, 0.99, True), (10, 0.69, True))) == 0.95
    assert safe_limit(cell((20, 0.60, True))) is None


def test_a_cell_whose_values_all_stand_in_the_second_band():
    assert safe_limit(cell((20, 0.90, True))) == 0.70
    assert safe_limit(cell((2, 0.96, True), (18, 0.90, True))) == 0.70


def test_the_border_belongs_to_its_band():
    assert safe_limit(cell((10, 0.95, True))) == 0.95
    assert safe_limit(cell((10, 0.95, True), (10, 0.70, True))) == 0.70


def test_no_limit_when_the_wrong_ones_are_as_sure_as_the_right_ones():
    assert safe_limit(cell((15, 0.97, True), (5, 0.97, False))) is None


def test_no_limit_when_a_wrong_one_is_the_surest_of_all():
    assert safe_limit(cell((19, 0.90, True), (1, 0.99, False))) is None


def test_many_right_values_below_do_not_repair_the_highest_band():
    assert safe_limit(cell((1, 0.99, False), (99, 0.80, True))) is None


def test_the_goal_is_98_percent():
    assert safe_limit(cell((98, 0.99, True), (2, 0.99, False))) == 0.95
    assert safe_limit(cell((97, 0.99, True), (3, 0.99, False))) is None


def test_a_reading_at_the_limit_is_automatic():
    assert reason_for_a_person(reading(0.90), LIMITS) == ""
    assert reason_for_a_person(reading(0.89), LIMITS) == BELOW


def test_a_cell_without_a_limit_goes_to_a_person_at_any_confidence():
    one = reading(1.0, "order_number", "scan")
    assert reason_for_a_person(one, LIMITS) == NO_LIMIT


def test_a_new_kind_of_document_goes_to_a_person():
    assert reason_for_a_person(reading(1.0, kind="photo"), LIMITS) == NO_LIMIT


def test_a_document_that_contradicts_itself_goes_to_a_person():
    assert reason_for_a_person(reading(1.0), LIMITS, conflict=True) == CONFLICT
    # a stronger reason stays: it decides the place in the queue
    assert reason_for_a_person(reading(0.1), LIMITS, conflict=True) == BELOW


def test_a_lost_value_goes_to_a_person_whatever_its_confidence_is():
    one = reading(1.0, value=None)
    assert reason_for_a_person(one, LIMITS, lost=["due_date"]) == LOST
    assert reason_for_a_person(one, LIMITS, lost=["order_number"]) == ""


def test_lost_means_there_before_and_null_now():
    first = {"order_number": "7752", "due_date": None, "currency": "EUR"}
    last = {"order_number": None, "due_date": None, "currency": "EUR"}
    assert lost_values([first, last]) == ["order_number"]
    assert lost_values([first, last, first]) == []
    assert lost_values([last]) == []
    assert lost_values([first, last, last]) == ["order_number"]
    assert lost_values([last, first, last]) == ["order_number"]


def test_the_kept_run_of_lab_3_has_one_lost_value():
    lines = lab3_lines()
    assert len(lines) == 3
    assert lines[0].startswith("alder-0452: order_number was 7752")
    assert lines[1].endswith("said: accepted")
    assert lines[2].endswith("1.00: a retry lost this value")


def test_the_router_compares_the_attempts_of_a_document(records):
    document = make("pdf", 1)
    first = records["pdf-01"]
    last = copy.deepcopy(first)
    last["order_number"] = {"value": None, "confidence": 1.0}
    limits = {("pdf", field): 0.95 for field in FIELDS}
    routed = route(document, [first, last], limits)
    assert [one.reason for one in routed] == ["", LOST, "", "", "", ""]
    assert routed[1].reading.value is None
    routed = route(document, [last], limits)
    assert not any(one.reason for one in routed)


def test_the_queue_starts_with_the_most_doubtful():
    routed = [
        Routed(reading(0.97), NO_LIMIT), Routed(reading(0.60), BELOW),
        Routed(reading(0.99), ""), Routed(reading(0.40), BELOW),
        Routed(reading(0.99), CONFLICT), Routed(reading(0.99), LOST),
    ]
    queue = review_queue(routed)
    assert [one.reason for one in queue] == [
        LOST, NO_LIMIT, BELOW, BELOW, CONFLICT,
    ]
    assert queue[2].reading.confidence == 0.40


def automatic(kind, count):
    return [
        Routed(Reading(f"{kind}-{n}", kind, "due_date", "x", 0.99), "")
        for n in range(count)
    ]


def test_the_sample_takes_some_of_every_cell():
    routed = automatic("pdf", 90) + automatic("scan", 3)
    sample = stratified_sample(routed, each=2, seed=1)
    kinds = [one.kind for one in sample]
    assert kinds == ["pdf", "pdf", "scan", "scan"]
    assert len({one.document for one in sample}) == 4


def test_the_sample_takes_no_reading_that_a_person_checks_already():
    routed = automatic("pdf", 1) + [Routed(reading(0.1, kind="scan"), BELOW)]
    assert [one.kind for one in stratified_sample(routed, 5, 1)] == ["pdf"]


def test_the_same_seed_gives_the_same_sample():
    routed = automatic("pdf", 50)
    first = stratified_sample(routed, 5, seed=7)
    assert first == stratified_sample(routed, 5, seed=7)
    others = [stratified_sample(routed, 5, seed) for seed in range(5)]
    assert any(one != first for one in others)


@pytest.fixture(name="limits")
def limits_fixture(records):
    return limits_of(check_all(labeled_documents(), records))


def test_the_weak_cell_has_no_limit_and_the_others_have_one(limits):
    without = [cell for cell, limit in limits.items() if limit is None]
    assert without == [("scan", "order_number")]
    assert limits["scan", "supplier_number"] == 0.95


def test_the_next_day_no_wrong_value_stays_automatic(records, limits):
    new = new_documents()
    routed = route_all(new, records, limits)
    papers = {one.name: one.paper for one in new}
    assert len(routed) == 180
    for one in routed:
        value = one.reading
        if not one.reason:
            assert value.value == papers[value.document][value.field]
    hand = [one for one in routed if one.reason == NO_LIMIT]
    assert len(hand) == 10
    # one document contradicts itself: its five other values go too
    assert sum(one.reason == CONFLICT for one in routed) == 5
    # the weakest cell stands first in the queue
    assert {one.reason for one in review_queue(routed)[:10]} == {NO_LIMIT}


def test_the_report_names_a_document_without_a_record(prepared_run):
    text = report(prepared_run)
    assert "354 of 360 values are right, 98.3%" in text
    assert "15/20" in text and "person" in text
    assert "No record" not in text
    prepared_run["documents"]["pdf-22"]["record"] = None
    prepared_run["documents"]["pdf-03"]["record"] = {"half": 1}
    text = report(prepared_run)
    assert "a person reads them whole: pdf-22" in text
    assert "a person reads them whole: pdf-03" in text


def test_the_limits_come_from_the_labeled_set_only(prepared_run):
    documents = prepared_run["documents"]
    for k in range(1, 11):
        record = documents[f"pdf-{k:02d}"]["record"]
        record["invoice_number"]["confidence"] = 0.80
    for k in range(21, 31):
        record = documents[f"pdf-{k:02d}"]["record"]
        record["due_date"]["confidence"] = 0.80
    text = report(prepared_run)
    assert "invoice_number         0.70" in text
    assert "due_date               0.95" in text
    assert "10  the confidence is below the limit" in text


def test_the_demo_says_what_is_missing(capsys, monkeypatch, tmp_path):
    monkeypatch.setattr(
        "eshopclaude.s13_reliability.routing_demo.KEPT", tmp_path / "no.json"
    )
    assert main() == 1
    assert "Make the live run first" in capsys.readouterr().out
    assert KEPT.name == "readings.json"

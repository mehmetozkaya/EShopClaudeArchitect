"""The accuracy table, on prepared records."""

import copy

import pytest

from eshopclaude.s13_reliability.accuracy import (
    Checked,
    Reading,
    accuracy,
    by_cell,
    by_confidence,
    check,
    readings_of,
)
from eshopclaude.s13_reliability.confidence_tool import (
    PROMPT,
    READING_SCHEMA,
    READING_TOOL,
    reading_request,
    record_errors,
)
from eshopclaude.s13_reliability.documents import (
    FIELDS,
    labeled_documents,
    make,
)


@pytest.fixture(name="checked")
def checked_fixture(records):
    return [
        one for document in labeled_documents()
        for one in check(document, records[document.name])
    ]


def test_a_good_total_hides_a_weak_cell(checked):
    assert len(checked) == 360
    assert f"{accuracy(checked):.1%}" == "98.3%"
    cells = by_cell(checked)
    assert accuracy(cells["scan", "order_number"]) == 0.75
    others = [
        accuracy(part) for cell, part in cells.items()
        if cell != ("scan", "order_number")
    ]
    assert min(others) == 0.95


def test_every_kind_and_field_has_its_cell(checked):
    cells = by_cell(checked)
    assert len(cells) == 18
    assert {len(part) for part in cells.values()} == {20}


def test_a_reading_keeps_its_confidence(records):
    document = make("scan", 4)
    readings = readings_of(document, records["scan-04"])
    assert [one.field for one in readings] == list(FIELDS)
    order = readings[1]
    assert (order.value, order.confidence) == ("PO-8069", 0.96)
    assert order.cell == ("scan", "order_number")


def test_a_null_is_right_when_the_paper_has_no_value(records):
    document = make("pdf", 2)
    assert document.paper["due_date"] is None
    due = check(document, records["pdf-02"])[4]
    assert due.right
    records["pdf-02"]["due_date"]["value"] = "2027-01-01"
    assert not check(document, records["pdf-02"])[4].right


def test_a_null_is_wrong_when_the_paper_has_a_value(records):
    document = make("pdf", 1)
    records["pdf-01"]["order_number"]["value"] = None
    assert document.paper["order_number"] == "PO-8001"
    assert not check(document, records["pdf-01"])[1].right


def test_the_bands_count_every_reading_one_time(checked):
    rows = by_confidence(checked)
    assert sum(count for _, count, _ in rows) == len(checked)
    # the five wrong order numbers are in the highest band
    assert rows == [(0.95, 359, 354), (0.70, 0, 0), (0.0, 1, 0)]


def test_a_border_belongs_to_the_band_above_it():
    readings = [
        Checked(Reading("d", "pdf", "due_date", "x", confidence), True)
        for confidence in (1.0, 0.95, 0.94, 0.70, 0.69, 0.0)
    ]
    assert [count for _, count, _ in by_confidence(readings)] == [2, 2, 2]


def test_the_request_asks_for_a_value_and_its_confidence():
    request = reading_request(make("pdf", 1).text)
    assert request["tool_choice"] == {"type": "auto"}
    assert request["tools"][0]["strict"] is True
    assert request["system"] == PROMPT.read_text(encoding="utf-8")
    assert "AP-2026-5201" in request["messages"][0]["content"]
    for field in FIELDS:
        one = READING_SCHEMA["properties"][field]
        assert one["required"] == ["value", "confidence"]
    assert "strict" not in READING_TOOL


def test_the_request_does_not_say_what_stands_on_the_paper():
    document = make("scan", 4)
    text = str(reading_request(document.text))
    assert "PO-8069" in text
    assert document.paper["order_number"] not in text


def test_a_record_has_the_form_of_the_schema(records):
    record = records["pdf-01"]
    assert record_errors(record) == []
    wrong = copy.deepcopy(record)
    wrong["due_date"]["confidence"] = 95
    assert record_errors(wrong) == ["due_date: 95 is no confidence"]
    del wrong["order_number"]
    assert "order_number" in record_errors(wrong)[0]

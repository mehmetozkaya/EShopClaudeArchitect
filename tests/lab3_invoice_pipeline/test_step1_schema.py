"""Step 1: the schema of the lab, and the eight documents."""

import re

import pytest

from eshopclaude.lab3_invoice_pipeline.compare import (
    MAY_BE_MISSING,
    readings,
    sample,
)
from eshopclaude.lab3_invoice_pipeline.lab_tool import (
    errors_of,
    lab_request,
    lab_schema,
)
from eshopclaude.s11_structured_output.checked_tool import (
    CHECKED_SCHEMA,
    checked_request,
)
from eshopclaude.s11_structured_output.extraction import schema_errors
from eshopclaude.s11_structured_output.invoice_tool import may_be_null

NAMES = sorted(readings())


def test_a_currency_that_is_not_printed_can_be_null(full):
    record = full(readings()["alder-0466"])
    assert record["currency"] is None
    assert schema_errors(record, lab_schema()) == []
    assert schema_errors(record, CHECKED_SCHEMA) == [
        "currency: None is not of type 'string'"
    ]


def test_a_reminder_is_no_new_invoice():
    kind = lab_schema()["properties"]["document_kind"]
    assert "reminder" in kind["description"]
    assert kind["enum"] == ["invoice", "credit_note", "other", "unclear"]


def test_two_fields_differ_from_the_schema_of_section_11():
    ours, old = lab_schema(), CHECKED_SCHEMA
    assert may_be_null(ours["properties"]["currency"])
    assert not may_be_null(old["properties"]["currency"])
    assert [
        name for name, field in ours["properties"].items()
        if field != old["properties"][name]
    ] == ["document_kind", "currency"]
    assert list(ours["properties"]) == list(old["properties"])
    assert ours["required"] == old["required"]
    assert ours["additionalProperties"] is False


def test_the_request_sends_the_schema_of_the_lab():
    request = lab_request("Read this.")
    (tool,) = request["tools"]
    assert may_be_null(tool["input_schema"]["properties"]["currency"])
    assert (tool["strict"], request["tool_choice"]) == (True, {"type": "auto"})
    # the rules of Section 11, and nothing more
    old = checked_request("Read this.", "auto_strict")
    assert request["system"] == old["system"]


def test_a_currency_that_is_null_is_no_error(full):
    record = full(readings()["alder-0466"])
    assert errors_of(record) == []
    assert record["currency"] is None
    record["order_number"] = "7769"
    assert [one.split(":")[0] for one in errors_of(record)] == ["order_number"]


@pytest.mark.parametrize("name", NAMES)
def test_our_reading_of_a_document_passes_the_checks(name, full):
    record = full(readings()[name])
    assert schema_errors(record, lab_schema()) == []
    wrong = ["lines.0.amount: 25 x 46.0 is 1150.00, and the amount is 1115.00"]
    assert errors_of(record) == (wrong if name == "harbor-2290" else [])


@pytest.mark.parametrize("name", NAMES)
def test_a_document_prints_what_we_read(name):
    text, ours = sample()[name], readings()[name]
    assert ours["invoice_number"] in text
    assert ours["order_number"][3:] in text
    assert ours["currency"] is None or ours["currency"] in text
    numbers = set(re.findall(r"\d[\d.,]*\d", text))
    if name == "nordlicht-3381":
        numbers = {n.translate(str.maketrans(",.", ".,")) for n in numbers}
    for one in [ours["stated_total"], *(line[-1] for line in ours["lines"])]:
        assert f"{abs(one):,.2f}" in numbers


def test_what_is_null_is_not_in_the_document():
    empty = {
        (name, field) for name in NAMES for field in MAY_BE_MISSING
        if readings()[name][field] is None
    }
    assert len(empty) == 8
    assert not re.search("USD|EUR|[$€]", sample()["alder-0466"])
    for name, field in empty:
        if field == "supplier_number":
            assert not re.search(r"S-\d{4}", sample()[name])

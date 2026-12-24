"""Tests of the validation: what a schema cannot check.

The records are the prepared ones of the package, each with one change.
"""

import copy
import json

import pytest

from eshopclaude.s11_structured_output.checked_tool import (
    CHECK_FIELDS,
    CHECKED_SCHEMA,
    CHECKED_TOOL,
    checked_request,
)
from eshopclaude.s11_structured_output.extraction import (
    extraction_request,
    schema_errors,
)
from eshopclaude.s11_structured_output.invoice_model import (
    Invoice,
    InvoiceLine,
    validation_errors,
)
from eshopclaude.s11_structured_output.invoice_tool import (
    INVOICE_SCHEMA,
    INVOICE_TOOL,
)
from eshopclaude.s11_structured_output.retry_demo import prepared_records


@pytest.fixture
def record():
    """The right record of the first document."""
    return copy.deepcopy(prepared_records()["alder-0417"][-1])


# The three more fields


def test_the_checked_tool_has_three_more_required_fields():
    old, new = INVOICE_SCHEMA["properties"], CHECKED_SCHEMA["properties"]
    assert list(new) == [*old, *CHECK_FIELDS] == CHECKED_SCHEMA["required"]
    assert list(CHECK_FIELDS) == [
        "calculated_total", "conflict_detected", "conflict_note",
    ]
    assert CHECKED_TOOL["name"] == INVOICE_TOOL["name"]
    assert CHECKED_TOOL["description"] == INVOICE_TOOL["description"]


def test_the_checked_request_adds_its_rules_and_nothing_else():
    first = extraction_request("INVOICE 1", "auto_strict")
    checked = checked_request(first["messages"][0]["content"], "auto_strict")
    assert checked["system"].startswith(first.pop("system"))
    assert "calculated_total" in checked.pop("system")
    assert checked.pop("tools") == [{**CHECKED_TOOL, "strict": True}]
    first.pop("tools")
    assert checked == first


def test_the_model_and_the_schema_have_the_same_fields():
    assert set(Invoice.model_fields) == set(CHECKED_SCHEMA["properties"])
    line = CHECKED_SCHEMA["properties"]["lines"]["items"]
    assert list(InvoiceLine.model_fields) == list(line["properties"])


def test_every_prepared_record_follows_the_schema():
    # also the wrong ones: their form is right, and a value is not
    for records in prepared_records().values():
        for one in records:
            assert schema_errors(one, CHECKED_SCHEMA) == []


# The checks


def test_a_right_record_has_no_error(record):
    assert validation_errors(record) == []


@pytest.mark.parametrize(
    ("changes", "error"),
    [
        (
            {"due_date": "2026-04-12"},
            "due_date: 2026-04-12 is before the invoice_date 2026-11-20",
        ),
        (
            {"stated_total": 8240.0},
            "stated_total: the lines add up to 8420.00, "
            "and stated_total is 8240.00",
        ),
        (
            {"calculated_total": 8200.0},
            "calculated_total: the lines add up to 8420.00, "
            "and calculated_total is 8200.00",
        ),
        (
            {"order_number": "AP-2026-0417"},
            "order_number: AP-2026-0417 is not a number of our shop: "
            "ours are PO- and four digits",
        ),
        (
            {"supplier_number": "PO-7714"},
            "supplier_number: PO-7714 is not a number of our shop: "
            "ours are S- and four digits",
        ),
    ],
)
def test_a_wrong_value_gives_one_exact_error(record, changes, error):
    assert validation_errors({**record, **changes}) == [error]


def test_a_line_that_does_not_fit_names_its_place(record):
    record["lines"][1]["amount"] = 230.0
    record["calculated_total"] = record["stated_total"] = 8430.0
    assert validation_errors(record) == [
        "lines.1.amount: 200 x 1.1 is 220.00, and the amount is 230.00"
    ]


def test_all_errors_come_together(record):
    record.update(due_date="2026-04-12", stated_total=8240.0)
    errors = validation_errors(record)
    assert [one.split(":")[0] for one in errors] == [
        "due_date", "stated_total",
    ]


@pytest.mark.parametrize(
    "name", ["due_date", "supplier_number", "order_number"]
)
def test_null_is_no_error(record, name):
    assert validation_errors({**record, name: None}) == []


def test_the_invoice_day_itself_is_a_right_due_date(record):
    record["due_date"] = record["invoice_date"]
    assert validation_errors(record) == []


@pytest.mark.parametrize(
    ("amount", "right"), [(3.83, True), (3.82, True), (3.84, False)]
)
def test_half_a_cent_can_be_rounded_up_or_down(record, amount, right):
    # 3 x 1.275 is 3.825, and suppliers round it in both ways
    line = record["lines"][1]
    line.update(quantity=3, unit_price=1.275, amount=amount)
    total = round(record["lines"][0]["amount"] + amount, 2)
    record["calculated_total"] = record["stated_total"] = total
    assert (validation_errors(record) == []) is right


def test_a_line_without_a_quantity_is_not_multiplied():
    harbor = prepared_records()["harbor-2231"][0]
    assert harbor["lines"][1]["quantity"] is None
    assert validation_errors(harbor) == []


def test_a_conflict_in_the_document_is_no_error_of_the_reading():
    lotus = prepared_records()["lotus-1203"][0]
    assert lotus["stated_total"] != lotus["calculated_total"]
    assert validation_errors(lotus) == []
    (error,) = validation_errors({**lotus, "conflict_detected": False})
    assert error.startswith("stated_total: the lines add up to 17390.00")


def test_a_conflict_does_not_hide_a_wrong_sum():
    lotus = prepared_records()["lotus-1203"][0]
    (error,) = validation_errors({**lotus, "calculated_total": 17930.0})
    assert error.startswith("calculated_total:")


def test_a_wrong_form_is_an_error_too(record):
    record["lines"][0]["note"] = "x"
    del record["currency"]
    fields = [one.split(":")[0] for one in validation_errors(record)]
    assert fields == ["currency", "lines.0.note"]


def test_the_validation_does_not_change_the_record(record):
    before = json.dumps(record)
    validation_errors(record)
    assert json.dumps(record) == before

"""Tests of the extraction tool, its schema and its two settings.

The model is a script here: three prepared responses in the shape of
the API, one for each document. They prove the code, not the model.
"""

import copy
from pathlib import Path
from types import SimpleNamespace

import pytest

from eshopclaude.s11_structured_output import invoice_tool
from eshopclaude.s11_structured_output.compare_runs import (
    differences,
    expected_records,
)
from eshopclaude.s11_structured_output.extraction import (
    INVOICE_DIR,
    SETTINGS,
    NoRecord,
    extraction_request,
    load_document,
    record_of,
    schema_errors,
    system_prompt,
)
from eshopclaude.s11_structured_output.invoice_tool import (
    INVOICE_SCHEMA,
    INVOICE_TOOL,
)
from eshopclaude.scripted_model import ScriptedModel

PREPARED = Path(__file__).with_name("prepared_responses.json")
DOCUMENTS = list(expected_records())


@pytest.fixture
def records():
    """The records of the three prepared responses."""
    model = ScriptedModel.load(PREPARED)
    found = {}
    for name in DOCUMENTS:
        request = extraction_request(load_document(name), "auto_strict")
        found[name] = record_of(model.create(**request))
    return found


# The schema


def objects_of(schema):
    """The schema and every object inside it."""
    yield schema
    for field in schema["properties"].values():
        if field.get("type") == "array":
            yield from objects_of(field["items"])


def test_the_schema_is_ready_for_strict():
    for one in objects_of(INVOICE_SCHEMA):
        assert one["additionalProperties"] is False
        assert one["required"] == list(one["properties"])


def test_every_keyword_is_one_that_a_strict_tool_accepts():
    allowed = {
        "type", "properties", "required", "additionalProperties", "items",
        "enum", "anyOf", "format", "description",
    }

    def keywords(value, names_of_fields=False):
        if isinstance(value, dict):
            for key, inner in value.items():
                if not names_of_fields:
                    yield key
                yield from keywords(inner, key == "properties")
        elif isinstance(value, list):
            for inner in value:
                yield from keywords(inner)

    assert set(keywords(INVOICE_SCHEMA)) <= allowed


def test_a_value_that_a_document_can_lack_may_be_null():
    null = {name for name, may in invoice_tool.rows(INVOICE_SCHEMA) if may}
    assert null == {
        "document_kind_detail", "supplier_number", "order_number",
        "due_date", "lines[].quantity", "lines[].quantity_words",
        "lines[].unit_price",
    }


def test_the_kind_has_a_way_out():
    kinds = INVOICE_SCHEMA["properties"]["document_kind"]["enum"]
    assert {"other", "unclear"} <= set(kinds)


def test_the_table_of_the_fields_is_the_one_of_the_readme(capsys):
    invoice_tool.main()
    printed = capsys.readouterr().out.rstrip("\n")
    folder = Path(invoice_tool.__file__).parent
    assert printed in (folder / "README.md").read_text(encoding="utf-8")


# The request


@pytest.mark.parametrize("setting", SETTINGS)
def test_a_request_holds_the_document_the_rules_and_one_tool(setting):
    request = extraction_request("INVOICE 1", setting)
    (message,) = request["messages"]
    assert "<document>\nINVOICE 1\n</document>" in message["content"]
    assert INVOICE_TOOL["name"] in message["content"]
    assert request["system"] == system_prompt()
    assert [one["name"] for one in request["tools"]] == ["extract_invoice"]


def test_the_two_settings_differ_in_two_places_only():
    guide = extraction_request("INVOICE 1", "forced_tool")
    today = extraction_request("INVOICE 1", "auto_strict")
    assert guide.pop("tool_choice") == {
        "type": "tool", "name": "extract_invoice",
    }
    assert today.pop("tool_choice") == {"type": "auto"}
    assert "strict" not in guide["tools"][0]
    assert today["tools"][0].pop("strict") is True
    assert guide == today
    assert "strict" not in INVOICE_TOOL  # the shared tool did not change


def test_the_rules_say_how_to_read_a_date_and_give_no_answer_away():
    rules = system_prompt()
    assert "day before the month" in rules
    for name in DOCUMENTS:
        document = load_document(name)
        for word in ("04/12/2026", "2026-12-04", "two dozen", "S-1043"):
            assert word not in rules
        assert document not in rules


# The answer


def test_the_prepared_records_follow_the_schema(records):
    for record in records.values():
        assert schema_errors(record, INVOICE_SCHEMA) == []


def test_the_prepared_records_say_what_the_documents_say(records):
    for name, record in records.items():
        assert differences(name, record) == []


def test_a_missing_due_date_is_null(records):
    assert "pay by" in load_document("alder-0417")
    assert records["alder-0417"]["due_date"] == "2026-12-04"
    assert "supply terms" in load_document("harbor-2231")
    assert records["harbor-2231"]["due_date"] is None


def test_another_kind_of_document_is_named(records):
    lotus = records["lotus-1188"]
    assert lotus["document_kind"] == "other"
    assert lotus["document_kind_detail"] == "proforma invoice"


def test_a_rough_amount_keeps_its_words(records):
    cables = records["harbor-2231"]["lines"][1]
    assert cables["quantity"] is None
    assert cables["quantity_words"] in load_document("harbor-2231")


def change(record, field, value):
    """A copy of a record with one other value."""
    return {**copy.deepcopy(record), field: value}


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("due_date", "in two weeks"),
        ("due_date", "04/12/2026"),
        ("document_kind", "proforma invoice"),
        ("stated_total", "8,420.00"),
        ("stated_total", None),
        ("supplier_vat", "DE1"),
    ],
)
def test_a_record_of_another_form_breaks_the_schema(records, field, value):
    record = change(records["alder-0417"], field, value)
    (error,) = schema_errors(record, INVOICE_SCHEMA)
    assert field in error


def test_a_field_that_is_left_out_breaks_the_schema(records):
    record = dict(records["harbor-2231"])
    del record["due_date"]
    (error,) = schema_errors(record, INVOICE_SCHEMA)
    assert "'due_date' is a required property" in error


def test_the_schema_does_not_see_a_wrong_value(records):
    # the limit of a schema: the form is right, and the values are not
    alder = records["alder-0417"]
    for wrong in (
        change(alder, "stated_total", 9000.0),
        change(alder, "due_date", "2026-04-12"),
        change(alder, "order_number", alder["invoice_number"]),
    ):
        assert schema_errors(wrong, INVOICE_SCHEMA) == []


def answer(stop_reason="tool_use", calls=1):
    """A prepared answer with a number of calls."""
    call = SimpleNamespace(type="tool_use", input={"a": 1})
    text = SimpleNamespace(type="text", text="Here is the record.")
    return SimpleNamespace(
        stop_reason=stop_reason, content=[text] + [call] * calls
    )


def test_text_before_the_call_is_no_problem():
    assert record_of(answer()) == {"a": 1}


@pytest.mark.parametrize(
    ("stop_reason", "calls", "reason"),
    [
        ("end_turn", 0, "end_turn"),
        ("max_tokens", 1, "max_tokens"),
        ("refusal", 0, "refusal"),
        ("schema_enforcement_failed", 1, "schema_enforcement_failed"),
        ("tool_use", 2, "2 tool calls"),
        ("tool_use", 0, "0 tool calls"),
    ],
)
def test_an_answer_without_one_complete_call_gives_no_record(
    stop_reason, calls, reason
):
    with pytest.raises(NoRecord, match=reason):
        record_of(answer(stop_reason, calls))


# The documents


def test_every_document_has_our_own_reading():
    names = {path.stem for path in INVOICE_DIR.glob("*.txt")}
    assert set(DOCUMENTS) <= names


def test_our_reading_stands_in_the_document():
    for name, expected in expected_records().items():
        document = load_document(name)
        for field in ("supplier_number", "invoice_number", "order_number"):
            assert expected[field] is None or expected[field] in document
        assert f"{expected['stated_total']:,.2f}" in document
        assert expected["due_date"] is not None or "pay by" not in document

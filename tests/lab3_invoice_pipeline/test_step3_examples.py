"""Step 3: the examples follow the rules that they teach.

These tests read the file prompts/examples.md. They hold for your own
examples too.
"""

import json
import re

import pytest

from eshopclaude.lab3_invoice_pipeline.compare import readings
from eshopclaude.lab3_invoice_pipeline.lab_tool import (
    EXAMPLES,
    errors_of,
    lab_request,
    lab_schema,
)
from eshopclaude.lab3_invoice_pipeline.mailbox import mailbox
from eshopclaude.s11_structured_output.extraction import schema_errors

EXAMPLE = re.compile(
    r"<example>\s*<document>\n(.*?)\n</document>\s*<record>\n(.*?)\n</record>"
    r"\s*<why>\n(.*?)\n</why>\s*</example>",
    re.DOTALL,
)


@pytest.fixture(scope="module")
def examples():
    found = EXAMPLE.findall(EXAMPLES.read_text(encoding="utf-8"))
    return [(text, json.loads(record), why) for text, record, why in found]


def test_there_are_two_to_four_examples(examples):
    assert 2 <= len(examples) <= 4


def test_every_record_is_a_right_record(examples):
    assert examples
    for _, record, _ in examples:
        assert schema_errors(record, lab_schema()) == []
        assert errors_of(record) == []


def test_every_example_says_why(examples):
    assert examples
    assert all(len(why.split()) >= 10 for _, _, why in examples)


def test_one_example_shows_a_null_that_is_right(examples):
    needed = ("supplier_number", "due_date", "currency", "order_number")
    assert any(
        record[field] is None for _, record, _ in examples for field in needed
    )


def test_an_example_is_no_document_that_the_model_reads_later(examples):
    assert examples
    later = {one["invoice_number"] for one in readings().values()}
    later |= {one.reading["invoice_number"] for one in mailbox().values()}
    for text, record, _ in examples:
        assert record["invoice_number"] in text
        assert record["invoice_number"] not in later


def test_the_examples_stand_after_the_rules(examples):
    assert examples
    without = lab_request("Read this.")["system"]
    with_them = lab_request("Read this.", examples=True)["system"]
    assert with_them.startswith(without)
    assert with_them.count("<example>") == len(examples)

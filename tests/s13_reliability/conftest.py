"""Prepared records for the tests of Section 13. No model is called."""

import copy
import re

import pytest

from eshopclaude.s13_reliability.documents import (
    BY_HAND,
    FIELDS,
    all_documents,
)


def read_by_hand(document):
    """The order number as the scanner shows it, in our form."""
    found = re.search(re.escape(BY_HAND) + r"PO-(\S{4})", document.text)
    return f"PO-{found.group(1)}" if found else None


def prepared_record(document):
    """A record as a careful model could give it. We wrote the rule.

    It reads every value right, but it cannot see a digit that the
    scanner took for another one.
    """
    record = {
        field: {"value": document.paper[field], "confidence": 0.99}
        for field in FIELDS
    }
    if document.kind == "scan":
        for field in FIELDS:
            record[field]["confidence"] = 0.97
        order = read_by_hand(document)
        record["order_number"] = {"value": order, "confidence": 0.96}
        if "S-#" in document.text:
            record["supplier_number"] = {"value": "S-2043", "confidence": 0.4}
    record["conflict_detected"] = document.name in ("pdf-14", "scan-24")
    record["conflict_note"] = None
    if record["conflict_detected"]:
        record["conflict_note"] = "A total."
    return copy.deepcopy(record)


@pytest.fixture(name="records")
def records_fixture():
    """One prepared record for every document."""
    return {
        name: prepared_record(one) for name, one in all_documents().items()
    }


@pytest.fixture(name="prepared_run")
def prepared_run_fixture(records):
    """The prepared records in the form of a kept run."""
    return {
        "date": "2026-12-25T00:00:00Z", "model": "a-prepared-model",
        "documents": {
            name: {"record": record, "errors": []}
            for name, record in records.items()
        },
    }

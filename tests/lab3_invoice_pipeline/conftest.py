"""Records and answers for the tests of lab 3. No model is called."""

import copy
from decimal import Decimal

import pytest


def full(reading):
    """A complete record with the values of a reading."""
    lines = []
    for one in reading["lines"]:
        quantity, price = one[:2] if len(one) == 3 else (None, None)
        lines.append({
            "description": "An item", "quantity": quantity,
            "quantity_words": None, "unit_price": price, "amount": one[-1],
        })
    wrong = reading["conflict_detected"]
    other = reading["document_kind"] == "other"
    return copy.deepcopy({
        "document_kind_detail": "payment reminder" if other else None,
        "supplier_name": "A supplier",
        **reading,
        "lines": lines,
        "conflict_note": "A number does not fit." if wrong else None,
        "calculated_total": float(
            sum(Decimal(str(one["amount"])) for one in lines)
        ),
    })


def prepared(record, stop_reason="tool_use"):
    """One response in the shape of the API. None: an answer in text."""
    block = {"type": "text", "text": "Here is the invoice."}
    if record is not None:
        block = {
            "type": "tool_use", "id": "toolu_prepared",
            "name": "extract_invoice", "input": record,
        }
    return {
        "id": "msg_prepared", "type": "message", "role": "assistant",
        "model": "a-prepared-model", "content": [block],
        "stop_reason": stop_reason, "stop_sequence": None,
        "usage": {"input_tokens": 2000, "output_tokens": 500},
    }


@pytest.fixture(name="full")
def full_fixture():
    return full


@pytest.fixture(name="prepared")
def prepared_fixture():
    return prepared

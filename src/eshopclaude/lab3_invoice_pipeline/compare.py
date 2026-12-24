"""Our own reading of a document, and what differs in a record."""

import json
from pathlib import Path
from typing import Any

LAB = Path(__file__).resolve().parents[3] / "labs" / "lab3"
DOCUMENTS = LAB / "documents"
MAY_BE_MISSING = ("supplier_number", "order_number", "due_date", "currency")
FIELDS = (
    "document_kind", "supplier_number", "invoice_number", "order_number",
    "invoice_date", "due_date", "currency", "lines", "stated_total",
    "conflict_detected",
)


def readings() -> dict[str, dict[str, Any]]:
    """What a person reads in the eight documents of the lab."""
    path = DOCUMENTS / "expected_records.json"
    return json.loads(path.read_text(encoding="utf-8"))


def sample() -> dict[str, str]:
    """The text of the eight documents, by their names."""
    return {
        name: (DOCUMENTS / f"{name}.txt").read_text(encoding="utf-8")
        for name in readings()
    }


def same_lines(ours: list[list[float]], lines: list[dict[str, Any]]) -> bool:
    """The same lines in any order.

    Ours are quantity, unit price and amount. A line of ours with one
    number is a charge, such as freight or tax: only its amount counts.
    """
    if len(ours) != len(lines):
        return False
    theirs = sorted(lines, key=lambda line: line["amount"])
    for our, line in zip(sorted(ours, key=lambda one: one[-1]), theirs):
        found = [line["quantity"], line["unit_price"], line["amount"]]
        if our != found[-len(our):]:
            return False
    return True


def differences(ours: dict[str, Any], record: dict[str, Any] | None) -> list:
    """The fields of a record that are not what we read."""
    if record is None:
        return list(FIELDS)
    return [
        name for name in FIELDS
        if not (
            same_lines(ours[name], record[name]) if name == "lines"
            else record[name] == ours[name]
        )
    ]


def right_way(ours: dict[str, Any]) -> str:
    """Where a document goes when every value is read right."""
    person = (
        ours["document_kind"] not in ("invoice", "credit_note")
        or ours["conflict_detected"]
        or ours["supplier_number"] is None
        or ours["currency"] is None
    )
    return "person" if person else "accepted"

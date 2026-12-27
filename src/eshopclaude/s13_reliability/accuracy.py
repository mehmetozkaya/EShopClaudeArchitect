"""How often the readings are right: by kind of document and by field.

One number for everything hides a weak place. So we compare the labeled
set value by value, and we count in cells: one kind of document, and
one field.
"""

from collections import defaultdict
from dataclasses import dataclass
from typing import Any, Iterable

from eshopclaude.s13_reliability.documents import FIELDS, Document

Cell = tuple[str, str]  # a kind of document, and a field
BANDS = (0.95, 0.70, 0.0)  # the lower ends, as the prompt explains them


@dataclass(frozen=True)
class Reading:
    """One value of one document, as the model gave it."""

    document: str
    kind: str
    field: str
    value: Any
    confidence: float

    @property
    def cell(self) -> Cell:
        """The kind of the document, and the field."""
        return self.kind, self.field


@dataclass(frozen=True)
class Checked:
    """A reading, and the answer of a person who looked at the paper."""

    reading: Reading
    right: bool


def readings_of(document: Document, record: dict[str, Any]) -> list[Reading]:
    """The six readings of one record."""
    return [
        Reading(
            document.name, document.kind, field,
            record[field]["value"], record[field]["confidence"],
        )
        for field in FIELDS
    ]


def check(document: Document, record: dict[str, Any]) -> list[Checked]:
    """Compare every reading with the value on the paper."""
    return [
        Checked(one, one.value == document.paper[one.field])
        for one in readings_of(document, record)
    ]


def by_cell(checked: Iterable[Checked]) -> dict[Cell, list[Checked]]:
    """The checked readings of every kind and field."""
    cells: dict[Cell, list[Checked]] = defaultdict(list)
    for one in checked:
        cells[one.reading.cell].append(one)
    return dict(cells)


def accuracy(checked: list[Checked]) -> float:
    """The part of the readings that is right."""
    return sum(one.right for one in checked) / len(checked)


def by_confidence(checked: list[Checked]) -> list[tuple[float, int, int]]:
    """For each band of confidence: its lower end, how many, how many right.

    This compares what the model says about itself with what is true.
    """
    rows, above = [], float("inf")
    for low in BANDS:
        band = [
            one for one in checked if low <= one.reading.confidence < above
        ]
        rows.append((low, len(band), sum(one.right for one in band)))
        above = low
    return rows

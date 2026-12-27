"""Which readings does a person check?

The limits come from the labeled set, one for each kind of document and
each field. Then every new reading takes one of two ways: automatic, or
to a person. A few automatic ones go to a person all the same: they
measure how good the automatic way still is.
"""

import random
from dataclasses import dataclass
from typing import Any, Iterable

from eshopclaude.s13_reliability.accuracy import (
    BANDS,
    Cell,
    Checked,
    Reading,
    accuracy,
    readings_of,
)
from eshopclaude.s13_reliability.documents import Document

# Our own numbers. The exam guide names none.
GOAL = 0.98  # so many of the automatic readings must be right
ENOUGH = 10  # a band with fewer checked readings proves nothing

LOST = "a retry lost this value"
NO_LIMIT = "no limit is safe here"
BELOW = "the confidence is below the limit"
CONFLICT = "the document contradicts itself"
ORDER = (LOST, NO_LIMIT, BELOW, CONFLICT)  # who a person looks at first


def safe_limit(cell: list[Checked]) -> float | None:
    """How far down the confidence of a cell can be trusted.

    It goes down band by band, 0.95 first and then 0.70. A band must
    prove itself with checked readings. Below 0.70 nothing is safe: the
    prompt says that nothing supports such a reading.
    None: no limit is safe, so a person checks the whole cell.
    """
    safe, upper = None, float("inf")
    for limit in BANDS[:-1]:
        kept = [one for one in cell if one.reading.confidence >= limit]
        band = [one for one in kept if one.reading.confidence < upper]
        if kept and accuracy(kept) < GOAL:
            break
        if len(band) >= ENOUGH:
            safe = limit
        upper = limit
    return safe


def lost_values(attempts: list[dict[str, Any]]) -> list[str]:
    """The fields that an earlier attempt had, and that are null now.

    An attempt is a plain record: a value for each field.
    """
    return [
        field
        for field, value in attempts[-1].items()
        if value is None
        and any(one.get(field) is not None for one in attempts[:-1])
    ]


@dataclass(frozen=True)
class Routed:
    """A reading and its way. An empty reason means automatic."""

    reading: Reading
    reason: str


def reason_for_a_person(
    reading: Reading,
    limits: dict[Cell, float | None],
    conflict: bool = False,
    lost: Iterable[str] = (),
) -> str:
    """Why a person checks this reading, or nothing."""
    if reading.field in lost:
        return LOST  # whatever the confidence is
    limit = limits.get(reading.cell)  # a new kind of document has none
    if limit is None:
        return NO_LIMIT
    if reading.confidence < limit:
        return BELOW
    return CONFLICT if conflict else ""


def route(
    document: Document,
    attempts: list[dict[str, Any]],
    limits: dict[Cell, float | None],
) -> list[Routed]:
    """The way of every reading of one document.

    attempts holds its records, the oldest first. Only the last one is
    routed, and the earlier ones show what a retry has lost.
    """
    readings = [readings_of(document, record) for record in attempts]
    lost = lost_values([{r.field: r.value for r in one} for one in readings])
    conflict = attempts[-1]["conflict_detected"]
    return [
        Routed(one, reason_for_a_person(one, limits, conflict, lost))
        for one in readings[-1]
    ]


def review_queue(routed: list[Routed]) -> list[Routed]:
    """What goes to a person, the most doubtful first."""
    waiting = [one for one in routed if one.reason]
    return sorted(
        waiting,
        key=lambda one: (ORDER.index(one.reason), one.reading.confidence),
    )


def stratified_sample(
    routed: list[Routed], each: int, seed: int
) -> list[Reading]:
    """Some automatic readings of every cell, picked by chance.

    Without the cells, a kind of document that is rare would often have
    no reading in the sample at all.
    """
    cells: dict[Cell, list[Reading]] = {}
    for one in routed:
        if not one.reason:
            cells.setdefault(one.reading.cell, []).append(one.reading)
    chance = random.Random(seed)
    picked = []
    for cell in sorted(cells):
        picked += chance.sample(cells[cell], min(each, len(cells[cell])))
    return picked

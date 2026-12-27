"""The accuracy table, the limits, the two ways and the sample.

It reads the kept live run, so it needs no key and calls no model.

Start it with: python -m eshopclaude.s13_reliability.routing_demo
"""

import json
import sys
from collections import Counter
from pathlib import Path
from typing import Any

from eshopclaude.s13_reliability.accuracy import (
    BANDS,
    Cell,
    Checked,
    Reading,
    accuracy,
    by_cell,
    by_confidence,
    check,
)
from eshopclaude.s13_reliability.confidence_tool import record_errors
from eshopclaude.s13_reliability.documents import (
    FIELDS,
    KINDS,
    Document,
    labeled_documents,
    new_documents,
)
from eshopclaude.s13_reliability.routing import (
    Routed,
    lost_values,
    reason_for_a_person,
    review_queue,
    route,
    safe_limit,
    stratified_sample,
)

ROOT = Path(__file__).resolve().parents[3]
KEPT = ROOT / "live" / "s13-confidence-routing" / "readings.json"
LAB3_RETRY = ROOT / "labs" / "lab3" / "recorded" / "step2_retry.json"
EACH, SEED = 1, 13  # one automatic reading of every cell
SHOWN = 8  # so many lines of the queue
Records = dict[str, dict[str, Any]]


def good_records(run: dict[str, Any]) -> Records:
    """The complete records of a run, by the name of the document."""
    return {
        name: one["record"]
        for name, one in run["documents"].items()
        if one["record"] and not record_errors(one["record"])
    }


def without_record(documents: list[Document], records: Records) -> list[str]:
    """What came back without a record. It must not get lost in silence."""
    missing = [one.name for one in documents if one.name not in records]
    if not missing:
        return []
    return [f"No record, so a person reads them whole: {', '.join(missing)}"]


def check_all(documents: list[Document], records: Records) -> list[Checked]:
    """Every reading of these documents, compared with the paper."""
    return [
        one
        for document in documents
        if document.name in records
        for one in check(document, records[document.name])
    ]


def limits_of(checked: list[Checked]) -> dict[Cell, float | None]:
    """The limit of every cell of the labeled set."""
    return {cell: safe_limit(one) for cell, one in by_cell(checked).items()}


def route_all(
    documents: list[Document],
    records: Records,
    limits: dict[Cell, float | None],
) -> list[Routed]:
    """The way of every reading of these documents."""
    return [
        one
        for document in documents
        if document.name in records
        # the batch has read every document one time: one attempt
        for one in route(document, [records[document.name]], limits)
    ]


def grid(cells: dict[Cell, str]) -> list[str]:
    """One text for every kind and field, as a table."""
    lines = [f"{'field':<17}" + "".join(f"{kind:>10}" for kind in KINDS)]
    for field in FIELDS:
        texts = (cells.get((kind, field), "-") for kind in KINDS)
        lines.append(f"{field:<17}" + "".join(f"{one:>10}" for one in texts))
    return lines


def accuracy_lines(checked: list[Checked]) -> list[str]:
    """The one number, and what it hides."""
    right = sum(one.right for one in checked)
    cells = {
        cell: f"{sum(one.right for one in part)}/{len(part)}"
        for cell, part in by_cell(checked).items()
    }
    return [
        f"The labeled set: {right} of {len(checked)} values are right, "
        f"{accuracy(checked):.1%}",
        "", *grid(cells),
    ]


def confidence_lines(checked: list[Checked]) -> list[str]:
    """What the model says about itself, and what is true."""
    lines = [f"{'confidence':<17}{'values':>10}{'right':>10}"]
    upper = [1.0, *BANDS]
    for (low, count, right), high in zip(by_confidence(checked), upper):
        name = f"{low:.2f} to 1.00" if high == 1.0 else (
            f"{low:.2f} to {high - 0.01:.2f}"
        )
        share = f"{right / count:.1%}" if count else "-"
        lines.append(f"{name:<17}{count:>10}{share:>10}")
    return lines


def limit_lines(limits: dict[Cell, float | None]) -> list[str]:
    """The limits. A person checks every value of a cell without one."""
    return grid({
        cell: "person" if limit is None else f"{limit:.2f}"
        for cell, limit in limits.items()
    })


def queue_lines(routed: list[Routed]) -> list[str]:
    """How many readings a person checks, and the first ones."""
    queue = review_queue(routed)
    reasons = Counter(one.reason for one in queue)
    lines = [
        f"The next day: {len(routed)} values, {len(routed) - len(queue)} "
        f"automatic, {len(queue)} to a person",
    ]
    lines += [f"  {count:>3}  {reason}" for reason, count in reasons.items()]
    lines += ["", "The first ones in the queue:"]
    for one in queue[:SHOWN]:
        reading = one.reading
        lines.append(
            f"  {reading.document:<10}{reading.field:<17}"
            f"{str(reading.value):<16}{reading.confidence:.2f}  {one.reason}"
        )
    return lines


def sample_lines(
    routed: list[Routed], documents: list[Document]
) -> list[str]:
    """The sample, checked by a person. Here the program plays this person."""
    papers = {one.name: one.paper for one in documents}

    def wrong(readings: list[Any]) -> list[str]:
        return [
            f"{one.document} {one.field}: {one.value}, and the paper says "
            f"{papers[one.document][one.field]}"
            for one in readings
            if one.value != papers[one.document][one.field]
        ]

    sample = stratified_sample(routed, EACH, SEED)
    automatic = [one.reading for one in routed if not one.reason]
    lines = [
        f"The sample: {len(sample)} automatic values, {EACH} of every cell, "
        f"{len(wrong(sample))} wrong",
        f"All {len(automatic)} automatic values: {len(wrong(automatic))} "
        "wrong. A real team cannot know this line.",
    ]
    return lines + [f"  {line}" for line in wrong(automatic)]


def lab3_lines() -> list[str]:
    """The gap of lab 3: a retry changed a value to null."""
    run = json.loads(LAB3_RETRY.read_text(encoding="utf-8"))
    lines = []
    for name, one in run["documents"].items():
        records = [answer["record"] for answer in one["answers"]]
        lost = lost_values(records)
        for field in lost:
            before = next(r[field] for r in records if r[field] is not None)
            # the lab had no confidence, so we try the highest one
            sure = Reading(name, "lab 3", field, None, 1.0)
            reason = reason_for_a_person(sure, {sure.cell: 0.95}, lost=lost)
            lines += [
                f"{name}: {field} was {before}, and it is null after the "
                "retry.",
                f"  The loop of the lab said: {one['goes_to']}",
                f"  The router, even at a confidence of 1.00: {reason}",
            ]
    return lines


def report(run: dict[str, Any]) -> str:
    """Everything, as one text."""
    records = good_records(run)
    labeled, new = labeled_documents(), new_documents()
    checked = check_all(labeled, records)
    limits = limits_of(checked)
    routed = route_all(new, records, limits)
    parts = [
        accuracy_lines(checked) + without_record(labeled, records),
        ["What the model says about itself, in the labeled set:", "",
         *confidence_lines(checked)],
        ["The limits. A person checks every value of a cell without one:",
         "", *limit_lines(limits)],
        queue_lines(routed) + without_record(new, records),
        sample_lines(routed, new),
        ["Lab 3, step 2, with the rule for a lost value:", *lab3_lines()],
    ]
    return "\n\n".join("\n".join(part) for part in parts)


def main() -> int:
    """Print the report of the kept run."""
    if not KEPT.exists():
        print("There is no kept run yet. Make the live run first:")
        print("python -m eshopclaude.s13_reliability.live_run")
        return 1
    run = json.loads(KEPT.read_text(encoding="utf-8"))
    print(f"Kept live run of {run['date']}, model {run['model']}")
    print()
    print(report(run))
    return 0


if __name__ == "__main__":
    sys.exit(main())

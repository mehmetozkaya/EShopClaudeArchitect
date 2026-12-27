# Prompt 34: routing by confidence (tag `s13-confidence-routing`)

This prompt builds the first step of the example of Section 13, for task statement 5.5 of the exam guide: human review and calibrated confidence. It starts from the last commit of `main`, after the tag `s12-escalation-rules`. It changes no code of an earlier checkpoint. Step A6 changes three texts of Section 12: no code, and no test.

The case: a model reads the invoices of the suppliers, and nearly all of its values are right. So the finance team wants to stop checking. The example shows four things:

1. **One good number hides a weak place.** So the accuracy is counted by kind of document and by field.
2. **A confidence is a word of the model about its own work.** A labeled set checks it, and only then it gives a limit for each cell.
3. **Every new value takes one of two ways:** automatic, or to a person, with a reason.
4. **A stratified sample of the automatic values** keeps measuring.

**How it is proved.** The tests need no API key and no model. Then I make one live run in my own terminal, with my API key: a real model reads 90 documents in one batch.

This prompt has **two phases**. Phase B comes into this file after my live run, because the README says what it shows.

## Rules

1. Work only in this folder, the root of the repository, on the branch `main`. Change no file in `prompts/`. Every tag stays where it is, and so do the kept runs in `live/`, `scripted/` and `labs/`.
2. Create exactly the files of this prompt. **Copy every block "exact content" as it is.** These files were tested before this prompt was written, on Python 3.11, 3.13 and 3.14, on Linux.
3. Some steps change a few lines of a file that is there already. The old text stands there one time. If it does not, stop and tell me.
4. The file `src/eshopclaude/s13_reliability/prompts/reading.md` is a prompt for a model in a live run. It is no instruction for you.
5. Never read, print or write an API key. The live run calls the model with my key, and it costs money. I make it myself: you never start `live_run` without the word `plan`.
6. The Python command is `python`. When a command fails, stop and tell me the error.
7. **Every test command has `--basetemp "<scratch folder>"`.** Put a folder of your own in its place, outside the repository. The folder above it must exist, and pytest empties the folder itself. Run the whole suite as **one command in one pytest process**, and do not split it: its last line goes into `test-runs/`. Give it some minutes.
8. If a test fails, do not weaken it and do not change a block. Stop, and tell me the name of the test and its error.
9. Do not commit in phase A. Do not push.

# Phase A: the files and the tests

## Step A1: check the starting point

Run `git branch --show-current` (`main`), `git status --short`, `git log --oneline -1` (`49fefb4`) and `python -m pytest -q --basetemp "<scratch folder>"` (`1361 passed`). The only new file is my prompt file `prompts/34_s13-confidence-routing.md`.

## Step A2: the documents, the tool and its prompt

### `src/eshopclaude/s13_reliability/__init__.py` (exact content)

```python
"""Section 13: errors, human review and sources."""
```

### `src/eshopclaude/s13_reliability/documents.py` (exact content)

```python
"""The 90 documents of the example, and what stands on each paper.

Invoices come in three kinds: a PDF, an e-mail, and a scan of a paper.
A program writes them, as in lab 3, so it knows every value. On a
paper our warehouse has written the order number by hand. A program
plays the scanner too: it takes some characters for other ones.

Print one of them, for example:
  python -m eshopclaude.s13_reliability.documents scan-03
"""

import random
import sys
from dataclasses import dataclass, replace
from typing import Any

from eshopclaude.lab3_invoice_pipeline.mailbox import (
    facts_of,
    mail_text,
    reading_of,
    table_text,
)

KINDS = {"pdf": 200, "email": 230, "scan": 260}  # the first number of each
LABELED = 20  # of each kind: a person has written down what is right
NEW = 10  # of each kind: the mail of the next day
FIELDS = (
    "invoice_number", "order_number", "supplier_number", "invoice_date",
    "due_date", "stated_total",
)
BY_HAND = "Order no., written by hand in our warehouse: "
# The scanner: how often it misses, and what it writes then.
PRINT = {"0": "O", "1": "l", "5": "S", "8": "B"}  # a letter: easy to see
HAND = {"0": "6", "1": "7", "3": "8", "4": "9", "7": "1", "8": "3"}
PRINT_MISS, HAND_MISS, SMUDGE = 0.05, 0.10, 0.01


@dataclass(frozen=True)
class Document:
    """One document: the text that we get, and the values on the paper."""

    name: str
    kind: str
    text: str
    paper: dict[str, Any]


def scanned(text: str, chance: random.Random) -> str:
    """What the scanner makes of a paper. # is a character it cannot read."""
    lines = []
    for line in text.splitlines():
        hand = line.startswith(BY_HAND)
        looks_like, miss = (HAND, HAND_MISS) if hand else (PRINT, PRINT_MISS)
        new = ""
        for sign in line:
            dice = chance.random()
            if sign.isdigit() and dice < SMUDGE:
                sign = "#"
            elif sign in looks_like and dice < SMUDGE + miss:
                sign = looks_like[sign]
            new += sign
        lines.append(new)
    return "\n".join(lines) + "\n"


def paper_text(number: int) -> str:
    """A printed invoice, with our order number written by hand."""
    facts = facts_of(number, "table")
    lines = table_text(replace(facts, order=None)).splitlines()
    if facts.order:
        place = lines.index(f"Customer no.: {40000 + number}")
        lines.insert(place + 1, BY_HAND + facts.order)
    return "\n".join(lines) + "\n"


def make(kind: str, k: int) -> Document:
    """Document k of a kind. The same call gives the same document."""
    number = KINDS[kind] + k
    form = "mail" if kind == "email" else "table"
    facts = facts_of(number, form)
    if kind == "scan":
        text = scanned(paper_text(number), random.Random(f"scan {number}"))
    else:
        text = mail_text(facts) if form == "mail" else table_text(facts)
    reading = reading_of(facts)
    paper = {field: reading[field] for field in FIELDS}
    return Document(f"{kind}-{k:02d}", kind, text, paper)


def labeled_documents() -> list[Document]:
    """The labeled set: 20 documents of each kind."""
    return [make(kind, k) for kind in KINDS for k in range(1, LABELED + 1)]


def new_documents() -> list[Document]:
    """The next day: ten more of each kind, which nobody has checked."""
    days = range(LABELED + 1, LABELED + NEW + 1)
    return [make(kind, k) for kind in KINDS for k in days]


def all_documents() -> dict[str, Document]:
    """All 90 documents by their names."""
    return {one.name: one for one in labeled_documents() + new_documents()}


def main(arguments: list[str]) -> int:
    """Print the names, or one document with the values on its paper."""
    made = all_documents()
    if len(arguments) != 1 or arguments[0] not in made:
        print(f"{len(made)} documents: {', '.join(made)}")
        return 0 if not arguments else 2
    document = made[arguments[0]]
    print(document.text)
    print("What stands on the paper:")
    for field, value in document.paper.items():
        print(f"  {field:<17}{value}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
```

### `src/eshopclaude/s13_reliability/prompts/reading.md` (exact content)

```markdown
You read the documents that the suppliers of the EShopClaude shop send, and you record six values of each one.

Rules for the values:

- **Dates:** write YYYY-MM-DD. Our suppliers write the day before the month, so 03/11/2026 is 2026-11-03.
- **Amounts:** a number with a point and without a currency sign. 1,250.00 is 1250.00.
- **Order numbers:** ours are PO- and four digits. 7752, PO 7752 and PO-7752/2 are all PO-7752.
- **Supplier numbers:** ours are S- and four digits.
- **Null:** the document prints no such value. Do not work it out from another value.

Some documents are scans. The scanner can take one character for another one, and it writes # for a character that it cannot read. The value on the paper counts: record the one that stands there, as well as you can say it.

Rules for the confidence, a number from 0 to 1. It says how sure you are that your value is the one on the paper:

- **0.95 and more:** every character is clear, and nothing in the document speaks against the value.
- **0.70 to 0.94:** a character is not clear, and something else in the document supports your reading.
- **Below 0.70:** a character is not clear, and nothing else supports your reading.
- A null has a confidence too: how sure you are that the document prints no such value.

**conflict_detected** is true only when the document contradicts itself, for example when its amounts do not add up to its total. conflict_note then says what does not fit.
```

### `src/eshopclaude/s13_reliability/confidence_tool.py` (exact content)

```python
"""The tool of the reading: every value comes with its confidence.

The model fills in the tool, as in Section 11. A confidence is a word
of the model about its own work. Nobody has checked it yet.
"""

from pathlib import Path
from typing import Any

from eshopclaude.s11_structured_output.extraction import (
    build_request,
    schema_errors,
)
from eshopclaude.s11_structured_output.invoice_tool import INVOICE_SCHEMA
from eshopclaude.s13_reliability.documents import FIELDS

PROMPT = Path(__file__).resolve().parent / "prompts" / "reading.md"
SETTING = "auto_strict"  # the default model refuses a forced tool
MAX_TOKENS = 4000  # the thinking of the model counts toward this limit


def with_confidence(value: dict[str, Any]) -> dict[str, Any]:
    """The schema of one value and of its confidence."""
    return {
        "type": "object",
        "properties": {
            "value": value,
            "confidence": {
                "type": "number",
                "description": "From 0 to 1, by the rules of the prompt.",
            },
        },
        "required": ["value", "confidence"],
        "additionalProperties": False,
    }


READING_SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {
        **{
            field: with_confidence(INVOICE_SCHEMA["properties"][field])
            for field in FIELDS
        },
        "conflict_detected": {"type": "boolean"},
        "conflict_note": {
            "type": ["string", "null"],
            "description": "What does not fit. Null when nothing is wrong.",
        },
    },
    "required": [*FIELDS, "conflict_detected", "conflict_note"],
    "additionalProperties": False,
}

READING_TOOL: dict[str, Any] = {
    "name": "record_reading",
    "description": (
        "Record six values of one supplier document, each one with your "
        "confidence. Call it one time for each document."
    ),
    "input_schema": READING_SCHEMA,
}


def reading_request(text: str) -> dict[str, Any]:
    """The request that reads one document."""
    message = (
        f"Record this document with the tool {READING_TOOL['name']}.\n\n"
        f"<document>\n{text.strip()}\n</document>"
    )
    system = PROMPT.read_text(encoding="utf-8")
    request = build_request(message, SETTING, READING_TOOL, system)
    return {**request, "max_tokens": MAX_TOKENS}


def record_errors(record: Any) -> list[str]:
    """What is wrong with the form of a record. A schema has no 0 to 1."""
    errors = schema_errors(record, READING_SCHEMA)
    if errors:
        return errors
    return [
        f"{field}: {record[field]['confidence']} is no confidence"
        for field in FIELDS
        if not 0 <= record[field]["confidence"] <= 1
    ]
```

## Step A3: the accuracy, the routing and the live run

### `src/eshopclaude/s13_reliability/accuracy.py` (exact content)

```python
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
```

### `src/eshopclaude/s13_reliability/routing.py` (exact content)

```python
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
```

### `src/eshopclaude/s13_reliability/routing_demo.py` (exact content)

```python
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
```

### `src/eshopclaude/s13_reliability/live_run.py` (exact content)

```python
"""One live run: a real model reads the 90 documents, in one batch.

  python -m eshopclaude.s13_reliability.live_run plan
  python -m eshopclaude.s13_reliability.live_run

plan needs no key, and it sends nothing. The run needs an API key and
the package anthropic, and it costs money. Most batches end within an
hour, and the limit is 24 hours. Stop the waiting with Ctrl+C when you
want: the same command goes on with the same batch.

The kept files are in live/s13-confidence-routing/.
"""

import json
import os
import platform
import sys
from pathlib import Path
from typing import Any

from eshopclaude.lab3_invoice_pipeline.batch import (
    PRICE_IN,
    PRICE_OUT,
    price,
)
from eshopclaude.lab3_invoice_pipeline.live_run import (
    now,
    refused,
    wait_for,
)
from eshopclaude.s03_agentic_loops.live_loop import NO_KEY, NO_PACKAGE
from eshopclaude.s11_structured_output.batch_plan import match
from eshopclaude.s13_reliability.confidence_tool import (
    MAX_TOKENS,
    reading_request,
    record_errors,
)
from eshopclaude.s13_reliability.documents import FIELDS, all_documents
from eshopclaude.settings import DEFAULT_MODEL, MODEL

COMMAND = "python -m eshopclaude.s13_reliability.live_run"
FOLDER = Path(__file__).resolve().parents[3] / "live" / (
    "s13-confidence-routing"
)
SENT = "batch_sent.json"  # not in git: the batch that is on its way
# A guess for one document, from the runs of lab 3.
TOKENS_IN, TOKENS_OUT = 2700, 700


class RunFailed(Exception):
    """The run cannot start or go on. The message says why."""


def requests() -> list[dict[str, Any]]:
    """One request for each document. Its name is the custom_id."""
    return [
        {"custom_id": name, "params": reading_request(document.text)}
        for name, document in all_documents().items()
    ]


def plan_lines() -> list[str]:
    """What the batch will cost, before anything is sent."""
    count = len(all_documents())
    usual = price(count * TOKENS_IN, count * TOKENS_OUT, batch=True)
    most = price(count * TOKENS_IN, count * MAX_TOKENS, batch=True)
    return [
        f"The batch: {count} requests, one for each document",
        f"The price: about {usual:.2f} US dollars. If every answer has its "
        "full length:",
        f"  {most:.2f} US dollars",
        f"  (half of {PRICE_IN:.2f} and {PRICE_OUT:.2f} US dollars for a "
        f"million tokens, {DEFAULT_MODEL})",
        "The time: most batches end within 1 hour, and the limit is 24 hours.",
    ]


def send(client: Any, folder: Path) -> str:
    """Send the batch one time, and write down its ID at once."""
    # no second try by itself: it could send, and bill, the batch twice
    once = client.with_options(max_retries=0)
    batch = once.messages.batches.create(requests=requests())
    folder.mkdir(parents=True, exist_ok=True)
    (folder / SENT).write_text(
        json.dumps({"id": batch.id}) + "\n", encoding="utf-8"
    )
    print(f"The batch is on its way: {batch.processing_status}.")
    return batch.id


def answer_of(result: dict[str, Any]) -> dict[str, Any]:
    """One result of the batch for the kept file, without its IDs."""
    if result["type"] != "succeeded":
        error = result.get("error", {}).get("error", {})
        errors = [f"{error.get('type', result['type'])}: no answer"]
        return {"stop_reason": None, "record": None, "errors": errors}
    message = result["message"]
    calls = [
        one["input"] for one in message["content"] if one["type"] == "tool_use"
    ]
    record = None
    errors = [f"no record: the stop reason is {message['stop_reason']}"]
    if message["stop_reason"] == "tool_use" and len(calls) == 1:
        record = calls[0]
        errors = record_errors(record)
    return {
        "model": message["model"],
        "stop_reason": message["stop_reason"],
        "input_tokens": message["usage"]["input_tokens"],
        "output_tokens": message["usage"]["output_tokens"],
        "record": record,
        "errors": errors,
    }


def run_to_text(run: dict[str, Any]) -> str:
    """The run for a reader: one line for each document."""
    documents = all_documents()
    lines = [
        f"Live run of {run['date']}, model {run['model']}, "
        f"anthropic {run['sdk']}",
        f"Command: {run['command']}",
        f"Requests: {len(run['documents'])} in one batch, tokens: "
        f"{run['input_tokens']:,} in, {run['output_tokens']:,} out",
        f"Price: {run['price']:.2f} US dollars, at half of the list price "
        "of that day",
        "",
        "Every value has its confidence behind it. !! marks a value that "
        "is not the one",
        "on the paper: we know the paper, and the model did not.",
        f"The order of the values: {', '.join(FIELDS)}",
        "",
    ]
    for name, one in run["documents"].items():
        if not one["record"] or one["errors"]:
            lines.append(f"{name}: {'; '.join(one['errors'])}")
            continue
        texts = []
        for field in FIELDS:
            got = one["record"][field]
            mark = "" if got["value"] == documents[name].paper[field] else "!!"
            texts.append(f"{mark}{got['value']} {got['confidence']:.2f}")
        lines.append(f"{name}: {' | '.join(texts)}")
        if one["record"]["conflict_detected"]:
            lines.append(f"  conflict: {one['record']['conflict_note']}")
    return "\n".join(lines) + "\n"


def make_run(client: Any, sdk: str, folder: Path) -> str:
    """Send the batch or go on with it, and keep what came back."""
    sent = folder / SENT
    if sent.exists():
        batch_id = json.loads(sent.read_text(encoding="utf-8"))["id"]
        print("A batch is on its way already. This run goes on with it.")
    else:
        print("\n".join(plan_lines()))
        if input("Send it? Type yes: ").strip().lower() != "yes":
            raise RunFailed("Nothing was sent.")
        batch_id = send(client, folder)
    wait_for(client, batch_id)
    results = [
        one.to_dict() for one in client.messages.batches.results(batch_id)
    ]
    # a batch gives its results in any order: the custom_id finds them
    found = match([{"custom_id": name} for name in all_documents()], results)
    answers = {name: answer_of(result) for name, result in found.items()}
    models = {one["model"] for one in answers.values() if "model" in one}
    tokens_in = sum(one.get("input_tokens", 0) for one in answers.values())
    tokens_out = sum(one.get("output_tokens", 0) for one in answers.values())
    run = {
        "kind": "live run",
        "date": now(),
        "command": COMMAND,
        "python": platform.python_version(),
        "sdk": sdk,
        "asked_model": MODEL,
        "model": ", ".join(sorted(models)),
        "input_tokens": tokens_in,
        "output_tokens": tokens_out,
        "price": round(price(tokens_in, tokens_out, batch=True), 4),
        "documents": answers,
    }
    text = run_to_text(run)
    kept = json.dumps(run, indent=1, ensure_ascii=False) + "\n"
    (folder / "readings.json").write_text(kept, encoding="utf-8")
    (folder / "readings.txt").write_text(text, encoding="utf-8")
    sent.unlink()
    return text


def main(arguments: list[str]) -> int:
    """Print the plan, or make the run."""
    # a terminal that cannot show a sign of the answer prints "?"
    sys.stdout.reconfigure(errors="replace")  # type: ignore[union-attr]
    if arguments == ["plan"]:
        print("\n".join(plan_lines()))
        print("Nothing was sent.")
        return 0
    if arguments:
        print("The only word that this command knows is: plan")
        return 2
    if not os.environ.get("ANTHROPIC_API_KEY"):
        print(NO_KEY)
        return 1
    try:
        import anthropic
    except ImportError:
        print(NO_PACKAGE)
        return 1
    client = anthropic.Anthropic()  # reads ANTHROPIC_API_KEY
    print(f"Model: {MODEL}")
    try:
        text = make_run(client, anthropic.__version__, FOLDER)
    except RunFailed as error:
        print(error)
        return 1
    except (anthropic.APIError, KeyboardInterrupt) as error:
        print(f"The run stopped. {error}")
        if (FOLDER / SENT).exists():
            print("The batch is safe. The same command goes on with it.")
        elif refused(error):
            print("Nothing was sent.")
        else:
            print(
                "It is not sure if the batch was sent. Look for it in the "
                "Claude Console\nbefore you start again: it can be there."
            )
        return 1
    print()
    print(text)
    print("Kept: live/s13-confidence-routing/readings.json, readings.txt")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
```

## Step A4: the tests

### `tests/s13_reliability/conftest.py` (exact content)

```python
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
```

### `tests/s13_reliability/test_documents.py` (exact content)

```python
"""The documents: the program knows what stands on every paper."""

import random

import pytest

from eshopclaude.s13_reliability.documents import (
    BY_HAND,
    FIELDS,
    KINDS,
    all_documents,
    labeled_documents,
    main,
    make,
    new_documents,
    scanned,
)


def test_there_are_60_labeled_and_30_new_documents():
    assert len(labeled_documents()) == 60
    assert len(new_documents()) == 30
    assert len(all_documents()) == 90
    texts = [one.text for one in all_documents().values()]
    assert len(set(texts)) == 90


@pytest.mark.parametrize("kind", KINDS)
def test_every_kind_has_the_same_number_of_documents(kind):
    assert sum(one.kind == kind for one in labeled_documents()) == 20
    assert sum(one.kind == kind for one in new_documents()) == 10


def test_the_same_number_gives_the_same_document():
    assert make("scan", 4) == make("scan", 4)


def test_every_paper_has_six_values():
    for one in all_documents().values():
        assert tuple(one.paper) == FIELDS
        assert one.paper["invoice_number"] and one.paper["stated_total"]


def test_only_a_scan_has_a_number_written_by_hand():
    for one in all_documents().values():
        by_hand = BY_HAND in one.text
        has_order = one.paper["order_number"] is not None
        assert by_hand == (one.kind == "scan" and has_order), one.name


def test_the_scanner_changed_five_order_numbers_of_twenty():
    wrong = [
        one.name for one in labeled_documents()
        if one.kind == "scan" and one.paper["order_number"]
        and BY_HAND + one.paper["order_number"] not in one.text
    ]
    assert wrong == ["scan-04", "scan-13", "scan-15", "scan-17", "scan-19"]


def test_in_our_print_a_digit_becomes_a_letter_and_never_another_digit():
    text = "TOTAL 1058 " * 400 + "\n"
    after = scanned(text, random.Random(1))
    for before, now in zip(text, after):
        assert before == now or now == "#" or not now.isdigit()
    assert "O" in after.replace("TOTAL", "") and "#" in after


def test_a_pdf_and_an_email_show_what_the_paper_says():
    for one in all_documents().values():
        if one.kind != "scan":
            assert one.paper["invoice_number"] in one.text
            assert f"{one.paper['stated_total']:,.2f}" in one.text


def test_the_command_prints_one_document(capsys):
    assert main(["scan-04"]) == 0
    text = capsys.readouterr().out
    assert BY_HAND + "PO-8069" in text  # what the scanner wrote
    assert "order_number     PO-8064" in text  # what stands on the paper
    assert main(["nothing"]) == 2
```

### `tests/s13_reliability/test_accuracy.py` (exact content)

```python
"""The accuracy table, on prepared records."""

import copy

import pytest

from eshopclaude.s13_reliability.accuracy import (
    Checked,
    Reading,
    accuracy,
    by_cell,
    by_confidence,
    check,
    readings_of,
)
from eshopclaude.s13_reliability.confidence_tool import (
    PROMPT,
    READING_SCHEMA,
    READING_TOOL,
    reading_request,
    record_errors,
)
from eshopclaude.s13_reliability.documents import (
    FIELDS,
    labeled_documents,
    make,
)


@pytest.fixture(name="checked")
def checked_fixture(records):
    return [
        one for document in labeled_documents()
        for one in check(document, records[document.name])
    ]


def test_a_good_total_hides_a_weak_cell(checked):
    assert len(checked) == 360
    assert f"{accuracy(checked):.1%}" == "98.3%"
    cells = by_cell(checked)
    assert accuracy(cells["scan", "order_number"]) == 0.75
    others = [
        accuracy(part) for cell, part in cells.items()
        if cell != ("scan", "order_number")
    ]
    assert min(others) == 0.95


def test_every_kind_and_field_has_its_cell(checked):
    cells = by_cell(checked)
    assert len(cells) == 18
    assert {len(part) for part in cells.values()} == {20}


def test_a_reading_keeps_its_confidence(records):
    document = make("scan", 4)
    readings = readings_of(document, records["scan-04"])
    assert [one.field for one in readings] == list(FIELDS)
    order = readings[1]
    assert (order.value, order.confidence) == ("PO-8069", 0.96)
    assert order.cell == ("scan", "order_number")


def test_a_null_is_right_when_the_paper_has_no_value(records):
    document = make("pdf", 2)
    assert document.paper["due_date"] is None
    due = check(document, records["pdf-02"])[4]
    assert due.right
    records["pdf-02"]["due_date"]["value"] = "2027-01-01"
    assert not check(document, records["pdf-02"])[4].right


def test_a_null_is_wrong_when_the_paper_has_a_value(records):
    document = make("pdf", 1)
    records["pdf-01"]["order_number"]["value"] = None
    assert document.paper["order_number"] == "PO-8001"
    assert not check(document, records["pdf-01"])[1].right


def test_the_bands_count_every_reading_one_time(checked):
    rows = by_confidence(checked)
    assert sum(count for _, count, _ in rows) == len(checked)
    # the five wrong order numbers are in the highest band
    assert rows == [(0.95, 359, 354), (0.70, 0, 0), (0.0, 1, 0)]


def test_a_border_belongs_to_the_band_above_it():
    readings = [
        Checked(Reading("d", "pdf", "due_date", "x", confidence), True)
        for confidence in (1.0, 0.95, 0.94, 0.70, 0.69, 0.0)
    ]
    assert [count for _, count, _ in by_confidence(readings)] == [2, 2, 2]


def test_the_request_asks_for_a_value_and_its_confidence():
    request = reading_request(make("pdf", 1).text)
    assert request["tool_choice"] == {"type": "auto"}
    assert request["tools"][0]["strict"] is True
    assert request["system"] == PROMPT.read_text(encoding="utf-8")
    assert "AP-2026-5201" in request["messages"][0]["content"]
    for field in FIELDS:
        one = READING_SCHEMA["properties"][field]
        assert one["required"] == ["value", "confidence"]
    assert "strict" not in READING_TOOL


def test_the_request_does_not_say_what_stands_on_the_paper():
    document = make("scan", 4)
    text = str(reading_request(document.text))
    assert "PO-8069" in text
    assert document.paper["order_number"] not in text


def test_a_record_has_the_form_of_the_schema(records):
    record = records["pdf-01"]
    assert record_errors(record) == []
    wrong = copy.deepcopy(record)
    wrong["due_date"]["confidence"] = 95
    assert record_errors(wrong) == ["due_date: 95 is no confidence"]
    del wrong["order_number"]
    assert "order_number" in record_errors(wrong)[0]
```

### `tests/s13_reliability/test_routing.py` (exact content)

```python
"""The limits, the two ways, the queue and the sample."""

import copy

import pytest

from eshopclaude.s13_reliability.accuracy import Checked, Reading
from eshopclaude.s13_reliability.routing import (
    BELOW,
    CONFLICT,
    LOST,
    NO_LIMIT,
    Routed,
    lost_values,
    reason_for_a_person,
    review_queue,
    route,
    safe_limit,
    stratified_sample,
)
from eshopclaude.s13_reliability.routing_demo import (
    KEPT,
    check_all,
    lab3_lines,
    limits_of,
    main,
    report,
    route_all,
)
from eshopclaude.s13_reliability.documents import (
    FIELDS,
    labeled_documents,
    make,
    new_documents,
)


def reading(confidence=0.99, field="due_date", kind="pdf", value="x"):
    return Reading("doc", kind, field, value, confidence)


def cell(*rows):
    """Checked readings from pairs: how many, confidence, right."""
    return [
        Checked(reading(confidence), right)
        for count, confidence, right in rows
        for _ in range(count)
    ]


LIMITS = {("pdf", "due_date"): 0.90, ("scan", "order_number"): None}


def test_the_limit_goes_down_as_long_as_every_band_proves_itself():
    assert safe_limit(cell((10, 0.99, True), (10, 0.80, True))) == 0.70
    assert safe_limit(cell((10, 0.99, True), (10, 0.80, False))) == 0.95


def test_a_band_with_few_readings_proves_nothing():
    assert safe_limit(cell((11, 0.99, True), (9, 0.80, True))) == 0.95
    assert safe_limit(cell((9, 0.99, True))) is None


def test_one_lucky_low_value_does_not_pull_the_limit_down():
    assert safe_limit(cell((19, 0.99, True), (1, 0.50, True))) == 0.95


def test_below_the_lowest_band_nothing_is_safe():
    assert safe_limit(cell((10, 0.99, True), (10, 0.69, True))) == 0.95
    assert safe_limit(cell((20, 0.60, True))) is None


def test_a_cell_whose_values_all_stand_in_the_second_band():
    assert safe_limit(cell((20, 0.90, True))) == 0.70
    assert safe_limit(cell((2, 0.96, True), (18, 0.90, True))) == 0.70


def test_the_border_belongs_to_its_band():
    assert safe_limit(cell((10, 0.95, True))) == 0.95
    assert safe_limit(cell((10, 0.95, True), (10, 0.70, True))) == 0.70


def test_no_limit_when_the_wrong_ones_are_as_sure_as_the_right_ones():
    assert safe_limit(cell((15, 0.97, True), (5, 0.97, False))) is None


def test_no_limit_when_a_wrong_one_is_the_surest_of_all():
    assert safe_limit(cell((19, 0.90, True), (1, 0.99, False))) is None


def test_many_right_values_below_do_not_repair_the_highest_band():
    assert safe_limit(cell((1, 0.99, False), (99, 0.80, True))) is None


def test_the_goal_is_98_percent():
    assert safe_limit(cell((98, 0.99, True), (2, 0.99, False))) == 0.95
    assert safe_limit(cell((97, 0.99, True), (3, 0.99, False))) is None


def test_a_reading_at_the_limit_is_automatic():
    assert reason_for_a_person(reading(0.90), LIMITS) == ""
    assert reason_for_a_person(reading(0.89), LIMITS) == BELOW


def test_a_cell_without_a_limit_goes_to_a_person_at_any_confidence():
    one = reading(1.0, "order_number", "scan")
    assert reason_for_a_person(one, LIMITS) == NO_LIMIT


def test_a_new_kind_of_document_goes_to_a_person():
    assert reason_for_a_person(reading(1.0, kind="photo"), LIMITS) == NO_LIMIT


def test_a_document_that_contradicts_itself_goes_to_a_person():
    assert reason_for_a_person(reading(1.0), LIMITS, conflict=True) == CONFLICT
    # a stronger reason stays: it decides the place in the queue
    assert reason_for_a_person(reading(0.1), LIMITS, conflict=True) == BELOW


def test_a_lost_value_goes_to_a_person_whatever_its_confidence_is():
    one = reading(1.0, value=None)
    assert reason_for_a_person(one, LIMITS, lost=["due_date"]) == LOST
    assert reason_for_a_person(one, LIMITS, lost=["order_number"]) == ""


def test_lost_means_there_before_and_null_now():
    first = {"order_number": "7752", "due_date": None, "currency": "EUR"}
    last = {"order_number": None, "due_date": None, "currency": "EUR"}
    assert lost_values([first, last]) == ["order_number"]
    assert lost_values([first, last, first]) == []
    assert lost_values([last]) == []
    assert lost_values([first, last, last]) == ["order_number"]
    assert lost_values([last, first, last]) == ["order_number"]


def test_the_kept_run_of_lab_3_has_one_lost_value():
    lines = lab3_lines()
    assert len(lines) == 3
    assert lines[0].startswith("alder-0452: order_number was 7752")
    assert lines[1].endswith("said: accepted")
    assert lines[2].endswith("1.00: a retry lost this value")


def test_the_router_compares_the_attempts_of_a_document(records):
    document = make("pdf", 1)
    first = records["pdf-01"]
    last = copy.deepcopy(first)
    last["order_number"] = {"value": None, "confidence": 1.0}
    limits = {("pdf", field): 0.95 for field in FIELDS}
    routed = route(document, [first, last], limits)
    assert [one.reason for one in routed] == ["", LOST, "", "", "", ""]
    assert routed[1].reading.value is None
    routed = route(document, [last], limits)
    assert not any(one.reason for one in routed)


def test_the_queue_starts_with_the_most_doubtful():
    routed = [
        Routed(reading(0.97), NO_LIMIT), Routed(reading(0.60), BELOW),
        Routed(reading(0.99), ""), Routed(reading(0.40), BELOW),
        Routed(reading(0.99), CONFLICT), Routed(reading(0.99), LOST),
    ]
    queue = review_queue(routed)
    assert [one.reason for one in queue] == [
        LOST, NO_LIMIT, BELOW, BELOW, CONFLICT,
    ]
    assert queue[2].reading.confidence == 0.40


def automatic(kind, count):
    return [
        Routed(Reading(f"{kind}-{n}", kind, "due_date", "x", 0.99), "")
        for n in range(count)
    ]


def test_the_sample_takes_some_of_every_cell():
    routed = automatic("pdf", 90) + automatic("scan", 3)
    sample = stratified_sample(routed, each=2, seed=1)
    kinds = [one.kind for one in sample]
    assert kinds == ["pdf", "pdf", "scan", "scan"]
    assert len({one.document for one in sample}) == 4


def test_the_sample_takes_no_reading_that_a_person_checks_already():
    routed = automatic("pdf", 1) + [Routed(reading(0.1, kind="scan"), BELOW)]
    assert [one.kind for one in stratified_sample(routed, 5, 1)] == ["pdf"]


def test_the_same_seed_gives_the_same_sample():
    routed = automatic("pdf", 50)
    first = stratified_sample(routed, 5, seed=7)
    assert first == stratified_sample(routed, 5, seed=7)
    others = [stratified_sample(routed, 5, seed) for seed in range(5)]
    assert any(one != first for one in others)


@pytest.fixture(name="limits")
def limits_fixture(records):
    return limits_of(check_all(labeled_documents(), records))


def test_the_weak_cell_has_no_limit_and_the_others_have_one(limits):
    without = [cell for cell, limit in limits.items() if limit is None]
    assert without == [("scan", "order_number")]
    assert limits["scan", "supplier_number"] == 0.95


def test_the_next_day_no_wrong_value_stays_automatic(records, limits):
    new = new_documents()
    routed = route_all(new, records, limits)
    papers = {one.name: one.paper for one in new}
    assert len(routed) == 180
    for one in routed:
        value = one.reading
        if not one.reason:
            assert value.value == papers[value.document][value.field]
    hand = [one for one in routed if one.reason == NO_LIMIT]
    assert len(hand) == 10
    # one document contradicts itself: its five other values go too
    assert sum(one.reason == CONFLICT for one in routed) == 5
    # the weakest cell stands first in the queue
    assert {one.reason for one in review_queue(routed)[:10]} == {NO_LIMIT}


def test_the_report_names_a_document_without_a_record(prepared_run):
    text = report(prepared_run)
    assert "354 of 360 values are right, 98.3%" in text
    assert "15/20" in text and "person" in text
    assert "No record" not in text
    prepared_run["documents"]["pdf-22"]["record"] = None
    prepared_run["documents"]["pdf-03"]["record"] = {"half": 1}
    text = report(prepared_run)
    assert "a person reads them whole: pdf-22" in text
    assert "a person reads them whole: pdf-03" in text


def test_the_limits_come_from_the_labeled_set_only(prepared_run):
    documents = prepared_run["documents"]
    for k in range(1, 11):
        record = documents[f"pdf-{k:02d}"]["record"]
        record["invoice_number"]["confidence"] = 0.80
    for k in range(21, 31):
        record = documents[f"pdf-{k:02d}"]["record"]
        record["due_date"]["confidence"] = 0.80
    text = report(prepared_run)
    assert "invoice_number         0.70" in text
    assert "due_date               0.95" in text
    assert "10  the confidence is below the limit" in text


def test_the_demo_says_what_is_missing(capsys, monkeypatch, tmp_path):
    monkeypatch.setattr(
        "eshopclaude.s13_reliability.routing_demo.KEPT", tmp_path / "no.json"
    )
    assert main() == 1
    assert "Make the live run first" in capsys.readouterr().out
    assert KEPT.name == "readings.json"
```

### `tests/s13_reliability/test_live_run.py` (exact content)

```python
"""The live run, with a prepared client in the place of the API."""

import json
from types import SimpleNamespace

import pytest

from eshopclaude.s13_reliability import live_run
from eshopclaude.s13_reliability.documents import all_documents
from eshopclaude.s13_reliability.live_run import (
    RunFailed,
    answer_of,
    main,
    make_run,
    plan_lines,
    requests,
)
from eshopclaude.s13_reliability.routing_demo import good_records, report


def succeeded(record, stop_reason="tool_use"):
    """One result of a batch. A block with thinking can stand first."""
    return {"type": "succeeded", "message": {
        "id": "msg_secret", "model": "a-prepared-model",
        "stop_reason": stop_reason,
        "content": [
            {"type": "thinking", "thinking": "", "signature": "s"},
            {"type": "tool_use", "id": "toolu_secret", "input": record},
        ],
        "usage": {"input_tokens": 1000, "output_tokens": 100},
    }}


class Client:
    """The four calls of the batch API that the run needs."""

    def __init__(self, records):
        self.records = records
        self.sent = []
        self.retries = []
        self.messages = SimpleNamespace(batches=self)

    def with_options(self, max_retries):
        self.retries.append(max_retries)
        return self

    def create(self, requests):
        self.sent.append(requests)
        return SimpleNamespace(id="batch_secret", processing_status="new")

    def retrieve(self, batch_id):
        assert batch_id == "batch_secret"
        return SimpleNamespace(processing_status="ended")

    def results(self, batch_id):
        found = [
            {"custom_id": name, "result": succeeded(record)}
            for name, record in self.records.items()
        ]
        return [
            SimpleNamespace(to_dict=lambda one=one: one)
            for one in reversed(found)
        ]


@pytest.fixture(name="client")
def client_fixture(records):
    return Client(records)


@pytest.fixture(name="say_yes", autouse=True)
def say_yes_fixture(monkeypatch):
    monkeypatch.setattr("builtins.input", lambda text: "yes")


def test_one_request_for_every_document():
    sent = requests()
    assert [one["custom_id"] for one in sent] == list(all_documents())
    for one in sent:
        assert one["params"]["max_tokens"] == 4000
        assert one["params"]["tools"][0]["name"] == "record_reading"


def test_the_plan_says_the_price_before_anything_is_sent(capsys):
    assert main(["plan"]) == 0
    text = capsys.readouterr().out
    assert "about 1.12 US dollars" in text and "4.09 US dollars" in text
    assert "Nothing was sent." in text
    assert "90 requests" in plan_lines()[0]


def test_the_run_keeps_two_files_and_every_result_finds_its_document(
    client, tmp_path, records
):
    text = make_run(client, "9.9", tmp_path)
    kept = json.loads((tmp_path / "readings.json").read_text("utf-8"))
    assert list(kept["documents"]) == list(all_documents())
    assert good_records(kept) == records
    assert kept["model"] == "a-prepared-model"
    assert kept["input_tokens"] == 90_000
    assert (tmp_path / "readings.txt").read_text("utf-8") == text
    assert "!!PO-8069 0.96" in text  # the scanner misread this number
    assert "AP-2026-5201 0.99" in text
    assert client.retries == [0]  # a batch goes out one time
    assert not (tmp_path / "batch_sent.json").exists()


def test_the_kept_files_hold_no_id(client, tmp_path):
    make_run(client, "9.9", tmp_path)
    for path in tmp_path.iterdir():
        assert "secret" not in path.read_text("utf-8")


def test_a_run_that_was_stopped_goes_on_with_its_batch(client, tmp_path):
    (tmp_path / "batch_sent.json").write_text('{"id": "batch_secret"}')
    make_run(client, "9.9", tmp_path)
    assert client.sent == []
    assert (tmp_path / "readings.json").exists()


def test_nothing_is_sent_without_a_yes(client, tmp_path, monkeypatch):
    monkeypatch.setattr("builtins.input", lambda text: "")
    with pytest.raises(RunFailed):
        make_run(client, "9.9", tmp_path)
    assert client.sent == []


def test_an_answer_that_was_cut_off_gives_no_record(records):
    found = answer_of(succeeded(records["pdf-01"], "max_tokens"))
    assert found["record"] is None
    assert found["errors"] == ["no record: the stop reason is max_tokens"]


def test_a_failed_request_gives_no_record():
    error = {"type": "error", "error": {"type": "api_error", "message": "x"}}
    found = answer_of({"type": "errored", "error": error})
    assert found["record"] is None
    assert found["errors"] == ["api_error: no answer"]
    assert answer_of({"type": "expired"})["errors"] == ["expired: no answer"]


def test_the_report_reads_the_kept_file(client, tmp_path):
    make_run(client, "9.9", tmp_path)
    kept = json.loads((tmp_path / "readings.json").read_text("utf-8"))
    assert "354 of 360 values are right" in report(kept)


def test_no_key_no_run(monkeypatch, capsys):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    assert main([]) == 1
    assert "ANTHROPIC_API_KEY is not set" in capsys.readouterr().out
    assert main(["go"]) == 2
    assert live_run.FOLDER.name == "s13-confidence-routing"
```

## Step A5: the README of the example

### `src/eshopclaude/s13_reliability/README.md` (exact content)

````markdown
# Section 13: which values does a person check? (task statement 5.5)

A model reads the invoices of the suppliers of the EShopClaude shop, and nearly all of its values are right. So the finance team wants to stop checking. This example shows why one good number is not enough, and how a labeled set decides which values a person still sees.

| File | What it is |
| --- | --- |
| `documents.py` | 90 documents of three kinds, made by a program: PDFs, e-mails and scans. The program knows what stands on every paper, and it plays the scanner too |
| `confidence_tool.py`, `prompts/reading.md` | The tool and the prompt: six values, and a confidence for each one |
| `accuracy.py` | Compares the readings with the papers, by kind of document and by field |
| `routing.py` | The limits, the way of every value, the queue for a person, and the sample |
| `routing_demo.py` | Prints the tables from the kept live run |
| `live_run.py` | One batch with a real model: it reads all 90 documents |

## Run it yourself

Set up the repository once, as the README in the root says. Then:

```text
git checkout s13-confidence-routing
python -m pip install -e ".[dev]"
python -m pytest tests/s13_reliability -q
python -m eshopclaude.s13_reliability.routing_demo
python -m eshopclaude.s13_reliability.documents scan-04
```

None of these commands needs an API key. The last one prints one scan, and under it the values that stand on its paper.

## The documents

| Kind | Labeled set | The next day | What is special |
| --- | --- | --- | --- |
| PDF | 20 | 10 | Clean text, one supplier form |
| E-mail | 20 | 10 | Clean text, whole sentences |
| Scan | 20 | 10 | The same form as the PDF, on paper. Our warehouse has written the order number on it by hand |

The labeled set is the part that somebody has compared with the paper: 60 documents with six values each, 360 values. The other 30 documents are the mail of the next day.

**The scanner makes two kinds of mistakes.** In print it writes a letter in the place of a digit: `O4/01/2027`. A reader sees this at once. In our own handwriting it takes one digit for another one: the paper says `PO-8064`, and the scan says `PO-8069`. Nothing in the document shows it.

**We chose how often the scanner misses,** and the program made the mistakes by chance. So a wrong order number of a scan is a fault of the scanner, and not of the model. For the accounting it is the same: a wrong number.

## How it works

1. **The model gives a confidence for each value.** The prompt says what 0.95, 0.70 and less mean. This is still only a word of the model about its own work.
2. **The labeled set checks this word.** `accuracy.py` counts the right values in 18 cells: three kinds of documents and six fields.
3. **Each cell gets its own limit.** `safe_limit` goes down from the top, band by band: first 0.95 and more, then 0.70 to 0.94. A band must prove itself: at least ten checked values, and 98 percent of all values from there on are right. Below 0.70 nothing is safe. When the highest values are already wrong too often, the cell has no limit, and a person checks all of its values.
4. **Every new value takes one of two ways.** It is automatic, or it goes to a person, with a reason: a retry lost the value, the cell has no limit, the confidence is below the limit, or the document contradicts itself. The queue of the person has the same order, because the reviewers have little time.
5. **A stratified sample keeps measuring.** From the automatic values, `stratified_sample` picks some of every cell by chance. A person checks them too. When a wrong one comes up, the team looks at its cell again.

**The first reason closes a gap of lab 3.** There, a retry changed the order number `7752` to null. An order number may be null, so the loop accepted the record, and no check saw it. `route` gets all attempts of a document, and `lost_values` compares them: a value that was there before and is null now goes to a person, whatever its confidence is. The batch of this example reads every document one time, so nothing can get lost in it. The demo shows the rule on the kept attempts of lab 3.

## What this example does not do

- **20 values in a cell are few.** When all 20 are right, a real error rate of 14 percent is still possible. A limit can even rest on ten values, and then 26 percent are possible (both with a certainty of 95 percent). A team starts with such a set, and the sample makes it larger every week.
- **98 percent and at least ten values are our own numbers.** The exam guide names none. In a cell with 20 values, 98 percent means: not one wrong value. In a cell with 200, four may be wrong. Look at what a wrong value costs, and choose yours.
- **A confidence can change with the model or with the prompt.** After a change, the limits are old. Read the labeled set again, and calculate them new.
- **A program wrote the documents,** in two forms. A real mailbox has more forms, and a new one has no limit until somebody has checked it. The router sends it to a person.
- **The program plays the person here:** it knows every paper. So the demo can also print how many automatic values are wrong. A real team never sees this number.

## Make the live run yourself

You do not need to: the kept run is in `live/s13-confidence-routing/`. If you want to, you need an API key from the Claude Console and the package of the live runs. A live run is billed to that key. Set the key for your terminal only, as `live/README.md` says. Then:

```text
python -m pip install -e ".[live]"
python -m eshopclaude.s13_reliability.live_run plan
python -m eshopclaude.s13_reliability.live_run
```

`plan` needs no key and sends nothing: it says what the batch will cost. The run shows the same lines, and it asks before it sends. Most batches end within an hour, and the limit is 24 hours. You can stop the waiting with Ctrl+C: the same command goes on with the same batch.

A new run writes over the kept files: use `git diff` to compare, and `git checkout live/` to get the kept run back. Some tests of the kept run can then fail on your computer, because they check what our run showed.
````

## Step A6: three texts of Section 12, and `.gitignore`

The first three edits say the same thing in three places: who fills which field of a support case. They change comments and texts only.

1. In `src/eshopclaude/s12_context_escalation/escalation_rules.py`, in the place of this text, which stands there one time:

```text
The model reads the message of the customer, and it fills the fields of
a case, for example asks_for_a_person. Our code decides the next step.
The rules stand in one list.
```

write:

```text
The model reads the message: does the customer ask for a person, and
what does the policy say? The search gives the number of customers,
and our code counts the tries. Then our code decides the next step.
The rules stand in one list.
```

2. In `src/eshopclaude/s12_context_escalation/README.md`, in the place of this text, which stands there one time:

```text
The model reads a message and fills in the fields of a case, for example `asks_for_a_person`. The function
```

write:

```text
The model reads the message: does the customer ask for a person, and what does the policy say? The search gives the number of customers, and our code counts the tries. The function
```

3. In `exercises/ce12_escalate_or_resolve/README.md`, in the place of this text, which stands there one time:

```text
The model reads the message and fills in a case with six fields. Your code decides the next step.
```

write:

```text
The model reads the message: does the customer ask for a person, and what does the policy say? The search gives the number of customers, and our code counts the tries. Together with the sentiment and a confidence score, these are the six fields of a case. Your code decides the next step.
```

4. In `.gitignore`, right after this text, which stands there one time:

```text
labs/lab3/batch_sent.json
```

add:

```text
live/s13-confidence-routing/batch_sent.json
```

## Step A7: build and test

```text
python -m compileall -q src
python -m pytest tests/s13_reliability -q --basetemp "<scratch folder>"
python -m pytest -q --basetemp "<scratch folder>"
python -m eshopclaude.s13_reliability.documents scan-04
python -m eshopclaude.s13_reliability.live_run plan
git status --short
```

The first command prints nothing. The second one ends with `58 passed`, and the third one with `1419 passed`. The fourth one prints a scan with the order number `PO-8069`, and under it the paper with `PO-8064`. The fifth one says what the batch costs, and it ends with `Nothing was sent.` The last one shows two new folders (`src/eshopclaude/s13_reliability/` and `tests/s13_reliability/`), four changed files and my prompt file.

## Step A8: stop

Do not commit, and do not start the live run. Tell me, in a few lines: the last line of the two test runs, the version of the package `anthropic` (`python -m pip show anthropic`), and anything that differs from this prompt. End with this sentence: **"Phase A is done. Make the live run now."**

# Phase B: after my live run

I start phase B with the words "Read prompts/34_s13-confidence-routing.md again and do phase B." Phase A is done: do not repeat it, and do not write its files again. The rules above still hold, with one addition to rule 1: step B3 adds one row to `prompts/README.md`.

## Step B1: look at the kept run

The folder `live/s13-confidence-routing/` holds two files, `readings.json` and `readings.txt`. Read the text file. Do not change the two files. Check that no file holds anything that looks like a key, an ID of a batch, or a path of this computer. If one does, stop and tell me. The suppliers and the numbers in them are invented.

## Step B2: two test files

The first one checks the kept run. The second one checks the table of step B3 that says what every live run of the course cost: it counts the amounts again from the kept files.

### `tests/s13_reliability/test_kept_run.py` (exact content)

```python
"""Tests of the kept live run of the 90 documents.

They check what the script guarantees, and that the README says about
the run only what it holds.
"""

import json
from pathlib import Path

import pytest

from eshopclaude.s13_reliability import live_run, routing_demo
from eshopclaude.s13_reliability.accuracy import BANDS, accuracy
from eshopclaude.s13_reliability.documents import (
    all_documents,
    labeled_documents,
    new_documents,
)
from eshopclaude.s13_reliability.routing import GOAL, review_queue

FOLDER = live_run.FOLDER
README = Path(live_run.__file__).with_name("README.md")
WEAK = ("scan", "order_number")
TOP = BANDS[0]


@pytest.fixture(name="run", scope="module")
def run_fixture():
    text = (FOLDER / "readings.json").read_text(encoding="utf-8")
    return json.loads(text)


@pytest.fixture(name="kept", scope="module")
def kept_fixture(run):
    """The complete records, both parts checked, and the limits."""
    records = routing_demo.good_records(run)
    labeled = routing_demo.check_all(labeled_documents(), records)
    new = routing_demo.check_all(new_documents(), records)
    return records, labeled, new, routing_demo.limits_of(labeled)


def names(checked):
    return [one.reading.document for one in checked]


def wrong(checked):
    return [one for one in checked if not one.right]


def test_the_live_run_is_kept_as_it_came(run):
    assert run["kind"] == "live run"
    assert run["command"] == live_run.COMMAND
    assert list(run["documents"]) == list(all_documents())
    text = (FOLDER / "readings.txt").read_text(encoding="utf-8")
    assert text == live_run.run_to_text(run)


def test_the_kept_files_hold_no_key_no_id_and_no_path():
    assert {one.name for one in FOLDER.iterdir()} <= {
        "readings.json", "readings.txt", live_run.SENT,
    }
    for name in ("readings.json", "readings.txt"):
        text = (FOLDER / name).read_text(encoding="utf-8")
        for private in (
            "sk-ant", "msgbatch_", "msg_", "toolu_", "req_",
            "Users\\", "/home/", "/Users/",
        ):
            assert private not in text


def test_every_document_has_a_complete_record(run, kept):
    records, labeled, new, _ = kept
    assert len(records) == 90
    assert not any(one["errors"] for one in run["documents"].values())
    assert (len(labeled), len(new)) == (360, 180)


def test_the_weak_place_is_one_cell(kept):
    _, labeled, _, limits = kept
    assert f"{accuracy(labeled):.1%}" == "98.6%"
    assert {one.reading.cell for one in wrong(labeled)} == {WEAK}
    assert len(wrong(labeled)) == 5
    assert [cell for cell, limit in limits.items() if limit is None] == [WEAK]
    assert set(limits.values()) == {None, TOP}


def test_the_confidence_does_not_help_in_this_cell(kept):
    _, labeled, _, _ = kept
    cell = [one for one in labeled if one.reading.cell == WEAK]
    said = [one.reading.confidence for one in wrong(cell)]
    assert said == [0.65, 0.95, 0.95, 0.95, 0.95]
    high = [one for one in cell if one.reading.confidence >= TOP]
    low = [one for one in cell if one.reading.confidence < BANDS[1]]
    assert (len(high) - len(wrong(high)), len(high)) == (8, 12)
    assert (len(low) - len(wrong(low)), len(low)) == (6, 7)
    one = next(one for one in high if one.reading.document == "scan-17")
    paper = all_documents()["scan-17"].paper["order_number"]
    assert (one.reading.value, paper) == ("PO-8017", "PO-8077")


def test_one_limit_for_all_values_lets_a_wrong_number_pass(kept):
    _, labeled, new, _ = kept
    high = [one for one in labeled if one.reading.confidence >= TOP]
    assert (len(high) - len(wrong(high)), len(high)) == (331, 335)
    assert accuracy(high) >= GOAL  # so this limit would look safe
    passed = wrong(one for one in new if one.reading.confidence >= TOP)
    assert [(one.reading.document, one.reading.value) for one in passed] == [
        ("scan-27", "PO-8687")
    ]


def test_a_person_sees_the_four_wrong_values_of_the_next_day(kept):
    records, _, new, limits = kept
    routed = routing_demo.route_all(new_documents(), records, limits)
    queue = [one.reading for one in review_queue(routed)]
    assert (len(queue), len(routed)) == (26, 180)
    assert sum(one.kind == "scan" for one in queue) == 20
    assert names(wrong(new)) == ["scan-21", "scan-23", "scan-26", "scan-27"]
    assert all(one.reading in queue for one in wrong(new))
    number = records["scan-23"]["invoice_number"]
    assert number == {"value": "AP-2026-528#", "confidence": 0.10}
    # two documents of this day contradict themselves
    for name in ("email-21", "scan-24"):
        assert sum(one.document == name for one in queue) == 6


def test_the_model_named_the_documents_that_contradict_themselves(kept):
    records, *_ = kept
    found = {
        name for name, one in records.items() if one["conflict_detected"]
    }
    assert found == {"pdf-14", "pdf-18", "scan-04", "email-21", "scan-24"}


def test_the_readme_says_what_the_run_holds(run, capsys):
    text = README.read_text(encoding="utf-8")
    assert routing_demo.main() == 0
    assert capsys.readouterr().out.rstrip("\n") in text
    assert f"cost {run['price']:.2f} US dollars" in text
```

### `tests/test_live_costs.py` (exact content)

```python
"""The cost table of live/README.md, counted again from the kept files.

A student reads this table before a live run. So every kept live run has
a row in it, and every amount comes from the kept files.
"""

import json
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
LIVE = ROOT / "live"
README = (LIVE / "README.md").read_text(encoding="utf-8")
# US dollars for a million tokens in and out, at the time of the runs
PRICES = {"claude-opus-5-6": (4.00, 20.00), "claude-haiku-5-5": (0.10, 0.50)}
ROW = re.compile(r"^\| `([^`]+)/` \| (\d+\.\d\d) \|$", re.M)
TABLE = {name: float(amount) for name, amount in ROW.findall(README)}


def answers_in(part, model=None):
    """Every answer with its tokens, and the model that gave it."""
    if isinstance(part, dict):
        model = part.get("model") or part.get("asked_model") or model
        if "input_tokens" in part and "output_tokens" in part:
            yield model, part["input_tokens"], part["output_tokens"], str(part)
        for one in part.values():
            yield from answers_in(one, model)
    elif isinstance(part, list):
        for one in part:
            yield from answers_in(one, model)


def reported(run):
    """The cost that the Agent SDK or Claude Code has written down."""
    last = run["messages"][-1] if "messages" in run else run.get("result")
    return last.get("total_cost_usd") if isinstance(last, dict) else None


def cost_of(folder):
    """What the kept runs of one folder cost, in US dollars."""
    total, seen = 0.0, set()
    for path in sorted(folder.glob("*.json")):
        run = json.loads(path.read_text(encoding="utf-8"))
        known = run.get("price") or reported(run)
        if known is not None:
            total += known
            continue
        half = 0.5 if "created_at" in run else 1.0  # a batch
        for model, tokens_in, tokens_out, text in answers_in(run):
            if text in seen:  # one answer, kept in two files
                continue
            seen.add(text)
            price_in, price_out = PRICES[model]
            total += half * tokens_in * price_in / 1_000_000
            total += half * tokens_out * price_out / 1_000_000
    return total


def test_every_kept_live_run_has_a_row_with_its_cost():
    folders = {one.name for one in LIVE.iterdir() if one.is_dir()}
    labs = {
        f"../labs/{one.parent.name}/recorded"
        for one in ROOT.glob("labs/*/recorded")
    }
    assert set(TABLE) == folders | labs


@pytest.mark.parametrize("name", TABLE)
def test_the_amount_comes_from_the_kept_files(name):
    assert f"{cost_of(LIVE / name):.2f}" == f"{TABLE[name]:.2f}"


def test_the_sum_is_the_sum_of_the_rows():
    assert f"| All together | {sum(TABLE.values()):.2f} |" in README


def test_the_readme_says_first_that_nobody_has_to_pay():
    part = README.split("## What a live run costs\n\n")[1]
    assert part.startswith("**You do not need to pay anything")
```

## Step B3: the README files

1. In `src/eshopclaude/s13_reliability/README.md`, directly before this text, which stands there one time:

````text
## What this example does not do
````

put:

````text
## What the kept run shows

The kept run is in `live/s13-confidence-routing/`: one batch with 90 requests. `routing_demo` reads it:

```text
Kept live run of 2026-12-27T08:03:59Z, model claude-opus-5-6

The labeled set: 355 of 360 values are right, 98.6%

field                   pdf     email      scan
invoice_number        20/20     20/20     20/20
order_number          20/20     20/20     15/20
supplier_number       20/20     20/20     20/20
invoice_date          20/20     20/20     20/20
due_date              20/20     20/20     20/20
stated_total          20/20     20/20     20/20

What the model says about itself, in the labeled set:

confidence           values     right
0.95 to 1.00            335     98.8%
0.70 to 0.94             14    100.0%
0.00 to 0.69             11     90.9%

The limits. A person checks every value of a cell without one:

field                   pdf     email      scan
invoice_number         0.95      0.95      0.95
order_number           0.95      0.95    person
supplier_number        0.95      0.95      0.95
invoice_date           0.95      0.95      0.95
due_date               0.95      0.95      0.95
stated_total           0.95      0.95      0.95

The next day: 180 values, 154 automatic, 26 to a person
   10  no limit is safe here
    8  the confidence is below the limit
    8  the document contradicts itself

The first ones in the queue:
  scan-21   order_number     PO-3631         0.60  no limit is safe here
  scan-28   order_number     PO-8088         0.60  no limit is safe here
  scan-22   order_number     PO-8082         0.65  no limit is safe here
  scan-23   order_number     PO-8083         0.65  no limit is safe here
  scan-26   order_number     PO-8036         0.66  no limit is safe here
  scan-29   order_number     PO-8089         0.66  no limit is safe here
  scan-24   order_number     PO-8084         0.85  no limit is safe here
  scan-25   order_number     PO-8085         0.95  no limit is safe here

The sample: 17 automatic values, 1 of every cell, 0 wrong
All 154 automatic values: 0 wrong. A real team cannot know this line.

Lab 3, step 2, with the rule for a lost value:
alder-0452: order_number was 7752, and it is null after the retry.
  The loop of the lab said: accepted
  The router, even at a confidence of 1.00: a retry lost this value
```

- **98.6 percent hides one weak place.** All five wrong values of the labeled set stand in one cell: the order numbers of the scans. There, 15 of 20 are right, which is 75 percent. The other 17 cells have no wrong value.
- **A high confidence did not help there.** Four of the five wrong numbers came with 0.95. In this cell, 8 of the 12 values with 0.95 or more are right, and 6 of the 7 values with less than 0.70. The reason is the scanner: on `scan-17`, every character of `PO-8017` is clear. The model cannot see that the paper says `PO-8077`.
- **One limit for all values would look safe.** 331 of the 335 values with 0.95 or more are right. That is 98.8 percent, and our goal is 98. But on the next day this limit lets `PO-8687` of `scan-27` pass, with a confidence of 0.95, and the paper says `PO-8087`. With a limit for each cell, the order numbers of the scans have none. So a person sees every one of them.
- **On the next day, a person checks 26 of 180 values.** 20 of the 26 come from the scans. The four wrong values of the day are all among them: the order numbers of `scan-21`, `scan-26` and `scan-27`, and the invoice number of `scan-23`. There the scanner wrote `AP-2026-528#`. The model kept the `#`, and it gave a confidence of 0.10.
- **The model named the five documents that contradict themselves,** and no other one. Our program gives some suppliers a mistake of 90.00 on purpose, as in lab 3: `pdf-14` and `scan-04` have it in one line, and `pdf-18`, `email-21` and `scan-24` have it in the total. Two of them belong to the next day, so all 12 values of these two go to a person.

**What the run does not show.** It is one model, one prompt and one batch. No wrong value among 154 automatic ones is a good result and no proof: a real error rate of nearly 2 percent is still possible (with a certainty of 95 percent). And our program decides how often the scanner misses. In a real team, the scanner and the handwriting decide this, so every team needs a labeled set of its own.

````

2. In `src/eshopclaude/s13_reliability/README.md`, in the place of this text, which stands there one time:

```text
`O4/01/2027`. A reader sees this at once. In our own handwriting it takes one digit for another one: the paper says `PO-8064`, and the scan says `PO-8069`. Nothing in the document shows it.
```

write:

```text
`18/l2/2026`. A reader sees this at once. In our own handwriting it takes one digit for another one: the paper of `scan-17` says `PO-8077`, and the scan says `PO-8017`. Nothing in the document shows it.
```

3. In `src/eshopclaude/s13_reliability/README.md`, in the place of this text, which stands there one time:

```text
eshopclaude.s13_reliability.documents scan-04
```

write:

```text
eshopclaude.s13_reliability.documents scan-17
```

4. In `src/eshopclaude/s13_reliability/README.md`, in the place of this text, which stands there one time:

```text
A live run is billed to that key.
```

write:

```text
A live run is billed to that key: our run cost 0.82 US dollars, and `live/README.md` says what every run of the course cost.
```

5. In `README.md`, in the place of this text, which stands there one time:

```text
1361 passed
```

write:

```text
1444 passed
```

6. In `README.md`, in the place of this text, which stands there one time:

```text
You can make every live run yourself, with an API key: `live/README.md` says how.
```

write:

```text
You do not need one, and you do not need to pay anything to follow the course: every live run is kept. If you want to, you can make each one yourself, with an API key. It is billed to that key: `live/README.md` says how, and what each of our runs cost.
```

7. In `README.md`, right after this text, which stands there one time:

```text
| `s12-escalation-rules` | Section 12: the escalation rules of the support agent as one function, and the same rules with four examples as text for the system prompt |
```

add:

```text
| `s13-confidence-routing` | Section 13: 90 supplier documents read with a confidence for each value, the accuracy by kind and field, a limit for each cell, the way of every value, and one kept live run |
```

8. In `README.md`, right after this text, which stands there one time:

```text
| `src/eshopclaude/s12_context_escalation/` | Section 12: the context of a long conversation, with the case facts outside of the summary, and the rules for an escalation. Its own README says how to run it |
```

add:

```text
| `src/eshopclaude/s13_reliability/` | Section 13: which extracted values a person checks. Its own README says how to run it |
```

9. In `prompts/README.md`, right after this text, which stands there one time:

```text
| `33_ce12-ce11.md` | none | Two coding exercises: CE12, Escalate or resolve, and CE11, The case facts block: for each one the file of the student, the solution and the evaluation file |
```

add:

```text
| `34_s13-confidence-routing.md` | `s13-confidence-routing` | Section 13: 90 documents with their papers, a tool with a confidence for each value, the accuracy table, the limits, the router, the sample and one kept live run, with their tests, and what every live run of the course cost |
```

10. In `live/README.md`, right after this text, which stands there one time:

```text
| `s12-case-facts/` | Section 12: the last question of a long support conversation, without the case facts and with them | `python -m eshopclaude.s12_context_escalation.live_run` |
```

add:

```text
| `s13-confidence-routing/` | Section 13: 90 supplier documents in one batch, six values of each one, with a confidence for each value | `python -m eshopclaude.s13_reliability.live_run` |
```

11. In `live/README.md`, directly before this text, which stands there one time:

```text
## Make a live run yourself
```

put:

```text
## What a live run costs

**You do not need to pay anything to follow the course.** The tests, the demos and the coding exercises call no model. Every live run of the course is kept, so you can read its output without an API key. The scripted runs in `scripted/` call no model either.

If you make a live run yourself, it is billed to your API key. This is what our runs cost:

| Kept run | US dollars |
| --- | --- |
| `s03-own-loop/` | 0.02 |
| `s03-sdk-agent/` | 0.02 |
| `s04-coordinator/` | 0.16 |
| `s04-context-passing/` | 0.04 |
| `s05-hooks/` | 0.07 |
| `s09-ci-review/` | 0.18 |
| `s10-review-prompt/` | 0.04 |
| `s11-invoice-schema/` | 0.05 |
| `s12-case-facts/` | 0.04 |
| `s13-confidence-routing/` | 0.82 |
| `../labs/lab1/recorded/` | 0.14 |
| `../labs/lab2/recorded/` | 0.54 |
| `../labs/lab3/recorded/` | 1.94 |
| All together | 4.06 |

- **These are the prices at the time of our runs.** The [list of the models](https://platform.claude.com/docs/en/about-claude/models/overview) has the prices of today. For the runs of the Agent SDK and of Claude Code, the amount is their own estimate. For the other runs we counted the tokens.
- **Your run can cost more or less than ours.** The model decides how much it writes, and an agent decides how many turns it takes.
- **The two big runs say their price before they send anything.** Section 13 and lab 3 send a batch. Their command with the word `plan` needs no key and costs nothing.
- **A paid Claude plan does not cover the API.** The API is [billed separately](https://support.claude.com/en/articles/9876003), through an account in the Claude Console. Some plans include a monthly credit for it.
- **Set a limit before you start.** In the Claude Console, on the page [Spend limits](https://platform.claude.com/spending/spend-limits), you can set the most that your account may spend in a month.

```

12. In `labs/lab3/README.md`, in the place of this text, which stands there one time:

```text
| 5 | comes with Section 13 | Routing by confidence: which records does a person look at? | |
```

write:

```text
| 5 | the README in `src/eshopclaude/s13_reliability/` | Routing by confidence: which values does a person look at? | `live/s13-confidence-routing/readings.txt` |
```

## Step B4: build and test

```text
python -m compileall -q src
python -m pytest tests/s13_reliability -q --basetemp "<scratch folder>"
python -m pytest -q --basetemp "<scratch folder>"
python -m eshopclaude.s13_reliability.routing_demo
```

The second command ends with `67 passed`, and the third one with `1444 passed`. Run the third one in one pytest process this time. The last command prints the tables of step B3.

**If a test fails, do not change a kept file or a test.** Stop, and tell me the name of the test and its error.

## Step B5: keep the output, commit and tag

Create `test-runs/s13-confidence-routing.txt` with: the date and time, the output of `python --version`, the version of the package `anthropic`, and the four commands of step B4, each with its exit code and its full output. Keep only the runs that passed, and write no path of this computer: write `"<scratch folder>"` after `--basetemp`.

```text
git add -A
git status --short
git commit -m "s13-confidence-routing: 90 supplier documents read with a confidence for each value, the accuracy by kind and field, a limit for each cell, the router with its sample, one kept live run, and a table with the cost of every live run"
git tag s13-confidence-routing
```

Before the commit, `git status --short` lists the new files of steps A2 to A5 and of step B2, the two kept files, `test-runs/s13-confidence-routing.txt`, the three changed texts of step A6 and `.gitignore`, four changed README files (in the root, in `prompts/`, in `live/` and in `labs/lab3/`) and `prompts/34_s13-confidence-routing.md`. Do not push.

## Step B6: report

Tell me, in a few lines: the last line of both test runs, the output of `git log --oneline -3` and of `git status --short`, the last line of `git tag --sort=creatordate`, and anything that did not go as this prompt says.

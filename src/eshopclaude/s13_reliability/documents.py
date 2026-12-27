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

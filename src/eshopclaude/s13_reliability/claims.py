"""A claim, and where it comes from.

A subagent returns data and no free text. The content (a value and the
words of the document) stands apart from the source. A claim without
its source or without its date does not enter the report.
"""

import json
from dataclasses import dataclass, fields
from typing import Any

from eshopclaude.shop_data import DATA_DIR

CLAIMS_FILE = DATA_DIR / "supplier_claims.json"


@dataclass(frozen=True)
class Source:
    """Where a claim comes from, and what the source says about itself."""

    document: str
    address: str
    publisher: str
    date: str  # when it was published, or its data collected
    basis: str  # a promise, a survey, an estimate: in the source's words


@dataclass(frozen=True)
class Claim:
    """One claim: a value for one topic, with the words of its source."""

    supplier: str
    topic: str
    value: float
    unit: str
    excerpt: str
    source: Source


def missing_parts(record: dict[str, Any]) -> list[str]:
    """The parts of a claim that a subagent left out."""
    source = record.get("source") or {}
    parts = [one.name for one in fields(Claim) if one.name != "source"]
    missing = [name for name in parts if record.get(name) in (None, "")]
    return missing + [
        f"source.{one.name}" for one in fields(Source)
        if not source.get(one.name)
    ]


def read_claims(
    records: list[dict[str, Any]],
) -> tuple[list[Claim], list[tuple[dict[str, Any], list[str]]]]:
    """The complete claims, and the ones that go back to their subagent."""
    claims, incomplete = [], []
    for record in records:
        missing = missing_parts(record)
        if missing:
            incomplete.append((record, missing))
        else:
            source = Source(**record["source"])
            claims.append(Claim(**{**record, "source": source}))
    return claims, incomplete


def value_text(value: float, unit: str) -> str:
    """33.50 USD, but 45 days."""
    number = f"{value:.2f}" if unit == "USD" else f"{value:g}"
    return f"{number} {unit}"


def load_reports() -> dict[str, list[dict[str, Any]]]:
    """The reports of the two subagents, by the name of the subagent."""
    return json.loads(CLAIMS_FILE.read_text(encoding="utf-8"))

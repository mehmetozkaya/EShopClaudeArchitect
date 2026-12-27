"""Merge the claims of several subagents. No source gets lost.

Two claims are about the same thing when the supplier and the topic are
the same. The merge keeps every value with all of its sources. It never
picks one value: it says what it sees, and the coordinator decides.
"""

import re
from dataclasses import dataclass, field
from itertools import pairwise

from eshopclaude.s13_reliability.claims import Claim, value_text

ESTABLISHED = "well established"  # one value, from two publishers
ONE_SOURCE = "one source only"
CHANGED = "changed over time"  # one publisher, a new value later
CONTESTED = "contested"  # two publishers, two values


@dataclass
class Entry:
    """Everything that is claimed about one topic of one supplier."""

    supplier: str
    topic: str
    unit: str
    claims: list[Claim] = field(default_factory=list)

    def values(self) -> dict[float, list[Claim]]:
        """Every value with its claims, the oldest source first."""
        found: dict[float, list[Claim]] = {}
        for one in sorted(self.claims, key=lambda one: one.source.date):
            found.setdefault(one.value, []).append(one)
        return found

    def status(self) -> str:
        """What the claims say together. It is no decision."""
        publishers = {one.source.publisher for one in self.claims}
        groups = list(self.values().values())
        if len(groups) == 1:
            return ESTABLISHED if len(publishers) > 1 else ONE_SOURCE
        # a change: the last source of a value is older than the next value
        in_order = all(
            before[-1].source.date < after[0].source.date
            for before, after in pairwise(groups)
        )
        if len(publishers) == 1 and in_order:
            return CHANGED
        return CONTESTED


def merge(claims: list[Claim]) -> list[Entry]:
    """One entry for each supplier and topic, with every claim in it."""
    entries: dict[tuple[str, str], Entry] = {}
    for one in claims:
        key = (one.supplier, one.topic)
        entry = entries.setdefault(key, Entry(*key, one.unit))
        if one.unit != entry.unit:
            raise ValueError(f"{key}: {one.unit} and {entry.unit}")
        if one not in entry.claims:
            entry.claims.append(one)
    return list(entries.values())


def lost_claims(claims: list[Claim], text: str) -> list[Claim]:
    """The claims that a report does not hold any more.

    A claim is there when one line has its value, its document and its
    date. A value alone could stand there without its source.
    """
    lines = text.splitlines()
    return [
        one for one in claims
        if not any(
            one.source.document in line
            and one.source.date in line
            and re.search(
                rf"(?<![\d.,]){re.escape(value_text(one.value, one.unit))}",
                line,
            )
            for line in lines
        )
    ]

"""The findings of the research, as data.

A finding has its content (a claim and an excerpt) and its source
(a document, a section and the date of the document).
"""

import json
from dataclasses import dataclass

from eshopclaude.shop_data import DATA_DIR


@dataclass(frozen=True)
class Finding:
    """One finding: what was found, and where it is from."""

    id: str
    claim: str
    excerpt: str
    document: str
    section: str
    date: str


def load_findings() -> list[Finding]:
    """Return the findings from research_findings.json."""
    path = DATA_DIR / "research_findings.json"
    records = json.loads(path.read_text(encoding="utf-8"))
    return [Finding(**record) for record in records]

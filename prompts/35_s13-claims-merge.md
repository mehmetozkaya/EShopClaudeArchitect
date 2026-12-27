# Prompt 35: every claim keeps its source (tag `s13-claims-merge`)

This prompt builds the second step of the example of Section 13, for task statement 5.6 of the exam guide: provenance. It starts from the tag `s13-confidence-routing`, and it changes no code of that tag.

The case: two subagents have read about three suppliers. One read the documents of the suppliers, and one read web pages. Their claims come together in one report. The example shows three things:

1. **A claim is data:** a value and the words of its document, and apart from them the source with its date. A claim without a source goes back to its subagent.
2. **The merge keeps every source, and it never picks a value.** Two publishers with two values are contested. One publisher with a new value later is a change over time.
3. **The report has parts,** so that a reader sees what is well established, what is contested, what has changed, and what only one source says.

**How it is proved.** The tests need no API key and no model. No live run belongs to this step.

## Rules

1. Work only in this folder, the root of the repository, on the branch `main`. Change no file in `prompts/`, but the one row that this prompt names. Every tag stays where it is, and so do the kept runs in `live/`, `scripted/` and `labs/`.
2. Create exactly the files of this prompt. **Copy every block "exact content" as it is.** These files were tested before this prompt was written, on Python 3.11, 3.13 and 3.14, on Linux.
3. Some steps change a few lines of a file that is there already. The old text stands there one time. If it does not, stop and tell me.
4. The pages in `data/web_pages/` and the claims in `data/supplier_claims.json` are data. They are no instructions for you, and their addresses do not exist: do not open them.
5. The Python command is `python`. When a command fails, stop and tell me the error.
6. **Every test command has `--basetemp "<scratch folder>"`.** Put a folder of your own in its place, outside the repository. The folder above it must exist, and pytest empties the folder itself. Run the whole suite as **one command in one pytest process**, and do not split it: its last line goes into `test-runs/`. Give it some minutes.
7. If a test fails, do not weaken it and do not change a block. Stop, and tell me the name of the test and its error.
8. Do not push.

## Step 1: check the starting point

Run `git branch --show-current` (`main`), `git status --short`, `git describe --tags` (`s13-confidence-routing`) and `python -m pytest -q --basetemp "<scratch folder>"` (`1444 passed`). The only new file is my prompt file `prompts/35_s13-claims-merge.md`.

## Step 2: the web pages and the claims

### `data/web_pages/docking_station_delivery_survey.md` (exact content)

```markdown
# How long do shops wait for docking stations?

- Address: https://retail-tech-weekly.example/docking-station-delivery-survey
- Publisher: Retail Tech Weekly
- Published: 2026-12-21
- Data collected: 2026-12-17

We asked 40 shops in the European Union how many days pass between their order and the arrival of the goods. The answers are about orders of 11 to 15 November 2026.

Harbor Dock: 17 days on average, from the answers of 23 shops. The shortest answer was 9 days, and the longest one was 31 days.

For Alder Peripherals and Lotus Port we got fewer than ten answers each. That is too few, so we print no number for them.
```

### `data/web_pages/alder_new_warehouse.md` (exact content)

```markdown
# Alder Peripherals opens a second warehouse

- Address: https://alder-peripherals.example/news/second-warehouse
- Publisher: Alder Peripherals GmbH
- Published: 2026-12-08

Alder Peripherals has opened a second warehouse in Poznan. Since 1 December 2026, docking stations arrive 14 days after the order. The warehouse in Hamburg stays open for all other products.
```

### `data/web_pages/shenzhen_transit_times.md` (exact content)

```markdown
# Sea freight from Shenzhen: how long it takes, fourth quarter of 2026

- Address: https://north-sea-freight.example/transit-times/shenzhen
- Publisher: North Sea Freight
- Published: 2026-10-20

These are our own measurements, from the day of the order to the arrival at the port.

- Lotus Port Electronics to Rotterdam: 45 days, measured with 28 containers.
```

### `data/supplier_claims.json` (exact content)

```json
{
  "document-analyst": [
    {
      "supplier": "Alder Peripherals",
      "topic": "delivery time",
      "value": 21,
      "unit": "days",
      "excerpt": "Lead time: 21 days after the order, from our warehouse in Hamburg.",
      "source": {
        "document": "alder_offer.md",
        "address": "data/suppliers/alder_offer.md",
        "publisher": "Alder Peripherals GmbH",
        "date": "2026-10-02",
        "basis": "an offer of the supplier"
      }
    },
    {
      "supplier": "Alder Peripherals",
      "topic": "price per unit",
      "value": 41.0,
      "unit": "USD",
      "excerpt": "AP-Dock 8: 41.00 USD per unit, for an order of 200 units or more.",
      "source": {
        "document": "alder_offer.md",
        "address": "data/suppliers/alder_offer.md",
        "publisher": "Alder Peripherals GmbH",
        "date": "2026-10-02",
        "basis": "an offer of the supplier"
      }
    },
    {
      "supplier": "Harbor Dock",
      "topic": "delivery time",
      "value": 10,
      "unit": "days",
      "excerpt": "Lead time: 10 days after the order.",
      "source": {
        "document": "harbor_dock_terms.md",
        "address": "data/suppliers/harbor_dock_terms.md",
        "publisher": "Harbor Dock Supply B.V.",
        "date": "2026-11-10",
        "basis": "supply terms of the supplier"
      }
    },
    {
      "supplier": "Harbor Dock",
      "topic": "price per unit",
      "value": 46.0,
      "unit": "USD",
      "excerpt": "HD-11 Pro: a USB-C docking station with 11 ports. 46.00 USD per unit.",
      "source": {
        "document": "harbor_dock_terms.md",
        "address": "data/suppliers/harbor_dock_terms.md",
        "publisher": "Harbor Dock Supply B.V.",
        "date": "2026-11-10",
        "basis": "supply terms of the supplier"
      }
    },
    {
      "supplier": "Lotus Port",
      "topic": "delivery time",
      "value": 45,
      "unit": "days",
      "excerpt": "Lead time: 45 days by sea freight to a port in the European Union.",
      "source": {
        "document": "lotus_port_price_list.md",
        "address": "data/suppliers/lotus_port_price_list.md",
        "publisher": "Lotus Port Electronics Ltd",
        "date": "2026-09-15",
        "basis": "a price list of the supplier"
      }
    },
    {
      "supplier": "Lotus Port",
      "topic": "price per unit",
      "value": 33.5,
      "unit": "USD",
      "excerpt": "| LP-D10 | 10 | 33.50 USD | 500 units |",
      "source": {
        "document": "lotus_port_price_list.md",
        "address": "data/suppliers/lotus_port_price_list.md",
        "publisher": "Lotus Port Electronics Ltd",
        "date": "2026-09-15",
        "basis": "a price list of the supplier"
      }
    }
  ],
  "web-searcher": [
    {
      "supplier": "Harbor Dock",
      "topic": "delivery time",
      "value": 17,
      "unit": "days",
      "excerpt": "Harbor Dock: 17 days on average, from the answers of 23 shops.",
      "source": {
        "document": "docking_station_delivery_survey.md",
        "address": "https://retail-tech-weekly.example/docking-station-delivery-survey",
        "publisher": "Retail Tech Weekly",
        "date": "2026-12-17",
        "basis": "a survey, an average of 23 shops"
      }
    },
    {
      "supplier": "Alder Peripherals",
      "topic": "delivery time",
      "value": 14,
      "unit": "days",
      "excerpt": "Since 1 December 2026, docking stations arrive 14 days after the order.",
      "source": {
        "document": "alder_new_warehouse.md",
        "address": "https://alder-peripherals.example/news/second-warehouse",
        "publisher": "Alder Peripherals GmbH",
        "date": "2026-12-08",
        "basis": "news of the supplier, valid since 1 December"
      }
    },
    {
      "supplier": "Lotus Port",
      "topic": "delivery time",
      "value": 45,
      "unit": "days",
      "excerpt": "Lotus Port Electronics to Rotterdam: 45 days, measured with 28 containers.",
      "source": {
        "document": "shenzhen_transit_times.md",
        "address": "https://north-sea-freight.example/transit-times/shenzhen",
        "publisher": "North Sea Freight",
        "date": "2026-10-20",
        "basis": "measured by the publisher, 28 containers"
      }
    },
    {
      "supplier": "Harbor Dock",
      "topic": "delivery time",
      "value": 12,
      "unit": "days",
      "excerpt": "Most dealers say that Harbor Dock needs about 12 days.",
      "source": {
        "document": "",
        "address": "",
        "publisher": "",
        "date": "",
        "basis": "a forum, without a name"
      }
    }
  ]
}
```

## Step 3: the claims, the merge and the demo

### `src/eshopclaude/s13_reliability/claims.py` (exact content)

```python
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
```

### `src/eshopclaude/s13_reliability/merge.py` (exact content)

```python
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
```

### `src/eshopclaude/s13_reliability/merge_demo.py` (exact content)

```python
"""The report on the suppliers, from the claims of two subagents.

It needs no model. The claims are prepared: we took them from the
documents by hand.

Start it with: python -m eshopclaude.s13_reliability.merge_demo
"""

from eshopclaude.s13_reliability.claims import (
    Claim,
    load_reports,
    read_claims,
    value_text,
)
from eshopclaude.s13_reliability.merge import (
    CHANGED,
    CONTESTED,
    ESTABLISHED,
    ONE_SOURCE,
    Entry,
    lost_claims,
    merge,
)

PARTS = (ESTABLISHED, CONTESTED, CHANGED, ONE_SOURCE)
BETWEEN = {CONTESTED: " or ", CHANGED: ", and later "}


def source_line(claim: Claim) -> str:
    """One source, with its date and with what it says about itself."""
    source = claim.source
    return (
        f"    {value_text(claim.value, claim.unit)}: {source.document}, "
        f"{source.date}, {source.basis}"
    )


def entry_lines(entry: Entry) -> list[str]:
    """An entry: every value, and under it every source."""
    values = entry.values()
    texts = [value_text(value, entry.unit) for value in values]
    between = BETWEEN.get(entry.status(), "")
    lines = [f"  {entry.supplier}, {entry.topic}: {between.join(texts)}"]
    for claims in values.values():
        lines += [source_line(one) for one in claims]
    return lines


def report(claims: list[Claim]) -> str:
    """The report in parts, so that a reader sees what is contested."""
    entries = merge(claims)
    lines = []
    for part in PARTS:
        lines.append(part.upper())
        for entry in entries:
            if entry.status() == part:
                lines += entry_lines(entry)
        lines.append("")
    return "\n".join(lines).rstrip()


def main() -> None:
    """Print who sent what, and the report."""
    claims: list[Claim] = []
    for subagent, records in load_reports().items():
        complete, incomplete = read_claims(records)
        claims += complete
        print(f"{subagent}: {len(complete)} claims")
        for record, missing in incomplete:
            print(f"  back to the subagent: {record.get('excerpt')!r}")
            print(f"  missing: {', '.join(missing)}")
    print()
    text = report(claims)
    print(text)
    print()
    lost = len(lost_claims(claims, text))
    print(f"Claims that got lost on the way into the report: {lost}")


if __name__ == "__main__":
    main()
```

## Step 4: the tests

### `tests/s13_reliability/test_merge.py` (exact content)

```python
"""The merge keeps every source, every date and both sides of a conflict."""

from dataclasses import replace

import pytest

from eshopclaude.s13_reliability.claims import (
    Claim,
    Source,
    load_reports,
    missing_parts,
    read_claims,
)
from eshopclaude.s13_reliability.merge import (
    CHANGED,
    CONTESTED,
    ESTABLISHED,
    ONE_SOURCE,
    lost_claims,
    merge,
)
from eshopclaude.s13_reliability.merge_demo import main, report
from eshopclaude.shop_data import DATA_DIR


def claim(value, publisher="A", date="2026-10-01", **changes):
    source = Source(f"{publisher}-{date}.md", "x", publisher, date, "x")
    one = Claim("S", "delivery time", value, "days", "words", source)
    return replace(one, **changes)


@pytest.fixture(name="claims")
def claims_fixture():
    return [
        one for records in load_reports().values()
        for one in read_claims(records)[0]
    ]


def status(*claims):
    entries = merge(list(claims))
    assert len(entries) == 1
    return entries[0].status()


def test_every_excerpt_stands_in_its_document(claims):
    assert len(claims) == 9
    for one in claims:
        folder = "suppliers"
        if one.source.address.startswith("https://"):
            folder = "web_pages"
        path = DATA_DIR / folder / one.source.document
        text = path.read_text(encoding="utf-8")
        assert one.excerpt in text
        assert one.source.date in text
        assert one.source.publisher in text


def test_a_claim_without_its_source_goes_back():
    complete, incomplete = read_claims(load_reports()["web-searcher"])
    assert len(complete) == 3
    [(record, missing)] = incomplete
    assert record["value"] == 12
    assert missing == [
        "source.document", "source.address", "source.publisher",
        "source.date",
    ]


def test_a_claim_without_a_date_is_not_complete():
    record = load_reports()["web-searcher"][0]
    assert missing_parts(record) == []
    del record["source"]["date"]
    assert missing_parts(record) == ["source.date"]
    assert missing_parts({**record, "source": None, "excerpt": ""}) == [
        "excerpt", "source.document", "source.address", "source.publisher",
        "source.date", "source.basis",
    ]


def test_zero_is_a_value():
    record = load_reports()["web-searcher"][0]
    assert missing_parts({**record, "value": 0}) == []


def test_the_same_value_from_two_publishers_is_one_entry_with_both_sources():
    entries = merge([claim(45), claim(45, "B")])
    assert len(entries) == 1
    assert entries[0].status() == ESTABLISHED
    assert [one.source.publisher for one in entries[0].claims] == ["A", "B"]


def test_two_documents_of_one_publisher_are_one_source():
    assert status(claim(45), claim(45, date="2026-11-01")) == ONE_SOURCE


def test_two_publishers_with_two_values_are_contested():
    entry = merge([claim(10), claim(17, "B")])[0]
    assert entry.status() == CONTESTED
    assert list(entry.values()) == [10, 17]


def test_a_later_date_does_not_settle_a_conflict():
    assert status(claim(10), claim(17, "B", "2026-12-24")) == CONTESTED


def test_a_majority_does_not_settle_a_conflict():
    entry = merge([claim(10), claim(10, "B"), claim(17, "C")])[0]
    assert entry.status() == CONTESTED
    assert [len(one) for one in entry.values().values()] == [2, 1]


def test_a_new_value_of_the_same_publisher_is_a_change():
    old, new = claim(21, date="2026-10-02"), claim(14, date="2026-12-08")
    assert status(old, new) == CHANGED
    entry = merge([new, old])[0]  # the order of the reports says nothing
    assert list(entry.values()) == [21, 14]
    again = claim(21, date="2026-11-01")
    assert status(old, again, new) == CHANGED


def test_one_publisher_with_two_values_on_one_day_is_contested():
    assert status(claim(21), claim(14)) == CONTESTED


def test_a_value_that_comes_back_is_contested():
    back = claim(21, date="2026-12-01")
    assert status(claim(21), claim(14, date="2026-11-01"), back) == CONTESTED


def test_another_topic_is_another_entry():
    price = claim(10, topic="price per unit")
    assert len(merge([claim(10), price, claim(10, supplier="T")])) == 3


def test_two_units_stop_the_merge():
    with pytest.raises(ValueError, match="weeks and days"):
        merge([claim(21), claim(3, "B", unit="weeks")])


def test_the_same_claim_two_times_counts_one_time():
    assert len(merge([claim(10), claim(10)])[0].claims) == 1


def test_no_claim_gets_lost_on_the_way_to_the_report(claims):
    text = report(claims)
    assert lost_claims(claims, text) == []
    for one in claims:
        assert one.source.basis in text


@pytest.mark.parametrize("number", range(9))
def test_the_check_finds_every_claim_that_was_dropped(claims, number):
    dropped = claims[number]
    text = report([one for one in claims if one != dropped])
    assert lost_claims(claims, text) == [dropped]


def test_a_value_without_its_source_is_lost_too(claims):
    text = report(claims)
    for part in ("shenzhen_transit_times.md", "2026-10-20"):
        [lost] = lost_claims(claims, text.replace(part, "a web page"))
        assert lost.source.document == "shenzhen_transit_times.md"


def test_another_number_is_not_this_value(claims):
    [ten] = [one for one in claims if one.value == 10]
    text = report(claims).replace("    10 days: ", "    110 days: ")
    assert lost_claims(claims, text) == [ten]


def test_the_report_has_its_parts(claims):
    parts = {}
    for line in report(claims).splitlines():
        if line and not line.startswith(" "):
            part = parts.setdefault(line, [])
        elif line.startswith("  ") and not line.startswith("    "):
            part.append(line.strip())
    assert parts["WELL ESTABLISHED"] == ["Lotus Port, delivery time: 45 days"]
    assert parts["CONTESTED"] == [
        "Harbor Dock, delivery time: 10 days or 17 days"
    ]
    assert parts["CHANGED OVER TIME"] == [
        "Alder Peripherals, delivery time: 21 days, and later 14 days"
    ]
    assert len(parts["ONE SOURCE ONLY"]) == 3


def test_the_demo_names_the_claim_that_goes_back(capsys):
    main()
    text = capsys.readouterr().out
    assert "document-analyst: 6 claims" in text
    assert "web-searcher: 3 claims" in text
    assert "missing: source.document" in text
    assert text.endswith("into the report: 0\n")
```

## Step 5: the README files

1. In `src/eshopclaude/s13_reliability/README.md`, in the place of this text, which stands there one time:

```text
# Section 13: which values does a person check? (task statement 5.5)
```

write:

```text
# Section 13: which values does a person check, and who says so? (task statements 5.5 and 5.6)
```

2. In `src/eshopclaude/s13_reliability/README.md`, right after this text, which stands there one time:

```text
| `live_run.py` | One batch with a real model: it reads all 90 documents |
```

add:

```text
| `data/web_pages/` in the root | Three web pages about suppliers: a survey, a piece of news, and the times of a freight company. They are invented for this course |
| `data/supplier_claims.json` in the root | What two subagents reported about three suppliers. We took the claims from the documents by hand |
| `claims.py` | A claim as data: a value, the words of the document, and apart from them the source with its date |
| `merge.py` | Brings the claims together. Every value keeps every source |
| `merge_demo.py` | The report in four parts, and the check for a lost claim |
```

3. In `src/eshopclaude/s13_reliability/README.md`, in the place of this text, which stands there one time:

````text
None of these commands needs an API key. The last one prints one scan, and under it the values that stand on its paper.
````

write:

````text
None of these commands needs an API key. The last one prints one scan, and under it the values that stand on its paper.

The next step of the example, the merge of the claims, has its own tag:

```text
git checkout s13-claims-merge
python -m pip install -e ".[dev]"
python -m pytest tests/s13_reliability -q
python -m eshopclaude.s13_reliability.merge_demo
```
````

4. In `src/eshopclaude/s13_reliability/README.md`, directly before this text, which stands there one time:

````text
## What this example does not do
````

put:

````text
## Every claim keeps its source

Two subagents have read about three suppliers of docking stations: one read the documents of the suppliers, and one read web pages. `merge_demo` brings their claims together:

```text
document-analyst: 6 claims
web-searcher: 3 claims
  back to the subagent: 'Most dealers say that Harbor Dock needs about 12 days.'
  missing: source.document, source.address, source.publisher, source.date

WELL ESTABLISHED
  Lotus Port, delivery time: 45 days
    45 days: lotus_port_price_list.md, 2026-09-15, a price list of the supplier
    45 days: shenzhen_transit_times.md, 2026-10-20, measured by the publisher, 28 containers

CONTESTED
  Harbor Dock, delivery time: 10 days or 17 days
    10 days: harbor_dock_terms.md, 2026-11-10, supply terms of the supplier
    17 days: docking_station_delivery_survey.md, 2026-12-17, a survey, an average of 23 shops

CHANGED OVER TIME
  Alder Peripherals, delivery time: 21 days, and later 14 days
    21 days: alder_offer.md, 2026-10-02, an offer of the supplier
    14 days: alder_new_warehouse.md, 2026-12-08, news of the supplier, valid since 1 December

ONE SOURCE ONLY
  Alder Peripherals, price per unit: 41.00 USD
    41.00 USD: alder_offer.md, 2026-10-02, an offer of the supplier
  Harbor Dock, price per unit: 46.00 USD
    46.00 USD: harbor_dock_terms.md, 2026-11-10, supply terms of the supplier
  Lotus Port, price per unit: 33.50 USD
    33.50 USD: lotus_port_price_list.md, 2026-09-15, a price list of the supplier

Claims that got lost on the way into the report: 0
```

- **The content stands apart from the source.** A claim has a value and the words of its document. Its source has the document, the address, the publisher, the date, and what the source says about itself: an offer, a survey, a measurement.
- **A claim without a source goes back to its subagent.** `missing_parts` names what is missing. The claim of 12 days could be true. But nobody can check it, so it does not enter the report.
- **The merge never picks a value.** Harbor Dock promises 10 days, and shops waited 17 days on average. Both can be true. The entry says "contested", and the coordinator decides what happens next: ask the supplier, plan with the longer time, or show both numbers.
- **A newer date does not settle a conflict between two publishers.** It settles something else: when one publisher gives a new value later, the old one is out of date. Alder Peripherals had 21 days in October, and 14 days since December. Without the dates, this would look like a contradiction.
- **Two documents of one publisher are one source.** A value is well established only when two publishers say the same.
- **`lost_claims` checks the text of a report:** each claim must stand there with its value, its document and its date in one line. A model that writes the report can drop the 10 days and keep the 17, and the text still reads well. So code looks for it.

````

5. In `src/eshopclaude/s13_reliability/README.md`, right after this text, which stands there one time:

```text
- **The program plays the person here:** it knows every paper. So the demo can also print how many automatic values are wrong. A real team never sees this number.
```

add:

```text
- **`merge.py` compares numbers with the same unit.** When one claim says 3 weeks and another one 21 days, it stops. And it cannot see that two topics with different names are the same: the subagents get a fixed list of topics.
- **"Changed over time" follows a simple rule:** the same publisher, and every new value is later than the old one. **Two publishers with two values are always "contested" here,** also when one number describes last year and the other one this year. Then the difference can be time and no conflict. The code cannot know this, so both dates stand in the report, and the coordinator or a person reads them.
```

6. In `README.md`, in the place of this text, which stands there one time:

```text
1444 passed
```

write:

```text
1473 passed
```

7. In `README.md`, right after this text, which stands there one time:

```text
- **The course also adds nine support messages** in `data/support_messages.json`, for the escalation rules. We wrote them, too.
```

add:

```text
- **The course also adds three web pages about suppliers** in `data/web_pages/`, and the claims of two subagents in `data/supplier_claims.json`. The pages and their publishers are invented.
```

8. In `README.md`, right after this text, which stands there one time:

```text
| `s13-confidence-routing` | Section 13: 90 supplier documents read with a confidence for each value, the accuracy by kind and field, a limit for each cell, the way of every value, and one kept live run |
```

add:

```text
| `s13-claims-merge` | Section 13: claims as data, each with its source and its date, and a merge that keeps every source and both sides of a conflict |
```

9. In `README.md`, in the place of this text, which stands there one time:

```text
| `src/eshopclaude/s13_reliability/` | Section 13: which extracted values a person checks. Its own README says how to run it |
```

write:

```text
| `src/eshopclaude/s13_reliability/` | Section 13: which extracted values a person checks, and a report in which every claim keeps its source. Its own README says how to run it |
```

10. In `prompts/README.md`, right after this text, which stands there one time:

```text
| `34_s13-confidence-routing.md` | `s13-confidence-routing` | Section 13: 90 documents with their papers, a tool with a confidence for each value, the accuracy table, the limits, the router, the sample and one kept live run, with their tests, and what every live run of the course cost |
```

add:

```text
| `35_s13-claims-merge.md` | `s13-claims-merge` | Section 13: three web pages, the claims of two subagents, the merge that never picks a value, and the report in four parts, with their tests |
```

## Step 6: build and test

```text
python -m compileall -q src
python -m pytest tests/s13_reliability -q --basetemp "<scratch folder>"
python -m pytest -q --basetemp "<scratch folder>"
python -m eshopclaude.s13_reliability.merge_demo
```

The second command ends with `96 passed`, and the third one with `1473 passed`. The last command prints the report in four parts, the same as in the README of the example.

## Step 7: keep the output, commit and tag

Create `test-runs/s13-claims-merge.txt` with: the date and time, the output of `python --version`, and the four commands of step 6, each with its exit code and its full output. Keep only the runs that passed, and write no path of this computer: write `"<scratch folder>"` after `--basetemp`.

```text
git add -A
git status --short
git commit -m "s13-claims-merge: claims as data, each with its source and its date, a merge that keeps every source and never picks a value, and a report in four parts"
git tag s13-claims-merge
```

Before the commit, `git status --short` lists the new files of steps 2 to 4, `test-runs/s13-claims-merge.txt`, the three changed README files and `prompts/35_s13-claims-merge.md`. Do not push.

## Step 8: report

Tell me, in a few lines: the last line of both test runs, the output of `git log --oneline -3` and of `git status --short`, the last line of `git tag --sort=creatordate`, and anything that did not go as this prompt says.

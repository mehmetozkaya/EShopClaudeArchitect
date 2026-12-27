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

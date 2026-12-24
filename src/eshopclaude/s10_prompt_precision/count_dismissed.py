"""Count the dismissed findings of each category.

Start it with: python -m eshopclaude.s10_prompt_precision.count_dismissed
It reads labeled_findings.json: 42 findings of the review job, each
with the decision of a developer. The findings are invented for this
course. No model is called.

  accepted: the developer agreed, and fixed the code.
  dismissed: the finding was wrong or of no use, a false positive.
  open: nobody has decided yet, so the finding does not count.
"""

import json
import sys
from pathlib import Path
from typing import Any

LABELED = Path(__file__).with_name("labeled_findings.json")
LABELS = ("accepted", "dismissed", "open")
LIMIT = 0.5  # our own number: the exam guide names none
MIN_DECISIONS = 5  # with fewer decisions, a share says little


def load(path: Path = LABELED) -> list[dict[str, Any]]:
    """The labeled findings."""
    return json.loads(path.read_text(encoding="utf-8"))


def count(findings: list[dict[str, Any]]) -> dict[str, dict[str, int]]:
    """For each category: how many findings have each label."""
    counts: dict[str, dict[str, int]] = {}
    for finding in findings:
        one = counts.setdefault(
            finding["category"], {label: 0 for label in LABELS}
        )
        one[finding["label"]] += 1
    return counts


def decided(one: dict[str, int]) -> int:
    """The findings that a developer has accepted or dismissed."""
    return one["accepted"] + one["dismissed"]


def share(one: dict[str, int]) -> float:
    """The dismissed part of the decided findings, from 0 to 1."""
    return one["dismissed"] / decided(one) if decided(one) else 0.0


def verdict(one: dict[str, int]) -> str:
    """What the numbers say about one category."""
    if decided(one) < MIN_DECISIONS:
        return "too few decisions"
    return "above the limit" if share(one) > LIMIT else "keep"


def above_the_limit(counts: dict[str, dict[str, int]]) -> list[str]:
    """The categories to switch off for a time."""
    return [
        name for name, one in counts.items()
        if verdict(one) == "above the limit"
    ]


def report(findings: list[dict[str, Any]]) -> str:
    """The table, and what happens without the noisy categories."""
    counts = count(findings)
    names = sorted(counts, key=lambda name: (-share(counts[name]), name))
    all_decided = sum(decided(one) for one in counts.values())
    all_dismissed = sum(one["dismissed"] for one in counts.values())
    lines = [
        f"{len(findings)} findings, {all_decided} decided, "
        f"{all_dismissed} of them dismissed",
        f"The limit: more than {LIMIT:.0%} dismissed, with "
        f"{MIN_DECISIONS} decisions or more",
        "",
        "category       decided  dismissed  share",
    ]
    for name in names:
        one = counts[name]
        bar = "#" * round(share(one) * 10)
        lines.append(
            f"{name:<14} {decided(one):>7} {one['dismissed']:>10}"
            f"  {share(one):>5.0%}  {bar:<10}  {verdict(one)}"
        )
    off = above_the_limit(counts)
    if off:
        lost = sum(counts[name]["accepted"] for name in off)
        lines += [
            "",
            f"Without {' and '.join(sorted(off))}: "
            f"{all_dismissed - sum(counts[n]['dismissed'] for n in off)} of "
            f"{all_decided - sum(decided(counts[n]) for n in off)} "
            "findings dismissed",
            f"The price for that time: {lost} accepted findings are "
            "missing too",
        ]
    return "\n".join(lines)


def main() -> int:
    """Print the report of the labeled findings."""
    print(report(load()))
    return 0


if __name__ == "__main__":
    sys.exit(main())

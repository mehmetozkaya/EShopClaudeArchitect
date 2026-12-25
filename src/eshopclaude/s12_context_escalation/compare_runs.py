"""Which exact facts of the case stand in the two kept answers.

Start it with: python -m eshopclaude.s12_context_escalation.compare_runs
No model is called. The customer asks for a list with 14 exact values.
The table says for each of them if it stands in the last summary, in the
answer without the case facts, and in the answer with them. The check
looks for the value only. A person reads if it stands at the right order.
"""

import json
import re
import sys
from datetime import date
from pathlib import Path
from typing import Any

from eshopclaude.s12_context_escalation.long_case import full_orders, replay

FOLDER = Path(__file__).resolve().parents[3] / "live" / "s12-case-facts"
RUNS = ("without_facts", "with_facts")
AMOUNT = re.compile(r"(?<![\d.,])\d{1,3}(?:,\d{3})*\.\d{2}(?!\d)")


def asked_facts() -> dict[str, str]:
    """The 14 values that the question asks for, from the tool results."""
    facts = replay().facts
    asked = {}
    for number, order in facts.orders.items():
        asked[f"{number}: order number"] = str(number)
        asked[f"{number}: ordered"] = order["createdAt"][:10]
        asked[f"{number}: paid"] = f"{order['total']:.2f}"
        for refund in facts.refunds.get(number, {}).values():
            asked[f"{number}: money back"] = f"{refund['amount']:.2f}"
            asked[f"{number}: back by"] = refund["moneyBackBy"]
        if number in facts.expectations:
            wish = facts.expectations[number]
            asked[f"{number}: needed before"] = wish["before"]
    return asked


def ways_to_write(value: str) -> list[str]:
    """Patterns for one value: a date and an amount have several forms."""
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
        found = date.fromisoformat(value)
        month = f"{found:%b}(?:{f'{found:%B}'[3:]})?"  # Nov or November
        return [value, f"{found.day} {month}", f"{month} {found.day}"]
    ways = [re.escape(value)]
    if value.endswith(".00"):
        # 30 dollars is the same amount, and "30 days" is none
        whole = value[:-3]
        ways += [f"{whole} (?:dollars|USD)", f"(?:[$]|USD) ?{whole}"]
    return ways


def stands_in(value: str, text: str) -> bool:
    """True when the text holds this value as a whole."""
    return any(
        re.search(rf"(?<![\d.,])(?:{way})(?!\d|[.,]\d)", text)
        for way in ways_to_write(value)
    )


def other_amounts(text: str) -> list[str]:
    """Amounts of an answer that stand nowhere in the case."""
    known = set(asked_facts().values()) | {"219.00", "10.00"}
    for order in full_orders().values():
        known |= {f"{one['unitPrice']:.2f}" for one in order["lines"]}
    return [
        found for found in dict.fromkeys(AMOUNT.findall(text))
        if found.replace(",", "") not in known
    ]


def load_run(name: str, folder: Path) -> dict[str, Any]:
    """One kept run."""
    return json.loads((folder / f"{name}.json").read_text(encoding="utf-8"))


def table(runs: dict[str, dict[str, Any]]) -> list[str]:
    """One row for each value, and the counts under them."""
    texts = {
        "last summary": runs["without_facts"]["summaries"][-1]["text"],
        "without facts": runs["without_facts"]["answer"],
        "with facts": runs["with_facts"]["answer"],
    }
    asked = asked_facts()
    lines = [
        f"{'fact':<24}{'value':<13}" + "".join(f"{one:<15}" for one in texts)
    ]
    for name, value in asked.items():
        cells = [
            "yes" if stands_in(value, text) else "-" for text in texts.values()
        ]
        lines.append(
            f"{name:<24}{value:<13}" + "".join(f"{one:<15}" for one in cells)
        )
    counts = [
        f"{sum(stands_in(one, text) for one in asked.values())} of {len(asked)}"
        for text in texts.values()
    ]
    lines.append(f"{'together':<37}" + "".join(f"{one:<15}" for one in counts))
    return [line.rstrip() for line in lines]


def main() -> int:
    """Print the table."""
    try:
        runs = {name: load_run(name, FOLDER) for name in RUNS}
    except FileNotFoundError:
        print("A kept run is missing in live/s12-case-facts/.")
        return 1
    print("\n".join(table(runs)))
    for name, run in runs.items():
        found = other_amounts(run["answer"])
        print(
            f"{name}: amounts that the case does not have: "
            f"{', '.join(found) or 'none'}"
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())

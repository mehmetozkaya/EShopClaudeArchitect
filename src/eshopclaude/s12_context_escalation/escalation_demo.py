"""Nine support messages through the rules, and through two bad signs.

Start it with: python -m eshopclaude.s12_context_escalation.escalation_demo
No model is called. We wrote the messages, and also the sentiment and
the confidence score of each one. They show a reason, and they measure
nothing.
"""

import sys

from eshopclaude.s12_context_escalation.escalation_rules import (
    GO_ON,
    HAND_OVER,
    Case,
    load_cases,
    next_step,
)

ENOUGH = 0.7  # a score under this number would hand over


def by_sentiment(case: Case) -> str:
    """A wrong sign: an angry customer goes to a person."""
    return HAND_OVER if case["sentiment"] == "angry" else GO_ON


def by_confidence(case: Case) -> str:
    """A wrong sign: a low score of the model goes to a person."""
    return HAND_OVER if case["confidence"] < ENOUGH else GO_ON


def report() -> list[str]:
    """One row for each message."""
    lines = [
        f"{'message':<28}{'rule':<6}{'our rules':<13}"
        f"{'by sentiment':<15}by confidence"
    ]
    for case in load_cases():
        step, number = next_step(case)
        cells = []
        for other in (by_sentiment(case), by_confidence(case)):
            cells.append("same" if other == step else other)
        lines.append(
            f"{case['id']:<28}{number or '-':<6}{step:<13}"
            f"{cells[0]:<15}{cells[1]}"
        )
    return lines


if __name__ == "__main__":
    print("\n".join(report()))
    sys.exit(0)

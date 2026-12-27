"""When the support agent hands over, when it asks, when it goes on.

The model reads the message: does the customer ask for a person, and
what does the policy say? The search gives the number of customers,
and our code counts the tries. Then our code decides the next step.
The rules stand in one list. Each rule has a check for the code and a
text for the system prompt, side by side. No program can tell if the
two mean the same: whoever changes one of them reads the other one.
"""

import json
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from eshopclaude.shop_data import DATA_DIR

HAND_OVER = "hand over"
ASK = "ask"
GO_ON = "go on"
MAX_TRIES = 2  # our own number: the exam guide names none

Case = dict[str, Any]


@dataclass(frozen=True)
class Rule:
    """One rule: when it applies, and what the agent does then."""

    when: str
    applies: Callable[[Case], bool]
    step: str
    how: str


RULES = (
    Rule(
        when="The customer clearly asks for a person.",
        applies=lambda case: case["asks_for_a_person"],
        step=HAND_OVER,
        how="Do it at once. Look nothing up first, and ask no question. "
            "When nobody has verified the customer yet, write "
            "\"not verified\" as the customer ID.",
    ),
    Rule(
        when=f"{MAX_TRIES} tries in a row did not bring the case forward.",
        applies=lambda case: case["tries_without_progress"] >= MAX_TRIES,
        step=HAND_OVER,
        how="Say what you tried, so that the person does not start again.",
    ),
    Rule(
        when="A search finds more than one customer.",
        applies=lambda case: case["customers_found"] > 1,
        step=ASK,
        how="Ask for one more detail, such as the email address or an "
            "order number. Never pick one of the customers.",
    ),
    Rule(
        when="The policy does not speak of the request, it is not clear, "
             "or it leaves the decision to a person.",
        applies=lambda case: case["policy"] != "covers",
        step=HAND_OVER,
        how="Say that a person of the team decides it. Do not guess what "
            "the policy could mean.",
    ),
)
OTHERWISE = (
    "No rule applies: go on and solve the case yourself, also when it is "
    "long. When the policy says no, explain it: this is an answer, and no "
    "reason to hand over. When the customer is angry, say that you "
    "understand it, and offer the solution. Anger alone is no reason to "
    "hand over, and your own doubt is none either."
)


def next_step(case: Case) -> tuple[str, int | None]:
    """The step, and the number of the rule that decided it.

    The first rule that applies decides. The function never reads the
    fields sentiment and confidence.
    """
    for number, rule in enumerate(RULES, start=1):
        if rule.applies(case):
            return rule.step, number
    return GO_ON, None


def load_cases() -> list[Case]:
    """The support messages, each with what the agent knows."""
    path = DATA_DIR / "support_messages.json"
    return json.loads(path.read_text(encoding="utf-8"))

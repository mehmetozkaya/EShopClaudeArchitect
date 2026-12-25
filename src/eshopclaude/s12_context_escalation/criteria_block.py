"""The same rules as text, for the system prompt of the agent.

Start it with: python -m eshopclaude.s12_context_escalation.criteria_block
It prints the block: the rules, and four examples. The step of each
example comes from next_step, so an example always says what the code
decides.
"""

import sys

from eshopclaude.s12_context_escalation.escalation_rules import (
    OTHERWISE,
    RULES,
    Case,
    load_cases,
    next_step,
)


def example(case: Case) -> str:
    """One few-shot example: the message, what is known, the step."""
    step, number = next_step(case)
    reason = f"Rule {number} applies." if number else "No rule applies."
    return "\n".join([
        "<example>",
        f"Customer: {case['message']}",
        f"Known: {case['known']}",
        f"Step: {step}. {reason}",
        "</example>",
    ])


def criteria_block() -> str:
    """The rules and the examples, as they go into the system prompt."""
    lines = [
        "# When to hand over to a person",
        "",
        "Check these rules from the top. The first one that applies decides.",
        "",
    ]
    for number, rule in enumerate(RULES, start=1):
        lines.append(f"{number}. {rule.when} -> {rule.step}. {rule.how}")
    lines += ["", OTHERWISE, "", "## Examples"]
    for case in load_cases():
        if case["example"]:
            lines += ["", example(case)]
    return "\n".join(lines)


if __name__ == "__main__":
    print(criteria_block())
    sys.exit(0)

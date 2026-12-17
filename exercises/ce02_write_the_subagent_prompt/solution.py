"""Coding exercise: write the subagent's prompt. The solution.

The prompt is the only thing that reaches a subagent. So it holds
the objective and every finding, each with its source.
"""

import json

OBJECTIVE = (
    "Recommend one supplier of USB-C docking stations for a first "
    "order of 100 units, and say why."
)
FINDINGS_HEAD = "FINDINGS (JSON):"
FINDINGS = [
    {
        "id": "F1",
        "claim": "Alder needs an order of 200 units or more.",
        "excerpt": "Minimum order: 200 units.",
        "document": "alder_offer.md",
        "section": "2. Prices",
        "date": "2026-10-02",
    },
    {
        "id": "F2",
        "claim": "Lotus Port needs an order of 500 units or more.",
        "excerpt": "| LP-D10 | 10 | 33.50 USD | 500 units |",
        "document": "lotus_port_price_list.md",
        "section": "1. Docking stations",
        "date": "2026-09-15",
    },
    {
        "id": "F3",
        "claim": "Harbor Dock has no minimum order.",
        "excerpt": "No minimum order.",
        "document": "harbor_dock_terms.md",
        "section": "1. Products and prices",
        "date": "2026-11-10",
    },
]


def build_subagent_prompt(objective, findings):
    """Return the prompt for the subagent that writes the report.

    The subagent starts with an empty context. It does not see the
    conversation of the coordinator. It sees only this prompt.

    findings is a list of dictionaries. Each one has the keys "id",
    "claim", "excerpt", "document", "section" and "date".

    Return one string with three parts, each on a new line:
    the objective, the line FINDINGS_HEAD, and the findings as JSON.
    """
    items = []
    for finding in findings:
        items.append(
            {
                "id": finding["id"],
                "claim": finding["claim"],
                "excerpt": finding["excerpt"],
                "source": {
                    "document": finding["document"],
                    "section": finding["section"],
                    "date": finding["date"],
                },
            }
        )
    block = json.dumps(items, indent=2)
    return objective + "\n" + FINDINGS_HEAD + "\n" + block

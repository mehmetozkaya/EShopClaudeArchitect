"""Coding exercise: write the subagent's prompt.

Complete the function build_subagent_prompt at the end of this file.
No model is called here: the tests read the prompt that you build.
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
    # TODO 1: start the prompt with the objective.
    # TODO 2: add the line FINDINGS_HEAD.
    # TODO 3: add EVERY finding, as one JSON list (json.dumps).
    #         Keep the content apart from the source. Each finding
    #         becomes a dictionary with the keys "id", "claim",
    #         "excerpt" and "source". The value of "source" is a
    #         dictionary with "document", "section" and "date".
    return "Write the report from what we found about the suppliers."

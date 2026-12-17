"""The prompt of a subagent: the only thing that reaches it.

A subagent does not get the conversation of the coordinator. So the
prompt carries the task and the complete findings, and it keeps the
content of each finding apart from its source.
"""

import json
from typing import Any

from claude_agent_sdk import ClaudeAgentOptions

from eshopclaude.s04_coordinators.findings import Finding

REPORT_WRITER_PROMPT = """\
You write short reports for the EShopClaude catalog team.
You have no tools. You know only what your prompt holds.
Never invent a supplier, a price or a source.
"""

# The weak prompt points at the findings. It does not hold them.
WEAK_PROMPT = (
    "Recommend one supplier of USB-C docking stations for a first "
    "order of 100 units. Use what we found about the three suppliers."
)

TASK = """\
Objective: recommend one supplier of USB-C docking stations for a
first order of 100 units, and say why in at most 100 words.

Output format: first the recommendation. Then a list "Sources" with
one line for each finding that you used: its id, its document, its
section and its date.

Sources: use only the findings below. Each finding has its content
(a claim and an excerpt) and, apart from it, its source.

Boundaries: add no fact that is not in the findings. If the findings
cannot answer the question, say what is missing.
"""

FINDINGS_HEAD = "FINDINGS (JSON):"


def finding_to_dict(finding: Finding) -> dict[str, Any]:
    """One finding for the prompt: content apart from metadata."""
    return {
        "id": finding.id,
        "claim": finding.claim,
        "excerpt": finding.excerpt,
        "source": {
            "document": finding.document,
            "section": finding.section,
            "date": finding.date,
        },
    }


def build_subagent_prompt(findings: list[Finding]) -> str:
    """The full prompt: the task, then every finding with its source."""
    data = [finding_to_dict(finding) for finding in findings]
    block = json.dumps(data, indent=2, ensure_ascii=False)
    return f"{TASK}\n{FINDINGS_HEAD}\n{block}\n"


def findings_in_prompt(prompt: str) -> list[Any]:
    """The findings that a prompt holds, read back from its text."""
    _, head, block = prompt.partition(FINDINGS_HEAD)
    if not head:
        return []
    try:
        data = json.loads(block)
    except json.JSONDecodeError:
        return []
    return data if isinstance(data, list) else []


def missing_from_prompt(prompt: str, findings: list[Finding]) -> list[str]:
    """The ids of the findings that are not complete in the prompt."""
    present = findings_in_prompt(prompt)
    return [
        finding.id
        for finding in findings
        if finding_to_dict(finding) not in present
    ]


def build_writer_options() -> ClaudeAgentOptions:
    """A new context for the report writer: only its two prompts."""
    return ClaudeAgentOptions(
        system_prompt=REPORT_WRITER_PROMPT,  # its own system prompt
        tools=[],  # no tool: it works only from its prompt
        allowed_tools=[],
        permission_mode="dontAsk",
        max_turns=2,  # a safety limit: one answer is enough
        setting_sources=[],  # no settings, no CLAUDE.md of this computer
    )

"""The same tool with three more fields, so that a record checks itself.

calculated_total and conflict_detected are names of the exam guide.
stated_total stands in the first tool already.
"""

from typing import Any

from eshopclaude.s11_structured_output.extraction import (
    HERE,
    build_request,
    system_prompt,
)
from eshopclaude.s11_structured_output.invoice_tool import (
    INVOICE_SCHEMA,
    INVOICE_TOOL,
)

CHECK_FIELDS: dict[str, Any] = {
    "calculated_total": {
        "type": "number",
        "description": "Your own sum of the amounts of all lines.",
    },
    "conflict_detected": {
        "type": "boolean",
        "description": (
            "True when the document contradicts itself, for example when "
            "its lines do not add up to the total that it prints."
        ),
    },
    "conflict_note": {
        "type": ["string", "null"],
        "description": "What does not fit, in one sentence.",
    },
}

CHECKED_SCHEMA: dict[str, Any] = {
    **INVOICE_SCHEMA,
    "properties": {**INVOICE_SCHEMA["properties"], **CHECK_FIELDS},
    "required": [*INVOICE_SCHEMA["required"], *CHECK_FIELDS],
}
CHECKED_TOOL: dict[str, Any] = {**INVOICE_TOOL, "input_schema": CHECKED_SCHEMA}


def check_rules() -> str:
    """The rules for the three fields. They follow the first rules."""
    path = HERE / "prompts" / "checks.md"
    return path.read_text(encoding="utf-8")


def checked_request(message: str, setting: str) -> dict[str, Any]:
    """A request with the three more fields and their rules."""
    system = system_prompt() + check_rules()
    return build_request(message, setting, CHECKED_TOOL, system)

"""Steps 1 and 3: the tool of the lab, and its request.

New documents show what a schema lacks. The one of Section 11 does not
allow null for the currency, and one of our documents prints none. It
also calls every document an invoice that asks us to pay, and a payment
reminder does so too.
"""

from pathlib import Path
from typing import Any

from eshopclaude.s11_structured_output.checked_tool import (
    CHECKED_SCHEMA,
    CHECKED_TOOL,
    check_rules,
)
from eshopclaude.s11_structured_output.extraction import (
    build_request,
    system_prompt,
)
from eshopclaude.s11_structured_output.invoice_model import validation_errors

EXAMPLES = Path(__file__).resolve().parent / "prompts" / "examples.md"
SETTING = "auto_strict"  # the default model refuses a forced tool


def lab_schema() -> dict[str, Any]:
    """The schema of Section 11, with two fields that are better."""
    kind = {
        **CHECKED_SCHEMA["properties"]["document_kind"],
        "description": (
            "invoice: a new bill, which we book one time. credit_note: it "
            "gives money back. other: another kind of document, named in "
            "document_kind_detail, for example a reminder about a bill that "
            "was sent before. unclear: the document does not say what it is."
        ),
    }
    currency = {
        "type": ["string", "null"],
        "description": (
            "The three letters of the currency: USD, EUR. Null when the "
            "document does not print a currency."
        ),
    }
    fields = {**CHECKED_SCHEMA["properties"]}
    fields.update(document_kind=kind, currency=currency)
    return {**CHECKED_SCHEMA, "properties": fields}


LAB_TOOL: dict[str, Any] = {**CHECKED_TOOL, "input_schema": lab_schema()}


def lab_request(message: str, examples: bool = False) -> dict[str, Any]:
    """A request of the lab. Step 3 adds the examples to its prompt."""
    system = system_prompt() + check_rules()
    if examples:
        system += "\n" + EXAMPLES.read_text(encoding="utf-8")
    return build_request(message, SETTING, LAB_TOOL, system)


def errors_of(record: dict[str, Any]) -> list[str]:
    """The checks of Section 11. A currency that is null is no error.

    An error would go back to the model, and ask it for a currency that
    the document does not print.
    """
    return validation_errors({**record, "currency": record["currency"] or ""})

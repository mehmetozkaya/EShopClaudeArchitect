"""The tool of the reading: every value comes with its confidence.

The model fills in the tool, as in Section 11. A confidence is a word
of the model about its own work. Nobody has checked it yet.
"""

from pathlib import Path
from typing import Any

from eshopclaude.s11_structured_output.extraction import (
    build_request,
    schema_errors,
)
from eshopclaude.s11_structured_output.invoice_tool import INVOICE_SCHEMA
from eshopclaude.s13_reliability.documents import FIELDS

PROMPT = Path(__file__).resolve().parent / "prompts" / "reading.md"
SETTING = "auto_strict"  # the default model refuses a forced tool
MAX_TOKENS = 4000  # the thinking of the model counts toward this limit


def with_confidence(value: dict[str, Any]) -> dict[str, Any]:
    """The schema of one value and of its confidence."""
    return {
        "type": "object",
        "properties": {
            "value": value,
            "confidence": {
                "type": "number",
                "description": "From 0 to 1, by the rules of the prompt.",
            },
        },
        "required": ["value", "confidence"],
        "additionalProperties": False,
    }


READING_SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {
        **{
            field: with_confidence(INVOICE_SCHEMA["properties"][field])
            for field in FIELDS
        },
        "conflict_detected": {"type": "boolean"},
        "conflict_note": {
            "type": ["string", "null"],
            "description": "What does not fit. Null when nothing is wrong.",
        },
    },
    "required": [*FIELDS, "conflict_detected", "conflict_note"],
    "additionalProperties": False,
}

READING_TOOL: dict[str, Any] = {
    "name": "record_reading",
    "description": (
        "Record six values of one supplier document, each one with your "
        "confidence. Call it one time for each document."
    ),
    "input_schema": READING_SCHEMA,
}


def reading_request(text: str) -> dict[str, Any]:
    """The request that reads one document."""
    message = (
        f"Record this document with the tool {READING_TOOL['name']}.\n\n"
        f"<document>\n{text.strip()}\n</document>"
    )
    system = PROMPT.read_text(encoding="utf-8")
    request = build_request(message, SETTING, READING_TOOL, system)
    return {**request, "max_tokens": MAX_TOKENS}


def record_errors(record: Any) -> list[str]:
    """What is wrong with the form of a record. A schema has no 0 to 1."""
    errors = schema_errors(record, READING_SCHEMA)
    if errors:
        return errors
    return [
        f"{field}: {record[field]['confidence']} is no confidence"
        for field in FIELDS
        if not 0 <= record[field]["confidence"] <= 1
    ]

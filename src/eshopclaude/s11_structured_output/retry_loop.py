"""Read, validate, and try again only when a retry can help.

An error in the reading goes back to the model with its exact message.
A value that the document does not hold goes to a person: no retry can
find it there.
"""

import json
from dataclasses import dataclass, field
from typing import Any, Callable

from eshopclaude.s11_structured_output.checked_tool import checked_request
from eshopclaude.s11_structured_output.extraction import (
    NoRecord,
    first_message,
    load_document,
    record_of,
)
from eshopclaude.s11_structured_output.invoice_model import validation_errors

MAX_RETRIES = 2
KINDS_WE_BOOK = ("invoice", "credit_note")
NEEDED = ("supplier_number",)  # accounting cannot book without it
# No tool call, two calls, or a form that was not kept: the same request
# can succeed the next time. A record that was cut off would be cut off
# again, and a refusal stays a refusal.
WORTH_A_RETRY = ("end_turn", "tool_use", "schema_enforcement_failed")


@dataclass
class Attempt:
    """One answer of the model: its record, or None, and the errors."""

    record: dict[str, Any] | None
    errors: list[str]


@dataclass
class Outcome:
    """Where a document goes: "accepted" or "person", and why."""

    goes_to: str
    reason: str
    attempts: list[Attempt] = field(default_factory=list)

    @property
    def retries(self) -> int:
        """How often the document went back to the model."""
        return max(len(self.attempts) - 1, 0)

    @property
    def solved(self) -> list[str]:
        """The fields that were wrong before, and are right in the end."""
        if not self.attempts or self.attempts[-1].record is None:
            return []
        left = fields_of(self.attempts[-1])
        found = [f for one in self.attempts[:-1] for f in fields_of(one)]
        return [one for one in dict.fromkeys(found) if one not in left]


def fields_of(attempt: Attempt) -> list[str]:
    """The field that each error names, without its values."""
    return [one.split(":")[0] for one in attempt.errors]


def retry_message(
    document: str, record: dict[str, Any], errors: list[str]
) -> str:
    """The document, the failed record, and the exact errors."""
    failed = json.dumps(record, indent=2, ensure_ascii=False)
    listed = "\n".join(f"- {one}" for one in errors)
    return (
        f"{first_message(document)}\n\n"
        "Your last record of this document has errors:\n\n"
        f"<failed_extraction>\n{failed}\n</failed_extraction>\n\n"
        f"<validation_errors>\n{listed}\n</validation_errors>\n\n"
        "Read the document again, and correct what the errors name. "
        "Every value still comes from the document."
    )


def why_a_person(record: dict[str, Any]) -> str:
    """The reason why a record without errors goes to a person, or ""."""
    if record["document_kind"] not in KINDS_WE_BOOK:
        detail = record["document_kind_detail"] or "no detail"
        return f"document_kind is {record['document_kind']}: {detail}"
    if record["conflict_detected"]:
        note = record["conflict_note"] or "no note"
        return f"the document contradicts itself: {note}"
    missing = [name for name in NEEDED if record[name] is None]
    if missing:
        return f"{', '.join(missing)} is null, and accounting needs it"
    return ""


def read_document(
    create_message: Callable[..., Any],
    name: str,
    setting: str = "auto_strict",
) -> Outcome:
    """Read one document, and try again while a retry can help."""
    document = load_document(name)
    message = first_message(document)
    attempts: list[Attempt] = []
    for _ in range(1 + MAX_RETRIES):
        response = create_message(**checked_request(message, setting))
        try:
            record = record_of(response)
        except NoRecord as error:
            attempts.append(Attempt(None, [str(error)]))
            if response.stop_reason not in WORTH_A_RETRY:
                return Outcome("person", str(error), attempts)
            continue  # the same request once more
        errors = validation_errors(record)
        attempts.append(Attempt(record, errors))
        if not errors:
            reason = why_a_person(record)
            goes_to = "person" if reason else "accepted"
            return Outcome(goes_to, reason, attempts)
        if len(attempts) > 1 and errors == attempts[-2].errors:
            return Outcome("person", "a retry changed nothing", attempts)
        message = retry_message(document, record, errors)
    reason = f"still wrong after {MAX_RETRIES} retries"
    return Outcome("person", reason, attempts)

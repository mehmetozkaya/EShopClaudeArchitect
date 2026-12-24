"""Step 2: read, check, and try again only when a retry can help.

This is the loop of Section 11, with two differences: it reads any
text, and it can start with an answer that is there already.
"""

from types import SimpleNamespace
from typing import Any, Callable

from eshopclaude.lab3_invoice_pipeline.lab_tool import errors_of, lab_request
from eshopclaude.s11_structured_output import retry_loop
from eshopclaude.s11_structured_output.extraction import (
    NoRecord,
    first_message,
    record_of,
)
from eshopclaude.s11_structured_output.retry_loop import (
    MAX_RETRIES,
    WORTH_A_RETRY,
    Attempt,
    Outcome,
    retry_message,
)


def answer_with(record: dict[str, Any]) -> SimpleNamespace:
    """A record that is there already, as an answer for the loop."""
    call = SimpleNamespace(type="tool_use", input=record)
    return SimpleNamespace(stop_reason="tool_use", content=[call])


def attempt_of(answer: Any) -> Attempt:
    """The record of an answer with its errors, or why there is none."""
    try:
        record = record_of(answer)
    except NoRecord as error:
        return Attempt(None, [str(error)])
    return Attempt(record, errors_of(record))


def why_a_person(record: dict[str, Any]) -> str:
    """The reasons of Section 11, and one more: no currency."""
    reason = retry_loop.why_a_person(record)
    if not reason and record["currency"] is None:
        return "currency is null, and accounting needs it"
    return reason


def read_text(
    create_message: Callable[..., Any],
    document: str,
    examples: bool = False,
    answer: Any = None,
) -> Outcome:
    """Bring one document to its end: accepted, or to a person.

    answer is a first answer that is there already, for example from a
    batch. Then the first new request is a retry, if one is needed.
    """
    message = first_message(document)
    attempts: list[Attempt] = []
    while len(attempts) <= MAX_RETRIES:
        if answer is None:
            answer = create_message(**lab_request(message, examples))
        attempt = attempt_of(answer)
        attempts.append(attempt)
        if attempt.record is None:
            if answer.stop_reason not in WORTH_A_RETRY:
                return Outcome("person", attempt.errors[0], attempts)
            # the same request once more
        elif not attempt.errors:
            reason = why_a_person(attempt.record)
            goes_to = "person" if reason else "accepted"
            return Outcome(goes_to, reason, attempts)
        elif len(attempts) > 1 and attempt.errors == attempts[-2].errors:
            return Outcome("person", "a retry changed nothing", attempts)
        else:
            message = retry_message(document, attempt.record, attempt.errors)
        answer = None
    reason = f"still wrong after {MAX_RETRIES} retries"
    return Outcome("person", reason, attempts)

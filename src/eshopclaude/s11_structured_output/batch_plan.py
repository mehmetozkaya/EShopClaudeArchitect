"""A batch of documents: when it goes out, what comes back, what next.

Nothing here calls the API. The functions build the requests of one
Message Batch, and they read its results in the shape of the API.
"""

import re
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any

from eshopclaude.s11_structured_output.checked_tool import checked_request
from eshopclaude.s11_structured_output.extraction import (
    NoRecord,
    first_message,
    record_of,
)
from eshopclaude.s11_structured_output.invoice_model import validation_errors
from eshopclaude.s11_structured_output.retry_loop import (
    WORTH_A_RETRY,
    why_a_person,
)
from eshopclaude.scripted_model import to_message

PROCESSING_HOURS = 24  # a batch can take this long: no time is promised
SPARE_HOURS = 2  # to fetch the results and to work on them
CUSTOM_ID = re.compile(r"[a-zA-Z0-9_-]{1,64}")
PAGE_BREAK = "\f"


# When a batch goes out


def hours_to_wait(promise_hours: int) -> int:
    """How long a document can wait for its batch, at most."""
    hours = promise_hours - PROCESSING_HOURS - SPARE_HOURS
    if hours < 1:
        raise ValueError(
            f"A promise of {promise_hours} hours is too short for a batch. "
            "Use the synchronous API."
        )
    return hours


def latest_submission(arrived: datetime, promise_hours: int) -> datetime:
    """The last moment at which the batch of a document can go out."""
    return arrived + timedelta(hours=hours_to_wait(promise_hours))


def submission_hours(promise_hours: int) -> list[int]:
    """The hours of a day at which a batch goes out."""
    return list(range(0, 24, hours_to_wait(promise_hours)))


def fits_into_a_batch(hours_left: float | None) -> bool:
    """Is one more batch in time? None means that nobody waits."""
    if hours_left is None:
        return True
    return hours_left >= PROCESSING_HOURS + SPARE_HOURS


# What goes out


def batch_requests(
    documents: dict[str, str], setting: str = "auto_strict"
) -> list[dict[str, Any]]:
    """One request for each document, with our own name as its custom_id."""
    for name in documents:
        if not CUSTOM_ID.fullmatch(name):
            raise ValueError(f"{name!r} cannot be a custom_id")
    return [
        {
            "custom_id": name,
            "params": checked_request(first_message(text), setting),
        }
        for name, text in documents.items()
    ]


# What comes back


def match(
    requests: list[dict[str, Any]], results: list[dict[str, Any]]
) -> dict[str, dict[str, Any]]:
    """Every result at the name of its request. The order says nothing."""
    found = {one["custom_id"]: one["result"] for one in results}
    sent = [one["custom_id"] for one in requests]
    if len(found) != len(results) or set(found) != set(sent):
        raise ValueError("The results do not belong to these requests.")
    return {name: found[name] for name in sent}


@dataclass
class Step:
    """What happens with a document after its batch."""

    action: str  # accept, person, retry, again or split
    reason: str = ""


def pages_of(document: str) -> list[str]:
    """The pages of a file, without the empty ones."""
    return [one for one in document.split(PAGE_BREAK) if one.strip()]


def too_long(document: str, reason: str) -> Step:
    """Split a long file. One page alone would come back as it was."""
    if len(pages_of(document)) > 1:
        return Step("split", reason)
    return Step("person", f"{reason}, and the document has one page only")


def next_step(result: dict[str, Any], document: str) -> Step:
    """What one result means for its document."""
    if result["type"] in ("expired", "canceled"):
        return Step("again", "it was not processed")
    if result["type"] == "errored":
        error = result["error"]["error"]
        if "prompt is too long" in error["message"]:
            return too_long(document, error["message"])
        if error["type"] == "invalid_request_error":
            return Step("person", f"our request is wrong: {error['message']}")
        return Step("again", error["type"])
    # succeeded: an answer came. It can still be cut off, or wrong.
    message = result["message"]
    if message["stop_reason"] == "max_tokens":
        return too_long(document, "the record was cut off")
    try:
        record = record_of(to_message(message))
    except NoRecord as error:
        again = message["stop_reason"] in WORTH_A_RETRY
        return Step("again" if again else "person", str(error))
    errors = validation_errors(record)
    if errors:
        return Step("retry", "; ".join(errors))
    reason = why_a_person(record)
    return Step("person", reason) if reason else Step("accept")


# What goes out again


def split_document(name: str, text: str) -> dict[str, str]:
    """A file with many invoices as one document for each page."""
    return {
        f"{name}_{n:04d}": page
        for n, page in enumerate(pages_of(text), start=1)
    }


def documents_to_send_again(
    documents: dict[str, str],
    steps: dict[str, Step],
    hours_left: dict[str, float | None],
) -> dict[str, dict[str, str]]:
    """Only the failed documents, on two ways: "now" and "batch".

    A document that was too long is split. When another batch would be
    late, the document goes to the synchronous API now.
    """
    ways: dict[str, dict[str, str]] = {"now": {}, "batch": {}}
    for name, step in steps.items():
        way = "batch" if fits_into_a_batch(hours_left[name]) else "now"
        if step.action == "again":
            ways[way][name] = documents[name]
        elif step.action == "split":
            ways[way].update(split_document(name, documents[name]))
    return ways

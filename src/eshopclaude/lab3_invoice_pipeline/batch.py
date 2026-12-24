"""Step 4: one real batch: its requests, its price, and what follows.

Every result finds its document by the custom_id. A record with an
error goes into the retry loop, and a file that was too long goes out
again with fewer pages.
"""

from types import SimpleNamespace
from typing import Any, Callable

from eshopclaude.lab3_invoice_pipeline.lab_tool import lab_request
from eshopclaude.lab3_invoice_pipeline.pipeline import read_text
from eshopclaude.s11_structured_output.batch_plan import (
    CUSTOM_ID,
    next_step,
    pages_of,
)
from eshopclaude.s11_structured_output.extraction import first_message
from eshopclaude.s11_structured_output.retry_loop import Outcome

PROMISE_HOURS = 30
HEADS = ("INVOICE", "CREDIT NOTE", "RECHNUNG")
# US dollars for a million tokens of the default model. A batch costs
# half. Prices change: look them up before you send a batch.
PRICE_IN = 4.00
PRICE_OUT = 20.00


def batch_requests(documents: dict[str, str]) -> list[dict[str, Any]]:
    """One request for each document. Its name is the custom_id."""
    for name in documents:
        if not CUSTOM_ID.fullmatch(name):
            raise ValueError(f"{name!r} cannot be a custom_id")
    return [
        {
            "custom_id": name,
            "params": lab_request(first_message(text), examples=True),
        }
        for name, text in documents.items()
    ]


def price(tokens_in: float, tokens_out: float, batch: bool) -> float:
    """The price in US dollars. Only answers are billed in a batch."""
    full = (tokens_in * PRICE_IN + tokens_out * PRICE_OUT) / 1_000_000
    return full / 2 if batch else full


def answer_of(message: dict[str, Any]) -> SimpleNamespace:
    """The message of a batch result, as the loop reads an answer.

    A real answer can also hold thinking and text. The loop reads only
    the calls and the stop reason.
    """
    calls = [
        SimpleNamespace(type="tool_use", input=block["input"])
        for block in message["content"] if block["type"] == "tool_use"
    ]
    return SimpleNamespace(stop_reason=message["stop_reason"], content=calls)


def invoice_pages(document: str) -> str:
    """The pages that hold an invoice, without the pages behind them."""
    return "\n".join(
        page for page in pages_of(document)
        if any(head in page for head in HEADS)
    )


def finish(
    create_message: Callable[..., Any], result: dict[str, Any], document: str
) -> tuple[Outcome, str]:
    """Bring one document to its end, and say what changed before it.

    A record without an error needs no new request.
    """
    if result["type"] == "succeeded":
        answer = answer_of(result["message"])
        outcome = read_text(create_message, document, True, answer)
        if not outcome.retries:
            return outcome, ""
        no_record = outcome.attempts[0].record is None
        return outcome, "nothing" if no_record else "the errors go along"
    step = next_step(result, document)
    changed = "nothing"
    if step.action == "split":
        document = invoice_pages(document)
        changed = "only the page with the invoice"
    if step.action == "person" or not document:
        return Outcome("person", step.reason), ""
    return read_text(create_message, document, True), changed

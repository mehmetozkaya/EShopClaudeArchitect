"""Step 4: the requests of the batch, and what follows each result."""

import pytest

from eshopclaude.lab3_invoice_pipeline.batch import (
    answer_of,
    batch_requests,
    finish,
    invoice_pages,
    price,
)
from eshopclaude.lab3_invoice_pipeline.lab_tool import lab_request
from eshopclaude.lab3_invoice_pipeline.mailbox import mailbox
from eshopclaude.s11_structured_output.batch_plan import PAGE_BREAK
from eshopclaude.s11_structured_output.extraction import first_message
from eshopclaude.scripted_model import ScriptedModel

MADE = mailbox()
NAME = "mail-001"
LONG = "table-041"
TOO_LONG = "prompt is too long: 2912345 tokens > 1000000 maximum"


@pytest.fixture
def right(full):
    return full(MADE[NAME].reading)


@pytest.fixture
def model(prepared):
    return lambda *records: ScriptedModel([prepared(one) for one in records])


def errored(kind, message):
    error = {"type": kind, "message": message}
    return {"type": "errored", "error": {"type": "error", "error": error}}


def succeeded(message):
    return {"type": "succeeded", "message": message}


def asked(model):
    return [one["messages"][0]["content"] for one in model.requests]


def test_a_request_has_its_name_and_the_examples():
    text = MADE[NAME].text
    assert batch_requests({NAME: text}) == [{
        "custom_id": NAME,
        "params": lab_request(first_message(text), examples=True),
    }]


@pytest.mark.parametrize("name", ["HD/2026/5042", "", "a" * 65])
def test_a_name_that_the_api_refuses_stops_the_batch(name):
    with pytest.raises(ValueError, match="cannot be a custom_id"):
        batch_requests({name: "text"})


def test_a_batch_costs_half():
    assert price(1_000_000, 100_000, batch=False) == pytest.approx(6.0)
    assert price(1_000_000, 100_000, batch=True) == pytest.approx(3.0)


def test_an_answer_with_thinking_is_read(prepared, right):
    message = prepared(right)
    thinking = {"type": "thinking", "thinking": "", "signature": "x"}
    message["content"].insert(0, thinking)
    answer = answer_of(message)
    assert [one.input for one in answer.content] == [right]
    assert answer.stop_reason == "tool_use"


def test_a_right_record_needs_no_new_request(model, prepared, right):
    one = model()
    outcome, changed = finish(
        one.create, succeeded(prepared(right)), MADE[NAME].text
    )
    assert (outcome.goes_to, changed) == ("accepted", "")
    assert one.requests == []


def test_a_wrong_record_goes_out_again_with_its_errors(
    model, prepared, right
):
    wrong = {**right, "order_number": "7842"}
    one = model(right)
    outcome, changed = finish(
        one.create, succeeded(prepared(wrong)), MADE[NAME].text
    )
    assert (outcome.goes_to, changed) == ("accepted", "the errors go along")
    (message,) = asked(one)
    assert "- order_number: 7842 is not a number of our shop" in message
    assert "<example>" in one.requests[0]["system"]


def test_an_answer_in_text_gets_the_same_request_again(
    model, prepared, right
):
    one = model(right)
    outcome, changed = finish(
        one.create, succeeded(prepared(None, "end_turn")), MADE[NAME].text
    )
    assert (outcome.goes_to, changed) == ("accepted", "nothing")
    assert asked(one) == [first_message(MADE[NAME].text)]


def test_a_file_that_is_too_long_goes_out_without_its_log(model, full):
    one = model(full(MADE[LONG].reading))
    outcome, changed = finish(
        one.create, errored("invalid_request_error", TOO_LONG),
        MADE[LONG].text,
    )
    assert (outcome.goes_to, changed) == (
        "accepted", "only the page with the invoice",
    )
    assert "<example>" in one.requests[0]["system"]
    (message,) = asked(one)
    assert "AP-2026-5041" in message
    assert "PALLET" not in message


@pytest.mark.parametrize(
    "result",
    [
        {"type": "expired"},
        {"type": "canceled"},
        errored("api_error", "Internal server error"),
    ],
)
def test_a_request_that_did_not_run_goes_out_unchanged(result, model, right):
    one = model(right)
    outcome, changed = finish(one.create, result, MADE[NAME].text)
    assert (outcome.goes_to, changed) == ("accepted", "nothing")
    assert asked(one) == [first_message(MADE[NAME].text)]


@pytest.mark.parametrize(
    ("result", "text", "reason"),
    [
        (errored("invalid_request_error", "bad tool"), "INVOICE", "bad tool"),
        (errored("invalid_request_error", TOO_LONG), "INVOICE", "too long"),
        (
            errored("invalid_request_error", TOO_LONG),
            f"a log{PAGE_BREAK}a log", "too long",
        ),
    ],
)
def test_what_would_fail_again_goes_to_a_person(result, text, reason, model):
    one = model()
    outcome, changed = finish(one.create, result, text)
    assert (outcome.goes_to, changed) == ("person", "")
    assert reason in outcome.reason
    assert one.requests == []


def test_only_the_pages_with_an_invoice_stay():
    pages = ["CREDIT NOTE No. 1\n", "a log\n", "RECHNUNG Nr. 2\n"]
    assert invoice_pages(PAGE_BREAK.join(pages)) == (
        "CREDIT NOTE No. 1\n\nRECHNUNG Nr. 2\n"
    )

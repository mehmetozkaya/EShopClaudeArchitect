"""Step 2: the loop for any text, with prepared answers."""

import pytest

from eshopclaude.lab3_invoice_pipeline.compare import readings, sample
from eshopclaude.lab3_invoice_pipeline.lab_tool import lab_request
from eshopclaude.lab3_invoice_pipeline.pipeline import answer_with, read_text
from eshopclaude.s11_structured_output.extraction import first_message
from eshopclaude.scripted_model import ScriptedModel

NAME = "alder-0452"
TEXT = sample()[NAME]
ERROR = (
    "order_number: 7752 is not a number of our shop: ours are PO- and four "
    "digits"
)


@pytest.fixture
def right(full):
    return full(readings()[NAME])


@pytest.fixture
def wrong(right):
    return {**right, "order_number": "7752"}


@pytest.fixture
def model(prepared):
    def build(*answers):
        return ScriptedModel([
            prepared(*one) if isinstance(one, tuple) else prepared(one)
            for one in answers
        ])
    return build


def test_a_right_record_needs_one_request(model, right):
    one = model(right)
    outcome = read_text(one.create, TEXT)
    assert (outcome.goes_to, outcome.retries) == ("accepted", 0)
    assert one.requests == [lab_request(first_message(TEXT))]


def test_a_retry_takes_the_document_the_record_and_the_error(
    model, right, wrong
):
    one = model(wrong, right)
    outcome = read_text(one.create, TEXT)
    assert (outcome.goes_to, outcome.solved) == ("accepted", ["order_number"])
    message = one.requests[1]["messages"][0]["content"]
    for part in (TEXT.strip(), '"order_number": "7752"', f"- {ERROR}"):
        assert part in message


def test_the_loop_starts_with_an_answer_that_is_there(model, right, wrong):
    one = model(right)
    outcome = read_text(one.create, TEXT, answer=answer_with(wrong))
    assert (outcome.goes_to, outcome.retries) == ("accepted", 1)
    assert outcome.attempts[0].errors == [ERROR]
    assert f"- {ERROR}" in one.requests[0]["messages"][0]["content"]


def test_a_right_answer_that_is_there_needs_no_request(model, right):
    one = model()
    outcome = read_text(one.create, TEXT, answer=answer_with(right))
    assert outcome.goes_to == "accepted"
    assert one.requests == []


def test_a_mistake_of_the_document_goes_to_a_person(model, full):
    record = full(readings()["harbor-2290"])
    one = model(record, record, record)
    outcome = read_text(one.create, sample()["harbor-2290"])
    assert (outcome.goes_to, outcome.reason) == (
        "person", "a retry changed nothing",
    )
    assert len(one.requests) == 2


def test_two_retries_are_the_limit(model, right):
    wrong = [{**right, "order_number": str(n)} for n in (1, 2, 3, 4)]
    one = model(*wrong)
    outcome = read_text(one.create, TEXT)
    assert outcome.reason == "still wrong after 2 retries"
    assert len(one.requests) == 3
    start = answer_with(wrong[0])
    one = model(*wrong[1:])
    assert read_text(one.create, TEXT, answer=start).retries == 2


@pytest.mark.parametrize(
    ("name", "reason"),
    [
        ("alder-0466", "currency is null, and accounting needs it"),
        ("nordlicht-3381", "supplier_number is null, and accounting needs it"),
        ("alder-m0460", "document_kind is other: payment reminder"),
    ],
)
def test_a_value_that_is_not_there_is_not_tried_again(
    name, reason, model, full
):
    one = model(full(readings()[name]))
    outcome = read_text(one.create, sample()[name])
    assert (outcome.goes_to, outcome.reason) == ("person", reason)
    assert len(one.requests) == 1


def test_an_answer_in_text_gets_the_same_request_again(model, right):
    one = model((None, "end_turn"), right)
    outcome = read_text(one.create, TEXT)
    assert (outcome.goes_to, outcome.retries) == ("accepted", 1)
    assert one.requests[0] == one.requests[1]


@pytest.mark.parametrize("stop_reason", ["max_tokens", "refusal"])
def test_a_cut_off_answer_goes_to_a_person(stop_reason, model, right):
    one = model((right, stop_reason))
    outcome = read_text(one.create, TEXT)
    assert outcome.goes_to == "person"
    assert stop_reason in outcome.reason


def test_the_examples_go_along_with_every_request(model, right, wrong):
    one = model(wrong, right)
    read_text(one.create, TEXT, examples=True)
    assert all("<example>" in each["system"] for each in one.requests)

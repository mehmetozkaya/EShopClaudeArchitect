"""Tests of the retry loop, with prepared answers.

They prove both ways: an error that a retry can fix goes back to the
model, and a value that the document does not hold goes to a person.
"""

import copy
import json

import pytest

from eshopclaude.s11_structured_output import retry_demo, retry_loop
from eshopclaude.s11_structured_output.extraction import (
    HERE,
    INVOICE_DIR,
    first_message,
    load_document,
)
from eshopclaude.s11_structured_output.retry_demo import (
    prepared_records,
    scripted,
)
from eshopclaude.s11_structured_output.retry_loop import read_document


def sent(model):
    """The text of the user message of every request."""
    return [one["messages"][0]["content"] for one in model.requests]


def run(name, records=None, **changes):
    """One document through the loop, and the model that answered."""
    model = scripted(records or prepared_records()[name])
    model.responses[-1].update(changes)
    return read_document(model.create, name), model


# A retry can help


def test_a_date_that_was_read_wrong_is_solved_in_one_retry():
    outcome, model = run("alder-0417")
    assert (outcome.goes_to, outcome.retries) == ("accepted", 1)
    assert outcome.attempts[-1].record["due_date"] == "2026-12-04"
    assert outcome.attempts[0].errors == [
        "due_date: 2026-04-12 is before the invoice_date 2026-11-20"
    ]
    assert outcome.solved == ["due_date"]
    assert len(model.requests) == 2


def test_the_retry_holds_the_document_the_failed_record_and_the_errors():
    outcome, model = run("alder-0417")
    first, second = sent(model)
    assert first == first_message(load_document("alder-0417"))
    assert load_document("alder-0417").strip() in second
    failed = second.split("<failed_extraction>\n")[1]
    failed = failed.split("\n</failed_extraction>")[0]
    assert json.loads(failed) == outcome.attempts[0].record
    listed = second.split("<validation_errors>\n")[1]
    listed = listed.split("\n</validation_errors>")[0]
    assert listed == "- " + outcome.attempts[0].errors[0]


def test_every_request_is_complete_in_itself():
    _, model = run("alder-0417")
    for one in model.requests:
        assert len(one["messages"]) == 1
    first, second = model.requests
    assert {k: v for k, v in first.items() if k != "messages"} == {
        k: v for k, v in second.items() if k != "messages"
    }


def test_a_line_that_was_left_out_is_solved_too():
    outcome, _ = run("harbor-2260")
    assert (outcome.goes_to, outcome.retries) == ("accepted", 1)
    assert outcome.attempts[-1].record["lines"][-1]["amount"] == -138.0


# A retry cannot help


def test_a_value_that_is_not_in_the_document_is_not_tried_again():
    assert "S-" not in load_document("harbor-2231")
    outcome, model = run("harbor-2231")
    assert (outcome.goes_to, outcome.retries) == ("person", 0)
    assert outcome.reason == (
        "supplier_number is null, and accounting needs it"
    )
    assert len(model.requests) == 1


def test_a_missing_value_that_nobody_needs_stops_nothing():
    (record,) = prepared_records()["harbor-2231"]
    record["supplier_number"] = "S-1050"
    assert record["due_date"] is None
    outcome, _ = run("harbor-2231", [record])
    assert outcome.goes_to == "accepted"


def test_a_document_that_contradicts_itself_goes_to_a_person():
    outcome, model = run("lotus-1203")
    assert (outcome.goes_to, len(model.requests)) == ("person", 1)
    assert outcome.reason.startswith("the document contradicts itself: The")


def test_a_document_that_we_do_not_pay_goes_to_a_person():
    outcome, _ = run("lotus-1188")
    assert outcome.goes_to == "person"
    assert outcome.reason == "document_kind is other: proforma invoice"


# The loop ends


def wrong(due):
    record = copy.deepcopy(prepared_records()["alder-0417"][0])
    return {**record, "due_date": due}


def test_the_same_error_two_times_ends_the_loop():
    records = [wrong("2026-04-12"), wrong("2026-04-12"), wrong("2026-12-04")]
    outcome, model = run("alder-0417", records)
    assert outcome.reason == "a retry changed nothing"
    assert (outcome.goes_to, len(model.requests)) == ("person", 2)
    assert outcome.solved == []


def test_two_retries_are_the_limit():
    days = ["2026-04-12", "2026-04-13", "2026-04-14", "2026-12-04"]
    outcome, model = run("alder-0417", [wrong(one) for one in days])
    assert retry_loop.MAX_RETRIES == 2
    assert outcome.reason == "still wrong after 2 retries"
    assert (outcome.goes_to, len(model.requests)) == ("person", 3)
    # three different days, and the field was wrong every time
    assert outcome.solved == []


def test_the_last_retry_can_still_solve_the_error():
    days = ["2026-04-12", "2026-04-13", "2026-12-04"]
    outcome, _ = run("alder-0417", [wrong(one) for one in days])
    assert (outcome.goes_to, outcome.retries) == ("accepted", 2)


@pytest.mark.parametrize("reason", ["max_tokens", "refusal"])
def test_a_cut_or_refused_answer_goes_to_a_person_at_once(reason):
    model = scripted([wrong("2026-12-04")] * 2)
    model.responses[0]["stop_reason"] = reason
    outcome = read_document(model.create, "alder-0417")
    assert (outcome.goes_to, outcome.retries) == ("person", 0)
    assert outcome.reason == f"The stop reason is {reason}."
    assert outcome.solved == [] and len(model.requests) == 1


@pytest.mark.parametrize("reason", ["end_turn", "schema_enforcement_failed"])
def test_without_a_record_the_same_request_goes_out_again(reason):
    model = scripted([wrong("2026-12-04")] * 2)
    model.responses[0]["stop_reason"] = reason
    outcome = read_document(model.create, "alder-0417")
    assert (outcome.goes_to, outcome.retries) == ("accepted", 1)
    first, second = model.requests
    assert first == second


def test_the_limit_counts_an_answer_without_a_record_too():
    model = scripted([wrong("2026-12-04")] * 4)
    for one in model.responses[:3]:
        one["stop_reason"] = "end_turn"
    outcome = read_document(model.create, "alder-0417")
    assert outcome.reason == "still wrong after 2 retries"
    assert (outcome.goes_to, len(model.requests)) == ("person", 3)


def test_without_a_last_record_nothing_is_solved():
    model = scripted([wrong("2026-04-12")] * 3)
    for one in model.responses[1:]:
        one["stop_reason"] = "end_turn"
    outcome = read_document(model.create, "alder-0417")
    assert (outcome.goes_to, outcome.retries) == ("person", 2)
    assert outcome.solved == []


def test_after_an_answer_without_a_record_the_errors_stay_in_the_request():
    model = scripted([wrong(f"2026-{m}") for m in ("04-12", "12-04", "12-04")])
    model.responses[1]["stop_reason"] = "end_turn"
    outcome = read_document(model.create, "alder-0417")
    assert (outcome.goes_to, outcome.retries) == ("accepted", 2)
    _, second, third = sent(model)
    assert second == third and "2026-04-12 is before" in third


# The demo


def test_the_demo_prints_what_the_readme_shows(capsys):
    retry_demo.main()
    printed = capsys.readouterr().out.rstrip("\n")
    assert printed in (HERE / "README.md").read_text(encoding="utf-8")


def test_the_last_prepared_record_says_what_its_document_says():
    for name, records in prepared_records().items():
        document, record = load_document(name), records[-1]
        assert record["invoice_number"] in document
        assert f"{record['stated_total']:,.2f}" in document
        for line in record["lines"]:
            assert f"{line['amount']:,.2f}" in document


def test_every_document_of_the_folder_has_prepared_answers():
    names = {path.stem for path in INVOICE_DIR.glob("*.txt")}
    assert set(prepared_records()) == names

"""Tests of the batch: its plan, the match, and what goes out again.

The results are prepared, in the shape of the API. No batch is sent.
"""

import copy
import json
import random
from datetime import datetime, timedelta

import pytest

from eshopclaude.s11_structured_output import batch_demo, batch_plan
from eshopclaude.s11_structured_output.batch_plan import (
    Step,
    batch_requests,
    documents_to_send_again,
    fits_into_a_batch,
    hours_to_wait,
    latest_submission,
    match,
    next_step,
    split_document,
    submission_hours,
)
from eshopclaude.s11_structured_output.checked_tool import checked_request
from eshopclaude.s11_structured_output.extraction import (
    HERE,
    first_message,
    load_document,
)

TWO_PAGES = "INVOICE 1\fINVOICE 2\f"


@pytest.fixture
def documents():
    return batch_demo.documents_of_the_batch()


@pytest.fixture
def results():
    return batch_demo.prepared_results()


# The plan


def test_the_example_of_the_exam_guide():
    # 30 hours promised, up to 24 hours of processing: 4-hour windows
    assert hours_to_wait(30) == 4
    assert submission_hours(30) == [0, 4, 8, 12, 16, 20]


def test_every_document_of_a_day_keeps_the_promise():
    for promise in (27, 30, 36, 48, 72):
        day = datetime(2026, 12, 1)
        times = [
            day + timedelta(days=d, hours=hour)
            for d in range(4) for hour in submission_hours(promise)
        ]
        for minute in range(0, 24 * 60, 7):
            arrived = day + timedelta(minutes=minute)
            goes_out = next(one for one in times if one >= arrived)
            done = goes_out + timedelta(hours=batch_plan.PROCESSING_HOURS)
            assert done - arrived <= timedelta(hours=promise)
            assert goes_out <= latest_submission(arrived, promise)


@pytest.mark.parametrize("promise", [2, 24, 26])
def test_a_short_promise_needs_the_synchronous_api(promise):
    with pytest.raises(ValueError, match="synchronous"):
        hours_to_wait(promise)


@pytest.mark.parametrize(
    ("left", "fits"),
    [(2, False), (25.9, False), (26, True), (48, True), (None, True)],
)
def test_a_second_batch_needs_its_24_hours_too(left, fits):
    assert fits_into_a_batch(left) is fits


# The requests


def test_each_document_gets_one_complete_request(documents):
    requests = batch_requests(documents)
    assert [one["custom_id"] for one in requests] == list(documents)
    for one in requests:
        text = documents[one["custom_id"]]
        assert set(one) == {"custom_id", "params"}
        assert one["params"] == checked_request(
            first_message(text), "auto_strict"
        )
        assert "stream" not in one["params"]


@pytest.mark.parametrize("name", ["HD/2026/2231", "alder 0417", "", "a" * 65])
def test_a_name_that_the_api_refuses_is_found_before_the_batch(name):
    with pytest.raises(ValueError, match="custom_id"):
        batch_requests({name: "INVOICE 1"})


def test_the_longest_name_of_a_part_is_still_a_custom_id(documents):
    name = batch_demo.ARCHIVE
    parts = split_document(name, documents[name])
    assert len(batch_requests(parts)) == 1500


# The match


def test_the_results_come_in_another_order(documents, results):
    assert [one["custom_id"] for one in results] != list(documents)


def test_every_result_finds_its_request_in_any_order(documents, results):
    requests = batch_requests(documents)
    right = {one["custom_id"]: one["result"] for one in results}
    for seed in range(20):
        mixed = results[:]
        random.Random(seed).shuffle(mixed)
        matched = match(requests, mixed)
        assert list(matched) == list(documents)
        assert matched == right


def test_a_matched_record_is_the_one_of_its_document(documents, results):
    matched = match(batch_requests(documents), results)
    for name, result in matched.items():
        if result["type"] == "succeeded":
            (call,) = result["message"]["content"]
            assert call["input"]["invoice_number"] in documents[name]


def test_results_of_another_batch_are_refused(documents, results):
    requests = batch_requests(documents)
    other = [{**results[0], "custom_id": "alder-0001"}, *results[1:]]
    for wrong in (results[1:], other, [*results, results[0]]):
        with pytest.raises(ValueError, match="do not belong"):
            match(requests, wrong)


# The next step


def message(record=None, stop_reason="tool_use"):
    """A result with an answer: one record, or none."""
    result = copy.deepcopy(batch_demo.prepared_results()[3]["result"])
    result["message"]["stop_reason"] = stop_reason
    if record is None:
        result["message"]["content"] = [{"type": "text", "text": "No."}]
    else:
        result["message"]["content"][0]["input"].update(record)
    return result


def failed(kind, text="x"):
    """A result with an error of the API."""
    inner = {"type": kind, "message": text}
    return {"type": "errored", "error": {"type": "error", "error": inner}}


@pytest.mark.parametrize(
    ("result", "document", "action"),
    [
        (message({}), "INVOICE 1", "accept"),
        (message({"supplier_number": None}), "INVOICE 1", "person"),
        (message({"stated_total": 1.0}), "INVOICE 1", "retry"),
        (message(stop_reason="end_turn"), "INVOICE 1", "again"),
        (message({}, "schema_enforcement_failed"), "INVOICE 1", "again"),
        (message(stop_reason="refusal"), "INVOICE 1", "person"),
        (message({}, "max_tokens"), TWO_PAGES, "split"),
        (message({}, "max_tokens"), "INVOICE 1", "person"),
        ({"type": "expired"}, "INVOICE 1", "again"),
        ({"type": "canceled"}, "INVOICE 1", "again"),
        (failed("api_error"), "INVOICE 1", "again"),
        (failed("overloaded_error"), "INVOICE 1", "again"),
        (failed("invalid_request_error"), TWO_PAGES, "person"),
        (
            failed("invalid_request_error", "prompt is too long: 9 > 8"),
            TWO_PAGES,
            "split",
        ),
        (
            failed("invalid_request_error", "prompt is too long: 9 > 8"),
            "INVOICE 1",
            "person",
        ),
    ],
)
def test_each_result_has_its_next_step(result, document, action):
    assert next_step(result, document).action == action


def test_a_real_answer_can_also_hold_thinking():
    result = message({})
    thinking = {"type": "thinking", "thinking": "", "signature": "x"}
    result["message"]["content"].insert(0, thinking)
    assert next_step(result, "INVOICE 1").action == "accept"


def test_succeeded_does_not_mean_right(documents, results):
    matched = match(batch_requests(documents), results)
    assert matched["harbor-2260"]["type"] == "succeeded"
    step = next_step(matched["harbor-2260"], documents["harbor-2260"])
    assert step.action == "retry"
    assert step.reason.startswith("stated_total: the lines add up to 2760.00")


# What goes out again


def test_only_the_failed_documents_go_out_again(documents, results):
    steps = {
        name: next_step(result, documents[name])
        for name, result in match(batch_requests(documents), results).items()
    }
    left = dict.fromkeys(documents, 2) | {batch_demo.ARCHIVE: None}
    ways = documents_to_send_again(documents, steps, left)
    # it expired, so its 24 hours are over: another batch would be late
    assert ways["now"] == {"lotus-1203": load_document("lotus-1203")}
    assert len(ways["batch"]) == 1500
    assert all(one.startswith("harbor-2026-archive_") for one in ways["batch"])


def test_a_young_document_waits_for_the_next_batch():
    texts = {"young": "INVOICE 1", "old": "INVOICE 2", "long": TWO_PAGES}
    again, split = Step("again"), Step("split")
    steps = {"young": again, "old": again, "long": split}
    left = {"young": 26, "old": 25, "long": 3}
    assert documents_to_send_again(texts, steps, left) == {
        "now": {
            "old": "INVOICE 2",
            "long_0001": "INVOICE 1", "long_0002": "INVOICE 2",
        },
        "batch": {"young": "INVOICE 1"},
    }


def test_a_part_is_one_page_and_nothing_is_lost():
    parts = split_document("file", TWO_PAGES)
    assert parts == {"file_0001": "INVOICE 1", "file_0002": "INVOICE 2"}


def test_accepted_records_never_go_out_again():
    steps = {
        "a": Step("accept"), "b": Step("person"), "c": Step("retry"),
        "d": Step("again"),
    }
    texts = {name: name.upper() for name in steps}
    ways = documents_to_send_again(texts, steps, dict.fromkeys(texts, 2))
    assert ways == {"now": {"d": "D"}, "batch": {}}


# The demo


def test_the_prepared_results_have_the_shape_of_the_api(results):
    for one in results:
        assert list(one) == ["custom_id", "result"]
    types = [one["result"]["type"] for one in results]
    assert sorted(types) == ["errored", "expired"] + ["succeeded"] * 4


def test_the_demo_prints_what_the_readme_shows(capsys):
    batch_demo.main()
    printed = capsys.readouterr().out.rstrip("\n")
    assert printed in (HERE / "README.md").read_text(encoding="utf-8")


def test_the_demo_does_not_change_the_prepared_file(results):
    batch_demo.main()
    assert json.dumps(batch_demo.prepared_results()) == json.dumps(results)

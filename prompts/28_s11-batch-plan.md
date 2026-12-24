# Prompt 28: the batch plan (tag `s11-batch-plan`)

This prompt builds the third step of the example of Section 11, for task statement 4.5 of the exam guide: batch processing. It starts from the tag `s11-validation-retry`, and it changes no code of that tag.

The case: the shop reads its supplier invoices with the Message Batches API, because it costs half the price. The example shows three things:

1. **The plan starts from the promise.** With a promise of 30 hours and up to 24 hours of processing, a batch goes out every 4 hours.
2. **Every result finds its document by the `custom_id`,** whatever the order of the results.
3. **Only the failed documents go out again:** one now, to the synchronous API, because another batch would be late, and one in the next batch, split, because it was too long.

**How it is proved.** The tests need no API key and no network. The results of the batch are prepared, in the shape of the API. No batch is sent.

## Rules

1. Work only in this folder, the root of the repository, on the branch `main`. Change no file in `prompts/`, but the one row that this prompt names. Every tag stays where it is, and so do the kept runs in `live/`, `scripted/` and `labs/`.
2. Create exactly the files of this prompt. **Copy every block "exact content" as it is.** These files were tested before this prompt was written, on Python 3.11, 3.13 and 3.14, on Linux.
3. Some steps change a few lines of a file that is there already. The old text stands there one time. If it does not, stop and tell me.
4. The Python command is `python`. When a command fails, stop and tell me the error. If `pytest` ends with a `PermissionError` of the Windows temp folder after the tests passed, run the same command again with `--basetemp` and a scratch folder outside the repository, and tell me.
5. If a test fails, do not weaken it and do not change a block. Stop, and tell me the name of the test and its error.
6. Do not push.

## Step 1: check the starting point

Run `git branch --show-current` (`main`), `git status --short`, `git describe --tags` (`s11-validation-retry`) and `python -m pytest -q` (`967 passed`). The only new file is my prompt file `prompts/28_s11-batch-plan.md`.

## Step 2: the plan, the results and the demo

### `src/eshopclaude/s11_structured_output/batch_plan.py` (exact content)

```python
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
```

### `src/eshopclaude/s11_structured_output/prepared_batch_results.jsonl` (exact content)

```json
{"custom_id": "lotus-1188", "result": {"type": "succeeded", "message": {"id": "msg_prepared_1", "type": "message", "role": "assistant", "model": "a-prepared-model", "content": [{"type": "tool_use", "id": "toolu_prepared_1", "name": "extract_invoice", "input": {"document_kind": "other", "document_kind_detail": "proforma invoice", "supplier_name": "Lotus Port Electronics Ltd", "supplier_number": null, "invoice_number": "LP-PF-1188", "order_number": "PO-7731", "invoice_date": "2026-11-27", "due_date": null, "currency": "USD", "lines": [{"description": "LP-D10, docking station", "quantity": 500, "quantity_words": null, "unit_price": 33.5, "amount": 16750.0}, {"description": "Sea freight to Rotterdam", "quantity": 1, "quantity_words": null, "unit_price": 640.0, "amount": 640.0}], "stated_total": 17390.0, "calculated_total": 17390.0, "conflict_detected": false, "conflict_note": null}}], "stop_reason": "tool_use", "stop_sequence": null, "usage": {"input_tokens": 1500, "output_tokens": 300}}}}
{"custom_id": "harbor-2026-archive", "result": {"type": "errored", "error": {"type": "error", "error": {"type": "invalid_request_error", "message": "prompt is too long"}, "request_id": "req_prepared"}}}
{"custom_id": "harbor-2260", "result": {"type": "succeeded", "message": {"id": "msg_prepared_2", "type": "message", "role": "assistant", "model": "a-prepared-model", "content": [{"type": "tool_use", "id": "toolu_prepared_2", "name": "extract_invoice", "input": {"document_kind": "invoice", "document_kind_detail": null, "supplier_name": "Harbor Dock Supply B.V.", "supplier_number": "S-1050", "invoice_number": "HD/2026/2260", "order_number": "PO-7740", "invoice_date": "2026-12-02", "due_date": "2026-12-16", "currency": "USD", "lines": [{"description": "HD-11 Pro, USB-C docking station", "quantity": 60, "quantity_words": null, "unit_price": 46.0, "amount": 2760.0}], "stated_total": 2622.0, "calculated_total": 2760.0, "conflict_detected": false, "conflict_note": null}}], "stop_reason": "tool_use", "stop_sequence": null, "usage": {"input_tokens": 1500, "output_tokens": 300}}}}
{"custom_id": "alder-0417", "result": {"type": "succeeded", "message": {"id": "msg_prepared_3", "type": "message", "role": "assistant", "model": "a-prepared-model", "content": [{"type": "tool_use", "id": "toolu_prepared_3", "name": "extract_invoice", "input": {"document_kind": "invoice", "document_kind_detail": null, "supplier_name": "Alder Peripherals GmbH", "supplier_number": "S-1043", "invoice_number": "AP-2026-0417", "order_number": "PO-7714", "invoice_date": "2026-11-20", "due_date": "2026-12-04", "currency": "USD", "lines": [{"description": "AP-Dock 8, USB-C docking station", "quantity": 200, "quantity_words": null, "unit_price": 41.0, "amount": 8200.0}, {"description": "Power cable, EU, 1.5 m", "quantity": 200, "quantity_words": null, "unit_price": 1.1, "amount": 220.0}], "stated_total": 8420.0, "calculated_total": 8420.0, "conflict_detected": false, "conflict_note": null}}], "stop_reason": "tool_use", "stop_sequence": null, "usage": {"input_tokens": 1500, "output_tokens": 300}}}}
{"custom_id": "lotus-1203", "result": {"type": "expired"}}
{"custom_id": "harbor-2231", "result": {"type": "succeeded", "message": {"id": "msg_prepared_4", "type": "message", "role": "assistant", "model": "a-prepared-model", "content": [{"type": "tool_use", "id": "toolu_prepared_4", "name": "extract_invoice", "input": {"document_kind": "invoice", "document_kind_detail": null, "supplier_name": "Harbor Dock Supply B.V.", "supplier_number": null, "invoice_number": "HD/2026/2231", "order_number": "PO-7729", "invoice_date": "2026-11-25", "due_date": null, "currency": "USD", "lines": [{"description": "Docking station HD-11 Pro", "quantity": 40, "quantity_words": null, "unit_price": 46.0, "amount": 1840.0}, {"description": "Patch cables", "quantity": null, "quantity_words": "about two dozen", "unit_price": null, "amount": 48.0}], "stated_total": 1888.0, "calculated_total": 1888.0, "conflict_detected": false, "conflict_note": null}}], "stop_reason": "tool_use", "stop_sequence": null, "usage": {"input_tokens": 1500, "output_tokens": 300}}}}
```

### `src/eshopclaude/s11_structured_output/batch_demo.py` (exact content)

```python
"""One batch of six documents, from its plan to the next batch.

Start it with: python -m eshopclaude.s11_structured_output.batch_demo
No batch is sent. prepared_batch_results.jsonl holds results in the
shape of the API, and we wrote them ourselves. The plan, the match and
the choice of the next step are real, and no key is needed.
"""

import json
from typing import Any

from eshopclaude.s11_structured_output.batch_plan import (
    PAGE_BREAK,
    PROCESSING_HOURS,
    SPARE_HOURS,
    batch_requests,
    documents_to_send_again,
    hours_to_wait,
    match,
    next_step,
    submission_hours,
)
from eshopclaude.s11_structured_output.extraction import HERE, load_document

PROMISE_HOURS = 30
ARCHIVE = "harbor-2026-archive"
WORDS = {
    "accept": "accepted",
    "person": "to a person",
    "retry": "to the retry loop",
    "again": "send again, unchanged",
    "split": "send again, split",
}


def archive(pages: int = 1500) -> str:
    """A stand-in for one file that holds all invoices of a year."""
    return PAGE_BREAK.join(
        f"HARBOR DOCK SUPPLY B.V.\nINVOICE HD/2026/{n:04d}\n"
        for n in range(1, pages + 1)
    )


def documents_of_the_batch() -> dict[str, str]:
    """The five documents of the folder, and the archive."""
    names = (
        "alder-0417", "harbor-2231", "harbor-2260", "lotus-1188", "lotus-1203",
    )
    return {name: load_document(name) for name in names} | {ARCHIVE: archive()}


def prepared_results() -> list[dict[str, Any]]:
    """The results, one JSON object in each line of the file."""
    path = HERE / "prepared_batch_results.jsonl"
    lines = path.read_text(encoding="utf-8").splitlines()
    return [json.loads(line) for line in lines]


def main() -> None:
    """Print the plan, the results and the next batch."""
    wait = hours_to_wait(PROMISE_HOURS)
    times = ", ".join(f"{h:02d}:00" for h in submission_hours(PROMISE_HOURS))
    print("The results are prepared. The plan and the match are real.")
    print()
    print(f"The promise: a record {PROMISE_HOURS} hours after its document")
    print(f"  a batch every {wait} hours: {times}")
    print(
        f"  the worst case: {wait} + {PROCESSING_HOURS} = "
        f"{wait + PROCESSING_HOURS} hours, and {SPARE_HOURS} to spare"
    )
    documents = documents_of_the_batch()
    requests = batch_requests(documents)
    results = prepared_results()
    steps = {
        name: next_step(result, documents[name])
        for name, result in match(requests, results).items()
    }
    kinds = {one["custom_id"]: one["result"]["type"] for one in results}
    print()
    print(f"{'custom_id':<21}{'result':<11}what happens next")
    for name, step in steps.items():
        print(f"{name:<21}{kinds[name]:<11}{WORDS[step.action]}")
        if step.reason:
            print(f"{'':<32}  {step.reason}")
    # one request expired, so this batch took its whole 24 hours
    left = PROMISE_HOURS - wait - PROCESSING_HOURS
    hours_left = dict.fromkeys(documents, left) | {ARCHIVE: None}
    ways = documents_to_send_again(documents, steps, hours_left)
    parts = list(ways["batch"])
    print()
    print("Only the failed documents go out again")
    print(f"  now, to the synchronous API: {', '.join(ways['now'])}")
    print(f"    {left} hours can be left of its promise: too few for a batch")
    print(f"  in the next batch: {parts[0]} to {parts[-1]}")
    print(f"    {len(parts)} requests, and nobody waits for an archive")


if __name__ == "__main__":
    main()
```

## Step 3: the tests

### `tests/s11_structured_output/test_batch_plan.py` (exact content)

```python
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
```

## Step 4: the README files

1. In `src/eshopclaude/s11_structured_output/README.md`, right after this text, which stands there one time:

```text
| `retry_demo.py`, `prepared_answers.json` | Five documents through the loop, with prepared answers |
```

add:

```text
| `batch_plan.py` | The plan of a batch, its requests, the match by `custom_id`, and what goes out again |
| `batch_demo.py`, `prepared_batch_results.jsonl` | One batch of six documents, with prepared results in the shape of the API |
```

2. In `src/eshopclaude/s11_structured_output/README.md`, directly before this text, which stands there one time:

````text
## The fields
````

put:

````text
The last step is the batch plan:

```text
git checkout s11-batch-plan
python -m pip install -e ".[dev]"
python -m pytest tests/s11_structured_output -q
python -m eshopclaude.s11_structured_output.batch_demo
```

````

3. In `src/eshopclaude/s11_structured_output/README.md`, in the place of this text, which stands there one time:

````text
- **`solved` names the fields that a retry corrected.** A field that was wrong three times, each time with another value, is not solved.


## What this example does not do
````

write:

````text
- **`solved` names the fields that a retry corrected.** A field that was wrong three times, each time with another value, is not solved.

## One batch, and what goes out again

The Message Batches API costs half the price, and a batch can take up to 24 hours. `batch_demo` plans the batches for a promise of 30 hours, and it reads the results of one batch. We wrote these results ourselves, in the shape of the API.

```text
The results are prepared. The plan and the match are real.

The promise: a record 30 hours after its document
  a batch every 4 hours: 00:00, 04:00, 08:00, 12:00, 16:00, 20:00
  the worst case: 4 + 24 = 28 hours, and 2 to spare

custom_id            result     what happens next
alder-0417           succeeded  accepted
harbor-2231          succeeded  to a person
                                  supplier_number is null, and accounting needs it
harbor-2260          succeeded  to the retry loop
                                  stated_total: the lines add up to 2760.00, and stated_total is 2622.00
lotus-1188           succeeded  to a person
                                  document_kind is other: proforma invoice
lotus-1203           expired    send again, unchanged
                                  it was not processed
harbor-2026-archive  errored    send again, split
                                  prompt is too long

Only the failed documents go out again
  now, to the synchronous API: lotus-1203
    2 hours can be left of its promise: too few for a batch
  in the next batch: harbor-2026-archive_0001 to harbor-2026-archive_1500
    1500 requests, and nobody waits for an archive
```

- **The plan starts from the promise.** 30 hours minus 24 hours of processing leaves 6. We keep 2 to spare, so a batch goes out every 4 hours. The windows of 4 hours are the example of the exam guide. The 2 hours to spare are our reading of it.
- **The `custom_id` is our own name of the document,** and not the invoice number. The model has not read this number yet when the request goes out. And the API accepts only letters, digits, `-` and `_` in a `custom_id`, 64 at most: `HD/2026/2231` would be refused.
- **The order of the results says nothing.** `match` puts each result to its request by the `custom_id`, and it stops when the results do not belong to the requests.
- **`succeeded` says that an answer came, and not that the record is right.** So every record goes through the same validation as before. The record of `harbor-2260` goes to the retry loop: its next request is the retry message of `retry_loop.py`.
- **Only the failed documents go out again.** `lotus-1203` goes out as it was, because nothing was wrong with it. The archive was too long, so it is split at its page breaks. This fits our archive, where every invoice has one page. An invoice with two pages would lose its total: split such a file where an invoice ends.
- **A second batch can take 24 hours again.** `lotus-1203` expired, so its 24 hours are over, and it can have waited 4 hours before. Then 2 of the 30 hours are left. It goes to the synchronous API now, at the full price. Nobody waits for the archive, so its parts go into the next batch.

The archive of 1,500 invoices is not in this repository: the demo makes a stand-in for it with the same number of pages. The API refused no real file here.

## What this example does not do
````

The old text has two empty lines before the heading, and the new text has one.

4. In `src/eshopclaude/s11_structured_output/README.md`, directly before this text, which stands there one time:

```text
- Three documents are no measurement. Before many documents go out, a team tries the prompt and the schema on a sample with known answers.
```

put:

```text
- **No batch is sent.** The page [Batch processing](https://platform.claude.com/docs/en/build-with-claude/batch-processing) shows the calls: create the batch, ask for its `processing_status` until it is `ended`, and then read the results.
```

5. In `README.md`, in the place of this text, which stands there one time:

```text
967 passed
```

write:

```text
1010 passed
```

6. In `README.md`, right after this text, which stands there one time:

```text
| `s11-validation-retry` | Section 11: the validation of a record with Pydantic, and a retry loop that knows when a retry cannot help |
```

add:

```text
| `s11-batch-plan` | Section 11: the plan of a batch, the match of its results by `custom_id`, and the documents that go out again |
```

7. In `README.md`, in the place of this text, which stands there one time:

```text
| `src/eshopclaude/s11_structured_output/` | Section 11: data from supplier invoices: the extraction tool with its schema, and the validation with its retry loop. Its own README says how to run it |
```

write:

```text
| `src/eshopclaude/s11_structured_output/` | Section 11: data from supplier invoices: the extraction tool with its schema, the validation with its retry loop, and the batch plan. Its own README says how to run it |
```

8. In `prompts/README.md`, right after this text, which stands there one time:

```text
| `27_s11-validation-retry.md` | `s11-validation-retry` | Section 11: three more fields for the checks, the validation with Pydantic, and the retry loop with prepared answers, with their tests |
```

add:

```text
| `28_s11-batch-plan.md` | `s11-batch-plan` | Section 11: the plan of a batch, its requests, the match by `custom_id`, and what goes out again, with their tests |
```

## Step 5: build and test

```text
python -m compileall -q src
python -m pytest tests/s11_structured_output -q
python -m pytest -q
python -m eshopclaude.s11_structured_output.batch_demo
```

The second command ends with `152 passed`, and the third one with `1010 passed`: run it as **one command** over the whole suite. The last command prints the plan, six results with their next step, and what goes out again on which way, the same as in the README of the example.

## Step 6: keep the output, commit and tag

Create `test-runs/s11-batch-plan.txt` with: the date and time, the output of `python --version`, and the four commands of step 5, each with its exit code and its full output. Keep only the runs that passed, and write no path of this computer: write `"<scratch folder>"` after `--basetemp`.

```text
git add -A
git status --short
git commit -m "s11-batch-plan: the plan of a batch from a promised time, the match of its results by custom_id, and the documents that go out again"
git tag s11-batch-plan
```

Before the commit, `git status --short` lists the new files of steps 2 and 3, `test-runs/s11-batch-plan.txt`, the three changed README files and `prompts/28_s11-batch-plan.md`. Do not push.

## Step 7: report

Tell me, in a few lines: the last line of both test runs, the output of `git log --oneline -3` and of `git status --short`, the last line of `git tag --sort=creatordate`, and anything that did not go as this prompt says.

"""The comparison with our reading, and the texts of the kept runs."""

import copy
import json

import pytest

from eshopclaude.lab3_invoice_pipeline import report
from eshopclaude.lab3_invoice_pipeline.compare import (
    FIELDS,
    differences,
    readings,
    right_way,
    same_lines,
)

OURS = readings()


@pytest.fixture
def record(full):
    return full(OURS["alder-0452"])


def test_the_same_values_in_another_order_are_the_same(record):
    record["lines"].reverse()
    record["supplier_name"] = "ALDER PERIPHERALS GMBH"
    assert differences(OURS["alder-0452"], record) == []


@pytest.mark.parametrize("field", FIELDS)
def test_another_value_is_found(field, record):
    record[field] = record[field][1:] if field == "lines" else "another"
    assert differences(OURS["alder-0452"], record) == [field]


def test_no_record_has_no_right_value():
    assert differences(OURS["alder-0452"], None) == list(FIELDS)


def test_a_charge_is_compared_by_its_amount_only():
    ours = [[2, 5.0, 10.0], [7.0]]
    item = {"quantity": 2, "unit_price": 5.0, "amount": 10.0}
    charge = {"quantity": 1, "unit_price": 7.0, "amount": 7.0}
    assert same_lines(ours, [charge, item])
    assert not same_lines(ours, [charge, {**item, "quantity": None}])
    assert not same_lines(ours, [item, {**charge, "amount": 8.0}])
    assert not same_lines(ours, [item])


def test_the_right_way_of_each_document():
    ways = {name: right_way(ours) for name, ours in OURS.items()}
    assert [name for name, way in ways.items() if way == "accepted"] == [
        "alder-0452", "harbor-2274", "harbor-c0107", "lotus-1226",
    ]


def answer(errors, source="new", record=None):
    return {"from": source, "errors": errors, "record": record}


def test_an_error_is_solved_only_when_the_value_is_right(full):
    first = answer(["order_number: 1", "lines.0.amount: 1"])
    right = full(OURS["harbor-2290"])
    changed = copy.deepcopy(right)
    changed["lines"][0]["amount"] = 1150.0  # no error, and not printed
    run = {"documents": {"harbor-2290": {"answers": [first, None]}}}

    def result(errors, record):
        last = answer(errors, record=record)
        run["documents"]["harbor-2290"]["answers"][1] = last
        return report.errors_by_result(run, OURS)

    order, amount = "harbor-2290 order_number", "harbor-2290 lines.0.amount"
    assert result([], right) == ([order, amount], [], [])
    assert result([], changed) == ([order], [amount], [])
    assert result(["lines.0.amount: 2"], right) == ([order], [], [amount])
    # an answer that was cut off solved nothing
    assert result(["The stop reason is max_tokens."], None) == (
        [], [], [order, amount],
    )
    text = report.step2_text(
        {"date": "", "sdk": "", "command": "", "documents": {
            "harbor-2290": {
                "goes_to": "accepted", "reason": "",
                "answers": [
                    answer(["lines.0.amount: 1"], "step 1", right),
                    answer([], "step 1", changed),
                ],
            },
        }}, None,
    )
    assert "    changed: lines.0.amount: 1115.0 -> 1150.0\n" in text
    assert "Solved by a retry: nothing\n" in text
    assert "but not what we read: harbor-2290 lines.0.amount\n" in text


def test_a_run_without_a_record_claims_no_null(full):
    def facts(record):
        return {
            **answer([], record=record), "model": "a-prepared-model",
            "input_tokens": 1, "output_tokens": 1,
        }

    first = {name: full(ours) for name, ours in OURS.items()}
    first["alder-0466"] = None
    run = {
        "date": "", "sdk": "", "command": "",
        "documents": {n: {"answers": [facts(r)]} for n, r in first.items()},
        "first_schema": {"document": "alder-0466", "answers": [facts(None)]},
    }
    text = report.step1_text(run, None)
    assert "Section 11 forces a text: no record\n" in text
    assert "the lab allows null: no record\n" in text
    assert "do not print: 8. Null in the record: 7\n" in text


def test_the_end_of_a_way_says_where_and_why():
    way = {"goes_to": "person", "reason": "no currency", "answers": []}
    assert report.way_lines("a", way) == ["a", "  TO A PERSON: no currency"]


def test_more_lines_than_before_are_counted(record):
    before = {**record, "lines": record["lines"][:2]}
    assert report.changes(before, record) == ["lines: 2 lines -> 4 lines"]


def test_an_answer_that_was_there_is_not_paid_again():
    answers = [answer([], "step 1"), answer([])]
    assert report.paid(answers) == answers[1:]


def test_a_changed_value_is_shown(record):
    before = {**copy.deepcopy(record), "order_number": "7752"}
    way = {
        "goes_to": "accepted", "reason": "",
        "answers": [
            answer(["order_number: 7752 is wrong"], "step 1", before),
            answer([], record=record),
        ],
    }
    assert report.way_lines("alder-0452", way) == [
        "alder-0452",
        "  answer 1, of step 1: order_number: 7752 is wrong",
        "  answer 2: no error",
        '    changed: order_number: "7752" -> "PO-7752"',
        "  ACCEPTED",
    ]


def test_an_invented_value_is_marked_and_not_counted_as_null(full):
    records = {name: full(ours) for name, ours in OURS.items()}
    records["harbor-2274"]["due_date"] = "2027-01-15"
    assert report.missing_values(records, OURS) == (8, 7)
    lines = report.values_table(records, OURS)
    assert "2027-01-15 *" in "\n".join(lines)
    assert lines[-1] == (
        '  harbor-2274: due_date is "2027-01-15", and we read null'
    )


@pytest.mark.parametrize(
    ("ended", "words"),
    [
        (
            "2026-01-01T10:18:00Z",
            ["the batch: 0:18", "its results: 23:42", "not sure: 2:00"],
        ),
        (
            "2026-01-02T09:30:00Z",
            ["the batch: 23:30", "its results: 0:30", "not sure: 2:00"],
        ),
    ],
)
def test_the_time_is_counted_against_the_promise(ended, words):
    batch = {"created_at": "2026-01-01T10:00:00Z", "ended_at": ended}
    run = {
        "started_at": "2026-01-02T10:00:00Z",
        "finished_at": "2026-01-02T10:02:00Z",
    }
    text = "\n".join(report.time_lines(batch, run))
    assert "waiting for the batch, at most: 4:00" in text
    assert "synchronous API: 0:02" in text
    assert "together: 28:02" in text
    assert all(one in text for one in words)


def test_a_clock_that_is_behind_gives_no_time_below_zero():
    batch = {
        "created_at": "2026-01-01T10:00:00Z",
        "ended_at": "2026-01-01T10:18:00Z",
    }
    run = {
        "started_at": "2026-01-01T10:16:00Z",
        "finished_at": "2026-01-01T10:17:00Z",
    }
    text = "\n".join(report.time_lines(batch, run))
    assert "until we read its results: 0:00" in text
    assert "together: 4:19" in text


def test_a_kept_file_has_one_line_for_each_document(tmp_path):
    run = {"kind": "live run", "documents": {"a": {"x": [1]}, "b": {}}}
    text = report.to_json(run)
    assert json.loads(text) == run
    assert '    "a": {"x": [1]},\n    "b": {}\n' in text


def test_the_command_names_what_is_missing(monkeypatch, tmp_path, capsys):
    monkeypatch.setattr(report, "RECORDED", tmp_path)
    assert report.main([]) == 2
    assert report.main(["step2"]) == 1
    assert "no kept run step2_retry" in capsys.readouterr().out

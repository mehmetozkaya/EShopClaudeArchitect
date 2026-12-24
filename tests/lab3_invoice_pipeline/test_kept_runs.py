"""The kept live runs of lab 3.

They check what the script guarantees, and that the README of the lab
says about the runs only what they hold.
"""

import re

import pytest

from eshopclaude.lab3_invoice_pipeline import live_run, report
from eshopclaude.lab3_invoice_pipeline.batch import PRICE_IN, PRICE_OUT
from eshopclaude.lab3_invoice_pipeline.compare import (
    LAB,
    differences,
    readings,
    right_way,
)
from eshopclaude.lab3_invoice_pipeline.lab_tool import errors_of, lab_schema
from eshopclaude.lab3_invoice_pipeline.mailbox import mailbox
from eshopclaude.s11_structured_output.checked_tool import CHECKED_SCHEMA
from eshopclaude.s11_structured_output.extraction import schema_errors

STEP_OF = {
    name: step for step, names in report.STEPS.items() for name in names
}
NAMES = list(STEP_OF)
SHOWN = "## What the kept runs show, as they came"


@pytest.fixture(scope="module")
def runs():
    return {name: report.load(name, report.RECORDED) for name in NAMES}


def text_of(name):
    return (report.RECORDED / f"{name}.txt").read_text(encoding="utf-8")


def answers(run):
    """Every answer that a run paid for."""
    ways = [one["answers"] for one in run["documents"].values()]
    ways.append(run.get("first_schema", {}).get("answers", []))
    return [one for way in ways for one in report.paid(way)]


@pytest.mark.parametrize("name", NAMES)
def test_a_live_run_is_kept_as_it_came(name, runs):
    run = runs[name]
    assert run["kind"] == "live run"
    assert run["command"] == f"{live_run.COMMAND} {STEP_OF[name]}"
    assert (run["tool_choice"], run["strict"]) == ("auto", True)
    assert text_of(name) == report.TEXTS[name](run, report.RECORDED)


@pytest.mark.parametrize("name", NAMES)
def test_every_answer_holds_one_record_that_follows_its_schema(name, runs):
    for one in answers(runs[name]):
        assert one["stop_reason"] == "tool_use"
        assert one["blocks"].count("tool_use") == 1
        assert schema_errors(one["record"], lab_schema()) == []
        # the errors of the run are the ones that the code finds today
        assert one["errors"] == errors_of(one["record"])


def test_the_kept_files_hold_no_key_no_path_and_no_id():
    files = sorted(report.RECORDED.iterdir())
    assert len(files) == 2 * len(NAMES)
    for path in files:
        text = path.read_text(encoding="utf-8")
        for private in (
            "sk-ant", "Users\\", "/home/", "/Users/", "req_", "msg_",
            "msgbatch_", "toolu_",
        ):
            assert private not in text


# Step 1


def test_step_1_every_missing_value_is_null_and_one_was_forced(runs):
    run = runs["step1_schema"]
    records = report.records_of(report.firsts(run))
    assert report.missing_values(records, readings()) == (8, 8)
    old = run["first_schema"]["answers"][0]["record"]
    assert schema_errors(old, CHECKED_SCHEMA) == []
    assert old["currency"] == "EUR"
    assert records["alder-0466"]["currency"] is None


def test_step_1_only_order_numbers_differ_from_our_reading(runs):
    records = report.records_of(report.firsts(runs["step1_schema"]))
    ours = readings()
    found = {n: differences(ours[n], one) for n, one in records.items()}
    assert {n: records[n]["order_number"] for n in found if found[n]} == {
        "alder-0452": "7752", "harbor-2274": "7758",
        "lotus-1226": "PO-7731/2", "nordlicht-3381": "PO7761",
    }
    assert {field for one in found.values() for field in one} == {
        "order_number"
    }


# Step 2


def test_step_2_starts_with_the_records_of_step_1(runs):
    first = report.firsts(runs["step1_schema"])
    for name, one in report.firsts(runs["step2_retry"]).items():
        assert one["from"] == "step 1"
        assert one["record"] == first[name]["record"]


def test_step_2_solved_three_errors_and_lost_one_value(runs):
    run = runs["step2_retry"]
    assert report.errors_by_result(run, readings()) == (
        [
            "harbor-2274 order_number", "lotus-1226 order_number",
            "nordlicht-3381 order_number",
        ],
        ["alder-0452 order_number"],
        ["harbor-2290 lines.0.amount"],
    )
    lost = run["documents"]["alder-0452"]
    assert lost["answers"][-1]["record"]["order_number"] is None
    assert lost["goes_to"] == "accepted"


def test_step_2_the_mistake_of_the_supplier_was_not_corrected(runs):
    one = runs["step2_retry"]["documents"]["harbor-2290"]
    amounts = [a["record"]["lines"][0]["amount"] for a in one["answers"]]
    assert amounts == [1115.0, 1115.0]
    assert all(a["record"]["conflict_detected"] for a in one["answers"])
    assert one["reason"] == "a retry changed nothing"


# Step 3


def test_step_3_the_first_answers_are_better_with_examples(runs):
    clean, right = {}, {}
    for name in ("step1_schema", "step3_examples"):
        first = report.firsts(runs[name])
        clean[name] = sum(not one["errors"] for one in first.values())
        right[name] = sum(
            10 - len(differences(readings()[n], one["record"]))
            for n, one in first.items()
        )
    assert clean == {"step1_schema": 3, "step3_examples": 7}
    assert right == {"step1_schema": 76, "step3_examples": 80}


# Step 4


def test_step_4_one_request_was_refused_and_went_out_shorter(runs):
    batch = runs["step4_batch"]["documents"]
    failed = [n for n, one in batch.items() if one["type"] != "succeeded"]
    assert (len(batch), failed) == (100, ["table-041"])
    assert "prompt is too long" in batch["table-041"]["error"]["message"]
    end = runs["step4_second_round"]["documents"]["table-041"]
    assert end["changed"] == "only the page with the invoice"
    assert end["goes_to"] == "accepted"


def test_step_4_only_three_documents_went_out_again(runs):
    batch = runs["step4_batch"]["documents"]
    again = {}
    for name, one in runs["step4_second_round"]["documents"].items():
        if report.paid(one["answers"]):
            again[name] = one["reason"]
        if batch[name]["answers"]:
            first = batch[name]["answers"][0]["record"]
            assert one["answers"][0]["record"] == first
    assert again == {
        "table-014": "a retry changed nothing", "table-041": "",
        "mail-023": "a retry changed nothing",
    }


def test_step_4_every_document_has_its_right_end(runs):
    made = mailbox()
    ends = runs["step4_second_round"]["documents"]
    assert list(ends) == list(made)
    for name, one in ends.items():
        assert one["goes_to"] == right_way(made[name].reading)
        record = one["answers"][-1]["record"]
        assert differences(made[name].reading, record) == []


# The README


def test_the_readme_shows_only_lines_of_the_kept_texts():
    part = (LAB / "README.md").read_text(encoding="utf-8").split(SHOWN)[1]
    part = part.split("\n## ")[0]
    blocks = re.findall(r"```text\n(.*?)\n```", part, re.DOTALL)
    assert len(blocks) == 4
    kept = [text_of(name) for name in NAMES]
    for block in blocks:
        assert any(f"{block}\n" in text for text in kept), block


def test_the_readme_names_the_real_price(runs):
    def price(names, parts=1):
        paid = [one for name in names for one in answers(runs[name])]
        tokens_in = sum(one["input_tokens"] for one in paid)
        tokens_out = sum(one["output_tokens"] for one in paid)
        full = tokens_in * PRICE_IN + tokens_out * PRICE_OUT
        return full / 1_000_000 / parts

    batch = price(["step4_batch"], parts=2)
    together = batch + price([n for n in NAMES if n != "step4_batch"])
    thought = sum(
        "thinking" in one["blocks"] for one in answers(runs["step4_batch"])
    )
    text = (LAB / "README.md").read_text(encoding="utf-8")
    assert (
        f"about {together:.2f} US dollars together, {batch:.2f} of them for "
        "the batch"
    ) in text
    assert f"would cost {2 * batch:.2f}" in text
    assert f"{thought} of the 99 answers of the batch" in text

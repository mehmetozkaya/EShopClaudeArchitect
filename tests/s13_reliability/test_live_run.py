"""The live run, with a prepared client in the place of the API."""

import json
from types import SimpleNamespace

import pytest

from eshopclaude.s13_reliability import live_run
from eshopclaude.s13_reliability.documents import all_documents
from eshopclaude.s13_reliability.live_run import (
    RunFailed,
    answer_of,
    main,
    make_run,
    plan_lines,
    requests,
)
from eshopclaude.s13_reliability.routing_demo import good_records, report


def succeeded(record, stop_reason="tool_use"):
    """One result of a batch. A block with thinking can stand first."""
    return {"type": "succeeded", "message": {
        "id": "msg_secret", "model": "a-prepared-model",
        "stop_reason": stop_reason,
        "content": [
            {"type": "thinking", "thinking": "", "signature": "s"},
            {"type": "tool_use", "id": "toolu_secret", "input": record},
        ],
        "usage": {"input_tokens": 1000, "output_tokens": 100},
    }}


class Client:
    """The four calls of the batch API that the run needs."""

    def __init__(self, records):
        self.records = records
        self.sent = []
        self.retries = []
        self.messages = SimpleNamespace(batches=self)

    def with_options(self, max_retries):
        self.retries.append(max_retries)
        return self

    def create(self, requests):
        self.sent.append(requests)
        return SimpleNamespace(id="batch_secret", processing_status="new")

    def retrieve(self, batch_id):
        assert batch_id == "batch_secret"
        return SimpleNamespace(processing_status="ended")

    def results(self, batch_id):
        found = [
            {"custom_id": name, "result": succeeded(record)}
            for name, record in self.records.items()
        ]
        return [
            SimpleNamespace(to_dict=lambda one=one: one)
            for one in reversed(found)
        ]


@pytest.fixture(name="client")
def client_fixture(records):
    return Client(records)


@pytest.fixture(name="say_yes", autouse=True)
def say_yes_fixture(monkeypatch):
    monkeypatch.setattr("builtins.input", lambda text: "yes")


def test_one_request_for_every_document():
    sent = requests()
    assert [one["custom_id"] for one in sent] == list(all_documents())
    for one in sent:
        assert one["params"]["max_tokens"] == 4000
        assert one["params"]["tools"][0]["name"] == "record_reading"


def test_the_plan_says_the_price_before_anything_is_sent(capsys):
    assert main(["plan"]) == 0
    text = capsys.readouterr().out
    assert "about 1.12 US dollars" in text and "4.09 US dollars" in text
    assert "Nothing was sent." in text
    assert "90 requests" in plan_lines()[0]


def test_the_run_keeps_two_files_and_every_result_finds_its_document(
    client, tmp_path, records
):
    text = make_run(client, "9.9", tmp_path)
    kept = json.loads((tmp_path / "readings.json").read_text("utf-8"))
    assert list(kept["documents"]) == list(all_documents())
    assert good_records(kept) == records
    assert kept["model"] == "a-prepared-model"
    assert kept["input_tokens"] == 90_000
    assert (tmp_path / "readings.txt").read_text("utf-8") == text
    assert "!!PO-8069 0.96" in text  # the scanner misread this number
    assert "AP-2026-5201 0.99" in text
    assert client.retries == [0]  # a batch goes out one time
    assert not (tmp_path / "batch_sent.json").exists()


def test_the_kept_files_hold_no_id(client, tmp_path):
    make_run(client, "9.9", tmp_path)
    for path in tmp_path.iterdir():
        assert "secret" not in path.read_text("utf-8")


def test_a_run_that_was_stopped_goes_on_with_its_batch(client, tmp_path):
    (tmp_path / "batch_sent.json").write_text('{"id": "batch_secret"}')
    make_run(client, "9.9", tmp_path)
    assert client.sent == []
    assert (tmp_path / "readings.json").exists()


def test_nothing_is_sent_without_a_yes(client, tmp_path, monkeypatch):
    monkeypatch.setattr("builtins.input", lambda text: "")
    with pytest.raises(RunFailed):
        make_run(client, "9.9", tmp_path)
    assert client.sent == []


def test_an_answer_that_was_cut_off_gives_no_record(records):
    found = answer_of(succeeded(records["pdf-01"], "max_tokens"))
    assert found["record"] is None
    assert found["errors"] == ["no record: the stop reason is max_tokens"]


def test_a_failed_request_gives_no_record():
    error = {"type": "error", "error": {"type": "api_error", "message": "x"}}
    found = answer_of({"type": "errored", "error": error})
    assert found["record"] is None
    assert found["errors"] == ["api_error: no answer"]
    assert answer_of({"type": "expired"})["errors"] == ["expired: no answer"]


def test_the_report_reads_the_kept_file(client, tmp_path):
    make_run(client, "9.9", tmp_path)
    kept = json.loads((tmp_path / "readings.json").read_text("utf-8"))
    assert "354 of 360 values are right" in report(kept)


def test_no_key_no_run(monkeypatch, capsys):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    assert main([]) == 1
    assert "ANTHROPIC_API_KEY is not set" in capsys.readouterr().out
    assert main(["go"]) == 2
    assert live_run.FOLDER.name == "s13-confidence-routing"

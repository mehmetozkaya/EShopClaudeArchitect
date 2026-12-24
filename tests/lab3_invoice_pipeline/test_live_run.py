"""The script of the live runs, with a stand-in for the package anthropic.

The stand-in answers with our own readings, so no model is called.
"""

import builtins
import json
import re
import sys
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

import pytest

from eshopclaude.lab3_invoice_pipeline import live_run, report
from eshopclaude.lab3_invoice_pipeline.compare import readings
from eshopclaude.lab3_invoice_pipeline.mailbox import mailbox
from eshopclaude.scripted_model import to_message

READINGS = {
    one["invoice_number"]: one
    for one in [*readings().values(), *(m.reading for m in mailbox().values())]
}
CREATED = datetime(2026, 1, 1, 10, 0, tzinfo=timezone.utc)
ENDED = datetime(2026, 1, 1, 10, 18, tzinfo=timezone.utc)
TOO_LONG = {
    "type": "error", "request_id": "req_123",
    "error": {
        "type": "invalid_request_error", "message": "prompt is too long",
    },
}


class APIError(Exception):
    """Every error of the stand-in."""


class APIStatusError(APIError):
    """The API answered with an error."""

    def __init__(self, message, status_code=529):
        super().__init__(message)
        self.status_code = status_code


class StandIn:
    """Answers with our readings. wrong names records with an old order."""

    def __init__(self, full, prepared):
        self.full, self.prepared = full, prepared
        self.wrong = {"AP-2026-0452"}
        self.other = {}  # number of a document: values that differ
        self.expired = set()
        self.asked, self.sent, self.polls = [], [], 0
        self.fail_at = None
        self.messages = SimpleNamespace(
            create=self.create,
            batches=SimpleNamespace(
                create=self.send, retrieve=self.state, results=self.results,
            ),
        )

    def with_options(self, max_retries):
        self.retries_of_the_package = max_retries
        return self

    def answer(self, request):
        text = request["messages"][0]["content"]
        # the number of a document stands before every other number
        number = min((n for n in READINGS if n in text), key=text.index)
        record = self.full(READINGS[number])
        record.update(self.other.get(number, {}))
        if number in self.wrong and "<failed_extraction>" not in text:
            record["order_number"] = record["order_number"][3:]
        field = request["tools"][0]["input_schema"]["properties"]["currency"]
        if record["currency"] is None and "null" not in field["type"]:
            record["currency"] = "EUR"
        return self.prepared(record)

    def create(self, **request):
        self.asked.append(request)
        if len(self.asked) == self.fail_at:
            raise APIStatusError("overloaded")
        return to_message(self.answer(request))

    def send(self, requests):
        if isinstance(self.fail_at, Exception):
            raise self.fail_at
        self.sent.append(requests)
        return SimpleNamespace(id="msgbatch_123")

    def state(self, batch_id):
        assert batch_id == "msgbatch_123"
        self.polls += 1
        if self.fail_at == "wait" and self.polls == 2:
            raise KeyboardInterrupt
        ended = self.polls > 3
        return SimpleNamespace(
            processing_status="ended" if ended else "in_progress",
            created_at=CREATED, ended_at=ENDED if ended else None,
        )

    def results(self, batch_id):
        for one in reversed(self.sent[0]):
            text = one["params"]["messages"][0]["content"]
            result = {"type": "errored", "error": TOO_LONG}
            if "PALLET" not in text:
                message = self.answer(one["params"])
                result = {"type": "succeeded", "message": message}
            if one["custom_id"] in self.expired:
                result = {"type": "expired"}
            line = {"custom_id": one["custom_id"], "result": result}
            yield SimpleNamespace(to_dict=lambda line=line: line)


@pytest.fixture
def api(full, prepared, monkeypatch, tmp_path):
    stand_in = StandIn(full, prepared)
    sdk = SimpleNamespace(
        __version__="0.0.0", APIError=APIError,
        APIStatusError=APIStatusError, Anthropic=lambda: stand_in,
    )
    monkeypatch.setitem(sys.modules, "anthropic", sdk)
    monkeypatch.setenv("ANTHROPIC_API_KEY", "not-a-key")
    monkeypatch.setattr(report, "RECORDED", tmp_path / "recorded")
    monkeypatch.setattr(live_run, "SENT", tmp_path / "batch_sent.json")
    monkeypatch.setattr(live_run.time, "sleep", lambda seconds: None)
    monkeypatch.setattr(builtins, "input", lambda question: "yes")
    return stand_in


def kept():
    folder = report.RECORDED
    return sorted(p.name for p in folder.iterdir()) if folder.exists() else []


def run(*steps):
    return [live_run.main([step]) for step in steps]


def test_step_1_reads_every_document_and_one_with_the_old_schema(api, capsys):
    assert run("step1") == [0]
    assert len(api.asked) == 9
    assert kept() == ["step1_schema.json", "step1_schema.txt"]
    text = capsys.readouterr().out
    assert "do not print: 8. Null in the record: 8" in text
    assert 'schema of Section 11 forces a text: "EUR"' in text
    assert "schema of the lab allows null: null" in text
    assert 'alder-0452: order_number is "7752", and we read "PO-7752"' in text


def test_step_2_sends_only_the_retries(api, capsys):
    assert run("step1", "step2") == [0, 0]
    assert len(api.asked) == 9 + 2  # alder-0452, and harbor-2290
    text = capsys.readouterr().out
    assert "Solved by a retry: alder-0452 order_number" in text
    assert "Not solved: harbor-2290 lines.0.amount" in text
    last = text.split("To a person without a retry:")[1]
    assert re.findall(r"^  ([a-z]+-\w+): ", last, re.M) == [
        "alder-0466", "alder-m0460", "nordlicht-3381",
    ]


def test_step_3_puts_the_examples_beside_step_2(api, capsys):
    assert run("step1", "step2") == [0, 0]
    api.asked.clear()
    api.wrong.clear()
    assert run("step3") == [0]
    assert all("<example>" in one["system"] for one in api.asked)
    rows = [line.split() for line in capsys.readouterr().out.splitlines()]
    assert "without an error 6 of 8 7 of 8".split() in rows
    assert "values as we read them 79 of 80 80 of 80".split() in rows


@pytest.mark.parametrize(
    ("step", "words"),
    [("step2", "step1 first"), ("step3", "step2 first"),
     ("plan", "step3 first"), ("step4", "step3 first")],
)
def test_a_step_needs_the_step_before_it(api, step, words, capsys):
    assert run(step) == [1]
    assert words in capsys.readouterr().out
    assert (api.asked, api.sent) == ([], [])


def test_a_run_that_stops_keeps_nothing(api, capsys):
    api.fail_at = 5
    assert run("step1") == [1]
    assert kept() == []
    assert "Nothing was kept" in capsys.readouterr().out


@pytest.fixture
def ready(api):
    """Steps 1 to 3 are kept."""
    assert run("step1", "step2", "step3") == [0, 0, 0]
    api.asked.clear()
    return api


def test_the_plan_says_the_price_and_sends_nothing(ready, capsys):
    capsys.readouterr()
    assert run("plan") == [0]
    text = capsys.readouterr().out
    # 99 answers of 2,000 tokens in and 500 out, at half of the price
    assert "about 0.89 US dollars" in text
    assert "Nothing was sent." in text
    assert (ready.asked, ready.sent) == ([], [])


def test_without_a_yes_nothing_is_sent(ready, monkeypatch, capsys):
    monkeypatch.setattr(builtins, "input", lambda question: "")
    assert run("step4") == [1]
    assert "Nothing was sent." in capsys.readouterr().out
    assert ready.sent == []


def test_step_4_sends_one_batch_and_only_the_failed_ones_again(ready, capsys):
    ready.wrong = {"AP-2026-5001", "HD/2026/5042"}
    assert run("step4") == [0]
    assert [len(one) for one in ready.sent] == [100]
    assert ready.retries_of_the_package == 0
    # two orders, two wrong amounts of a supplier, and the long file
    assert len(ready.asked) == 5
    assert not live_run.SENT.exists()
    text = capsys.readouterr().out
    assert "Results: 99 succeeded, 1 errored" in text
    assert "what we changed: only the page with the invoice" in text
    assert "0:18 hours" in text
    assert "Price: 0.89 US dollars" in text
    for name in ("table-001", "mail-001"):
        assert f"{name:<14}succeeded  order_number: " in text
    rows = [line.split() for line in text.splitlines()]
    assert "all 100 80 20 1000 of 1000".split() in rows
    batch = report.load("step4_batch", report.RECORDED)
    assert list(batch["documents"]) == list(mailbox())
    for name in kept():
        content = (report.RECORDED / name).read_text(encoding="utf-8")
        assert "req_123" not in content
        assert "msgbatch_123" not in content


def test_an_expired_request_goes_out_as_it_was(ready, capsys):
    ready.expired = {"mail-003"}
    assert run("step4") == [0]
    text = capsys.readouterr().out
    assert "Results: 98 succeeded, 1 errored, 1 expired" in text
    assert "mail-003      expired    no answer" in text
    assert "mail-003\n  what we changed: nothing\n" in text


def test_the_last_table_names_what_no_check_finds(ready, capsys):
    ready.other = {
        "AP-2026-5007": {"due_date": "2027-01-07"},
        "HD/2026/5042": {"supplier_number": None},
    }
    assert run("step4") == [0]
    text = capsys.readouterr().out
    assert (
        '  table-007: due_date is "2027-01-07", and the document says null'
    ) in text
    assert "  mail-001: person, and it should be accepted: supplier" in text
    rows = [line.split() for line in text.splitlines()]
    assert "all 100 79 21 998 of 1000".split() in rows


def test_a_time_of_the_api_is_kept_in_utc():
    there = timezone(timedelta(hours=3))
    moment = datetime(2026, 1, 1, 13, 0, 5, 999, tzinfo=there)
    assert live_run.as_text(moment) == "2026-01-01T10:00:05Z"
    assert live_run.as_text("2026-01-01T10:00:05.123+00:00") == (
        "2026-01-01T10:00:05Z"
    )


def test_a_stopped_waiting_goes_on_with_the_same_batch(ready, capsys):
    ready.fail_at = "wait"
    assert run("step4") == [1]
    assert "The batch is safe" in capsys.readouterr().out
    assert json.loads(live_run.SENT.read_text("utf-8")) == {
        "id": "msgbatch_123"
    }
    assert run("step4") == [0]
    assert len(ready.sent) == 1


def test_an_error_in_the_second_round_loses_no_batch(ready, capsys):
    ready.fail_at = 2
    assert run("step4") == [1]
    assert "step4_batch.json" in kept()
    assert "step4_second_round.json" not in kept()
    assert live_run.SENT.exists()
    assert run("step4") == [0]
    assert len(ready.sent) == 1


@pytest.mark.parametrize(
    ("error", "warns"),
    [
        (APIError("no connection"), True),
        (APIStatusError("gateway timeout", 504), True),
        (APIStatusError("invalid key", 401), False),
        (APIStatusError("credit too low", 400), False),
    ],
)
def test_a_batch_that_can_be_there_is_named(ready, error, warns, capsys):
    ready.fail_at = error
    assert run("step4") == [1]
    text = capsys.readouterr().out
    assert ("It is not sure if the batch was sent" in text) is warns
    assert ("Nothing was kept" in text) is not warns
    assert not live_run.SENT.exists()


def test_every_text_can_be_printed_again(ready, capsys):
    assert run("step4") == [0]
    for step, names in report.STEPS.items():
        capsys.readouterr()
        assert report.main([step]) == 0
        printed = capsys.readouterr().out
        for name in names:
            text = (report.RECORDED / f"{name}.txt").read_text("utf-8")
            assert text in printed


@pytest.mark.parametrize("arguments", [[], ["step5"], ["step1", "step2"]])
def test_the_script_asks_for_one_step(arguments, capsys):
    assert live_run.main(arguments) == 2
    assert "Name one of these" in capsys.readouterr().out


def test_without_a_key_only_the_plan_works(ready, monkeypatch, capsys):
    monkeypatch.delenv("ANTHROPIC_API_KEY")
    assert run("step1", "plan") == [1, 0]
    assert "ANTHROPIC_API_KEY is not set" in capsys.readouterr().out

"""Tests of the script of the live runs, with prepared answers.

No test here calls a model, and none needs the package anthropic.
"""

import copy
import json
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

from eshopclaude.s11_structured_output import compare_runs, live_run
from eshopclaude.s11_structured_output.extraction import extraction_request
from eshopclaude.scripted_model import ScriptedModel

PREPARED = Path(__file__).with_name("prepared_responses.json")
DATE = "2026-01-01T00:00:00Z"
MESSAGE = (
    'tool_choice: type "tool" and "any" are not supported for this model.'
)


@pytest.fixture
def model():
    return ScriptedModel.load(PREPARED)


def make(model, setting="auto_strict"):
    return live_run.make_run(model.create, setting, "0.0.0", DATE)


@pytest.mark.parametrize("setting", live_run.SETTINGS)
def test_a_run_sends_one_request_for_each_document(model, setting):
    run = make(model, setting)
    assert model.requests == [
        extraction_request(live_run.load_document(name), setting)
        for name in live_run.DOCUMENTS
    ]
    assert list(run["documents"]) == list(live_run.DOCUMENTS)
    assert run["tool_choice"] == model.requests[0]["tool_choice"]
    assert run["strict"] == ("strict" in model.requests[0]["tools"][0])


def test_the_text_shows_every_field_and_every_line(model):
    text = live_run.run_to_text(make(model, "forced_tool"))
    assert text.splitlines()[0] == (
        f"Live run of {DATE}, model a-prepared-model, anthropic 0.0.0"
    )
    assert 'tool_choice={"type": "tool", "name": "extract_invoice"}' in text
    assert "strict: not set" in text
    assert "  due_date: null" in text
    assert '  document_kind_detail: "proforma invoice"' in text
    assert text.count("  line: ") == 6
    head = "harbor-2231: stop_reason=tool_use, blocks=['text', 'tool_use'], "
    assert head in text


def test_the_checks_name_what_differs(model):
    run = make(model)
    run["documents"]["alder-0417"]["record"]["due_date"] = "2026-04-12"
    run["documents"]["harbor-2231"]["record"]["due_date"] = "as agreed"
    assert live_run.checks_of(run) == [
        "Check: alder-0417: follows the schema: yes",
        "Check: alder-0417: differs from our own reading: due_date",
        "Check: harbor-2231: follows the schema: no, due_date: 'as agreed' "
        "is not a 'date', 'as agreed' is not of type 'null'",
        "Check: lotus-1188: follows the schema: yes",
        "Check: lotus-1188: differs from our own reading: nothing",
    ]


def test_a_document_without_a_record_stops_the_run(model):
    model.responses[1]["stop_reason"] = "end_turn"
    with pytest.raises(live_run.RunFailed, match="harbor-2231: .*end_turn"):
        make(model)


def test_a_run_is_kept_in_two_files(model, tmp_path):
    run = make(model)
    text = live_run.run_to_text(run)
    assert live_run.keep(run, "auto_strict", text, tmp_path) == text
    assert (tmp_path / "auto_strict.txt").read_text("utf-8") == text
    assert compare_runs.load_run("auto_strict", tmp_path) == run


def test_a_refusal_is_kept_without_the_request_id():
    error = SimpleNamespace(
        status_code=400,
        body={
            "type": "error",
            "error": {"type": "invalid_request_error", "message": MESSAGE},
            "request_id": "req_123",
        },
    )
    run = live_run.refusal_of(error, "forced_tool", DATE, "0.0.0")
    assert (run["status"], run["message"]) == (400, MESSAGE)
    assert "req_123" not in json.dumps(run)
    assert live_run.refusal_to_text(run).splitlines()[-1] == (
        f"Error 400, invalid_request_error: {MESSAGE}"
    )


def test_the_table_shows_same_or_the_other_value(model):
    guide = make(model, "forced_tool")
    model.requests.clear()
    today = copy.deepcopy(make(model))
    today["documents"]["alder-0417"]["record"]["due_date"] = "2026-04-12"
    today["documents"]["lotus-1188"]["record"]["lines"].pop()
    lines = compare_runs.table({"forced_tool": guide, "auto_strict": today})
    assert lines[0].split() == [
        "alder-0417", "our", "reading", "forced_tool", "auto_strict",
    ]
    rows = [line.split() for line in lines]
    assert ["due_date", "2026-12-04", "same", "2026-04-12"] in rows
    assert ["due_date", "null", "same", "same"] in rows
    assert ["lines", "2", "lines", "same", "other", "values"] in rows


def break_the_form(record):
    """What a tool that is not strict can give back."""
    del record["due_date"]
    del record["lines"][0]["unit_price"]


@pytest.mark.parametrize("lines", ["2 lines", None, ["a line"], "as it is"])
def test_a_record_with_a_broken_form_is_kept_and_compared(model, lines):
    run = make(model, "forced_tool")
    record = run["documents"]["alder-0417"]["record"]
    break_the_form(record)
    if lines != "as it is":
        record["lines"] = lines
    assert "alder-0417: stop_reason=tool_use" in live_run.run_to_text(run)
    assert "follows the schema: no" in live_run.checks_of(run)[0]
    found = compare_runs.differences("alder-0417", record)
    assert found == ["due_date", "lines"]
    rows = [one.split() for one in compare_runs.table({"forced_tool": run})]
    assert ["due_date", "2026-12-04", "left", "out"] in rows


def test_a_field_that_was_left_out_is_not_null(model):
    run = make(model, "forced_tool")
    record = run["documents"]["harbor-2231"]["record"]
    assert compare_runs.differences("harbor-2231", record) == []
    del record["due_date"], record["lines"]
    found = compare_runs.differences("harbor-2231", record)
    assert found == ["due_date", "lines"]


# The whole script, with a stand-in for the package anthropic


@pytest.fixture
def script(model, monkeypatch, tmp_path):
    """The script with a stand-in: it keeps its files in tmp_path."""

    class APIError(Exception):
        """Every error of the stand-in."""

    class BadRequestError(APIError):
        """An error 400 with the body of the API."""

        def __init__(self, message):
            super().__init__(message)
            self.status_code = 400
            inner = {"type": "invalid_request_error", "message": message}
            self.body = {"type": "error", "error": inner}

    client = SimpleNamespace(messages=SimpleNamespace(create=model.create))
    sdk = SimpleNamespace(
        __version__="0.0.0", APIError=APIError,
        BadRequestError=BadRequestError, Anthropic=lambda: client,
    )
    monkeypatch.setitem(sys.modules, "anthropic", sdk)
    monkeypatch.setenv("ANTHROPIC_API_KEY", "not-a-key")
    monkeypatch.setattr(live_run, "FOLDER", tmp_path)

    def refuse(message):
        def create(**request):
            raise BadRequestError(message)
        client.messages.create = create

    return SimpleNamespace(refuse=refuse, folder=tmp_path)


def kept(script):
    return sorted(path.name for path in script.folder.iterdir())


def test_the_script_keeps_a_whole_run(script, capsys):
    assert live_run.main(["auto_strict"]) == 0
    assert kept(script) == ["auto_strict.json", "auto_strict.txt"]
    printed = capsys.readouterr().out
    assert printed.count("follows the schema: yes") == 3
    assert "Kept: live/s11-invoice-schema/auto_strict" in printed


def test_the_script_keeps_the_refusal_of_a_forced_tool(script, capsys):
    script.refuse(MESSAGE)
    assert live_run.main(["forced_tool"]) == 0
    assert kept(script) == [f"{live_run.REFUSED}.{x}" for x in ("json", "txt")]
    assert "This model refuses a forced tool" in capsys.readouterr().out


@pytest.mark.parametrize(
    ("setting", "message"),
    [("forced_tool", "Your credit is too low."), ("auto_strict", MESSAGE)],
)
def test_the_script_keeps_no_other_error(script, capsys, setting, message):
    script.refuse(message)
    assert live_run.main([setting]) == 1
    assert kept(script) == []
    assert "nothing was kept" in capsys.readouterr().out


def test_the_script_keeps_no_part_of_a_run(script, model, capsys):
    model.responses[2]["stop_reason"] = "max_tokens"
    assert live_run.main(["auto_strict"]) == 1
    assert kept(script) == []
    assert "lotus-1188: The stop reason is max_tokens" in (
        capsys.readouterr().out
    )


@pytest.mark.parametrize("arguments", [[], ["any"], ["auto_strict", "x"]])
def test_the_script_asks_for_one_setting(arguments, capsys):
    assert live_run.main(arguments) == 2
    assert "forced_tool or auto_strict" in capsys.readouterr().out


def test_without_a_key_the_script_stops(monkeypatch, capsys):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    assert live_run.main(["auto_strict"]) == 1
    assert "ANTHROPIC_API_KEY is not set" in capsys.readouterr().out

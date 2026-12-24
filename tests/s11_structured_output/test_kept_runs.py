"""Tests of the kept live runs of the extraction tool.

They check what the script guarantees, and that the README says about
the runs only what they hold.
"""

import pytest

from eshopclaude.s11_structured_output import compare_runs, live_run
from eshopclaude.s11_structured_output.extraction import (
    HERE,
    SETTINGS,
    schema_errors,
)
from eshopclaude.s11_structured_output.invoice_tool import INVOICE_SCHEMA


@pytest.fixture(scope="module")
def runs():
    return {name: compare_runs.load_run(name) for name in SETTINGS}


@pytest.fixture(scope="module")
def refused():
    return compare_runs.load_run(live_run.REFUSED)


def text_of(name):
    return (live_run.FOLDER / f"{name}.txt").read_text(encoding="utf-8")


@pytest.mark.parametrize("name", SETTINGS)
def test_a_live_run_is_kept_as_it_came(name, runs):
    run = runs[name]
    assert run["kind"] == "live run"
    assert run["command"] == f"{live_run.COMMAND} {name}"
    assert text_of(name) == live_run.run_to_text(run)
    assert list(run["documents"]) == list(live_run.DOCUMENTS)


@pytest.mark.parametrize("name", SETTINGS)
def test_a_kept_run_used_its_setting(name, runs):
    run = runs[name]
    assert run["tool_choice"] == SETTINGS[name]["tool_choice"]
    assert run["strict"] == SETTINGS[name]["strict"]
    for one in run["documents"].values():
        assert one["stop_reason"] == "tool_use"
        assert one["blocks"].count("tool_use") == 1


def test_one_model_refused_the_forced_tool(refused, runs):
    assert refused["setting"] == "forced_tool"
    assert refused["status"] == 400
    assert "are not supported for this model" in refused["message"]
    assert text_of(live_run.REFUSED) == live_run.refusal_to_text(refused)
    # the same model works with the other setting
    assert refused["asked_model"] == runs["auto_strict"]["asked_model"]
    assert refused["asked_model"] != runs["forced_tool"]["asked_model"]


def test_the_kept_files_hold_no_key_and_no_path():
    for path in live_run.FOLDER.iterdir():
        text = path.read_text(encoding="utf-8")
        for private in ("sk-ant", "Users\\", "/home/", "/Users/", "req_"):
            assert private not in text


def test_every_record_of_the_strict_run_follows_the_schema(runs):
    for one in runs["auto_strict"]["documents"].values():
        assert schema_errors(one["record"], INVOICE_SCHEMA) == []


@pytest.mark.parametrize("name", SETTINGS)
def test_the_missing_due_date_came_back_as_null(name, runs):
    documents = runs[name]["documents"]
    assert documents["harbor-2231"]["record"]["due_date"] is None
    assert documents["alder-0417"]["record"]["due_date"] == "2026-12-04"


def test_the_free_texts_of_the_two_runs_differ(runs):
    def both(name, field):
        return [
            runs[one]["documents"][name]["record"][field] for one in SETTINGS
        ]

    first, second = both("alder-0417", "supplier_name")
    assert first != second and first.lower() == second.lower()
    details = both("lotus-1188", "document_kind_detail")
    assert details == ["proforma invoice", "proforma invoice for customs"]


def test_the_table_is_the_one_of_the_readme(capsys):
    assert compare_runs.main() == 0
    printed = capsys.readouterr().out.rstrip("\n")
    assert printed in (HERE / "README.md").read_text(encoding="utf-8")

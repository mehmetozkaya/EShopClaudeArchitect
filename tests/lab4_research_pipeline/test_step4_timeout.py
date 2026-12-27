"""Step 4: a source that does not answer, and what everybody hears."""

import asyncio
import json
import time

import pytest

from eshopclaude.lab4_research_pipeline import sources as module
from eshopclaude.lab4_research_pipeline.follow import (
    claim_checks,
    claims_in,
    silent_sources,
)
from eshopclaude.lab4_research_pipeline.sources import (
    LAB_TOOLS,
    MAX_TRIES,
    WEB_DIR,
    read_source,
    search_web_pages,
    sources,
)
from eshopclaude.s06_tool_design.tool_errors import is_error, result_json
from eshopclaude.shop_data import SUPPLIER_DIR

PRICE_LIST = "lotus_port_price_list.md"
ANALYST, SEARCHER, WRITER = "document-analyst", "web-searcher", "report-writer"


@pytest.fixture(autouse=True)
def short_limit(monkeypatch):
    monkeypatch.setattr(module, "TIME_LIMIT", 0.02)


def limited(work):
    """Run it. A try without a time limit must not stop these tests."""

    async def run():
        return await asyncio.wait_for(work, 5)

    try:
        return asyncio.run(run())
    except TimeoutError:
        pytest.fail("read_source has no time limit: it waits for ever")


def read(name, folder=SUPPLIER_DIR):
    return limited(read_source(name, folder))


# One source


def test_a_source_that_answers_comes_with_its_address():
    data = result_json(read("alder_offer.md"))
    assert data["found"] is True
    assert data["address"] == "data/suppliers/alder_offer.md"
    assert "21 days" in data["text"]
    page = result_json(read("alder_new_warehouse.md", WEB_DIR))
    assert page["address"].startswith("https://")


def test_a_silent_source_is_an_error_and_no_empty_result():
    sources.silent.add(PRICE_LIST)
    result = read(PRICE_LIST)
    assert is_error(result)
    error = result_json(result)
    assert error["errorCategory"] == "transient"
    assert error["source"] == PRICE_LIST


def test_the_first_error_says_that_a_second_try_can_help():
    sources.silent.add(PRICE_LIST)
    assert result_json(read(PRICE_LIST))["isRetryable"] is True


def test_the_last_error_ends_the_tries():
    sources.silent.add(PRICE_LIST)
    first = result_json(read(PRICE_LIST))
    for _ in range(MAX_TRIES - 2):
        read(PRICE_LIST)
    for _ in range(2):  # also when somebody asks again after the last try
        error = result_json(read(PRICE_LIST))
        assert error["errorCategory"] == "transient"
        assert error["isRetryable"] is False
        # the text says what to do now, and that is something else
        assert error["message"] != first["message"]


def test_a_second_try_can_solve_it():
    sources.silent.add(PRICE_LIST)
    read(PRICE_LIST)
    sources.silent.clear()
    assert result_json(read(PRICE_LIST))["found"] is True


def test_the_other_sources_answer_while_one_is_silent(monkeypatch):
    monkeypatch.setattr(module, "TIME_LIMIT", 0.5)
    sources.silent.add(PRICE_LIST)

    async def both():
        start = time.monotonic()
        slow = asyncio.create_task(read_source(PRICE_LIST, SUPPLIER_DIR))
        await asyncio.sleep(0)
        quick = await read_source("alder_offer.md", SUPPLIER_DIR)
        waited = time.monotonic() - start
        return quick, waited, await slow

    quick, waited, slow = limited(both())
    assert not is_error(quick) and is_error(slow)
    assert waited < 0.5


def test_a_name_that_does_not_exist_is_no_timeout():
    result = read("nobody.md")
    assert not is_error(result)
    data = result_json(result)
    assert data["found"] is False
    assert PRICE_LIST in data["available"]


def test_each_reader_has_only_its_own_folder():
    assert result_json(read("alder_offer.md", WEB_DIR))["found"] is False


# The tools that a model calls


def call(tool, **arguments):
    return result_json(limited(tool.handler(arguments)))


def test_each_tool_reads_its_own_kind_of_source():
    tools = {one.name: one for one in LAB_TOOLS}
    listed = call(tools["list_supplier_documents"])["documents"]
    assert PRICE_LIST in [one["name"] for one in listed]
    read_document = tools["read_supplier_document"]
    assert "33.50" in call(read_document, name=PRICE_LIST)["text"]
    found = call(tools["search_web_pages"], query="docking, transit times")
    names = [one["document"] for one in found["pages"]]
    assert len(names) == 3
    for name in names:  # the search gives the name that the reader needs
        assert call(tools["read_web_page"], name=name)["found"] is True
        assert call(read_document, name=name)["found"] is False


# The search


def test_a_search_without_a_match_is_an_empty_list():
    assert search_web_pages("keyboard") == {"pages": []}
    assert search_web_pages("") == {"pages": []}
    assert search_web_pages("to a in") == {"pages": []}  # too short


def test_a_search_names_the_publisher_and_the_day():
    pages = search_web_pages("Lotus Port delivery time")["pages"]
    page, = [p for p in pages if p["document"] == "shenzhen_transit_times.md"]
    assert page["publisher"] == "North Sea Freight"
    assert page["published"] == "2026-10-20"
    assert page["address"].startswith("https://")


def test_a_page_that_is_not_published_yet_cannot_be_found():
    survey = "docking_station_delivery_survey.md"
    sources.unpublished.add(survey)
    assert survey not in str(search_web_pages("docking station"))
    assert result_json(read(survey, WEB_DIR))["found"] is False
    assert sources.text(survey) is None


# The run


@pytest.fixture(name="run_with_a_gap")
def run_with_a_gap_fixture(records, as_report, failure, written, prepared_run):
    """The price list was silent. The parts of the run can be changed."""

    def run_with_a_gap(failures=None, gaps=None):
        first = as_report(
            [
                one
                for one in records[ANALYST]
                if one["source"]["document"] != PRICE_LIST
            ],
            [failure] if failures is None else failures,
        )
        second = as_report(records[SEARCHER])
        error = {
            "errorCategory": "transient", "isRetryable": False,
            "source": PRICE_LIST,
        }
        block = {
            "type": "ToolResultBlock", "tool_use_id": "read-2",
            "content": [{"type": "text", "text": json.dumps(error)}],
            "is_error": True,
        }
        inside = {
            "at": 3.0, "type": "UserMessage", "content": [block],
            "parent_tool_use_id": "call-0",
        }
        note = "- Lotus Port, price per unit: the list did not answer"
        return prepared_run(
            4,
            [
                (ANALYST, "p", "m1", 1.0, 5.0, first),
                (SEARCHER, "p", "m1", 1.5, 4.0, second),
                (WRITER, first + second, "m2", 6.0, 9.0, "w"),
            ],
            written(claims_in(first + second), note if gaps is None else gaps),
            extra=[inside],
        )

    return run_with_a_gap


def test_the_failure_reaches_the_coordinator_and_the_reader(run_with_a_gap):
    checks = claim_checks(run_with_a_gap())
    assert checks["sources that did not answer"] == [PRICE_LIST]
    heard, = checks["failures that the coordinator heard of"]
    for name in (
        "failure_type", "attempted_query", "partial_results", "alternatives",
    ):
        assert name in heard
    assert checks["silent sources that no failure names"] == []
    assert checks["gaps, with no claim at all"] == [
        "Lotus Port, price per unit"
    ]
    assert checks["gaps that the report does not name"] == []


def test_a_subagent_that_says_nothing_is_found(run_with_a_gap):
    checks = claim_checks(run_with_a_gap(failures=[]))
    assert checks["silent sources that no failure names"] == [PRICE_LIST]


@pytest.mark.parametrize(
    "gaps",
    [
        "none",
        "Some sources may not have been available.",
        "- Lotus Port, delivery time: the list did not answer",
        "- Harbor Dock, price per unit: the list did not answer",
        "",
    ],
)
def test_a_report_that_hides_the_gap_is_found(run_with_a_gap, gaps):
    checks = claim_checks(run_with_a_gap(gaps=gaps))
    assert checks["gaps that the report does not name"] == [
        "Lotus Port, price per unit"
    ]


def test_a_gap_outside_of_its_part_is_not_named(run_with_a_gap):
    run = run_with_a_gap(gaps="none")
    run["messages"][-1]["result"] = (
        "Lotus Port, price per unit\n" + run["messages"][-1]["result"]
    )
    assert claim_checks(run)["gaps that the report does not name"]


def result(second, data, is_error=None):
    """The answer of a tool, inside a subagent."""
    text = json.dumps(data)
    block = {
        "type": "ToolResultBlock", "tool_use_id": f"read-{second}",
        "content": [{"type": "text", "text": text}], "is_error": is_error,
    }
    return {"at": second, "type": "UserMessage", "content": [block]}


FIRST_ERROR = {
    "errorCategory": "transient", "isRetryable": True, "source": PRICE_LIST,
}
ANSWER = {"found": True, "document": PRICE_LIST, "text": "33.50 USD"}


def test_a_subagent_that_gives_up_after_one_try_is_found(prepared_run):
    run = prepared_run(4, [], extra=[result(1.0, FIRST_ERROR, True)])
    assert silent_sources(run) == [PRICE_LIST]


def test_a_source_that_answers_the_second_try_is_not_silent(prepared_run):
    both = [result(1.0, FIRST_ERROR, True), result(2.0, ANSWER)]
    assert silent_sources(prepared_run(4, [], extra=both)) == []


def test_a_source_that_answered_once_can_be_silent_later(prepared_run):
    both = [result(1.0, ANSWER), result(2.0, FIRST_ERROR, True)]
    assert silent_sources(prepared_run(4, [], extra=both)) == [PRICE_LIST]

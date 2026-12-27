"""The five kept live runs of lab 4.

They check what the script guarantees, and that the README of the lab
says about the runs only what they hold. A new live run can differ:
then these tests say where the README has to change.
"""

import json
import re

import pytest

from eshopclaude.lab4_research_pipeline import live_run
from eshopclaude.lab4_research_pipeline.agents import PIPELINE
from eshopclaude.lab4_research_pipeline.coordinator import build_options
from eshopclaude.lab4_research_pipeline.follow import (
    LAB,
    RECORDED,
    WRITER,
    blocks,
    claim_checks,
    claims_of,
    failures_of,
    final_report,
    parts_of,
    researchers,
    run_lines,
    subagent_runs,
    times,
    writer_prompt,
)
from eshopclaude.lab4_research_pipeline.report_format import (
    RESEARCHERS,
    json_objects,
    problems,
)
from eshopclaude.s13_reliability.merge import (
    CHANGED,
    CONTESTED,
    ESTABLISHED,
    ONE_SOURCE,
    merge,
)

STEPS = live_run.STEPS
WITH_DATA = (3, 4, 5)
SEARCHER = "web-searcher"
SHOWN = "## What the kept runs show, as they came"


def text_of(step):
    path = RECORDED / f"{STEPS[step].name}.txt"
    return path.read_text(encoding="utf-8")


@pytest.fixture(name="runs", scope="module")
def runs_fixture():
    return {
        step: json.loads(
            (RECORDED / f"{one.name}.json").read_text(encoding="utf-8")
        )
        for step, one in STEPS.items()
    }


@pytest.fixture(name="shown", scope="module")
def shown_fixture():
    """The part of the README of the lab that speaks of the kept runs."""
    text = (LAB / "README.md").read_text(encoding="utf-8")
    return text.split(SHOWN)[1].split("\n## ")[0]


def one_of(run, kind):
    """The subagent of this kind: each run started it one time."""
    one, = [one for one in subagent_runs(run) if one.kind == kind]
    return one


def calls_of(run, kind):
    """Every tool call of one subagent: the tool and its input."""
    ids = {
        block["id"]
        for message in run["messages"]
        for block in blocks(message, "ToolUseBlock")
        if block["input"].get("subagent_type") == kind
    }
    return [
        (block["name"], block["input"])
        for message in run["messages"]
        if message.get("parent_tool_use_id") in ids
        and message["type"] == "AssistantMessage"
        for block in message["content"]
        if block["type"] == "ToolUseBlock"
    ]


def statuses(run):
    """The part of the report for each supplier and topic, by code."""
    return {
        (entry.supplier, entry.topic): entry.status()
        for entry in merge(claims_of(run))
    }


# What the script guarantees


@pytest.mark.parametrize("step", STEPS)
def test_a_live_run_is_kept_as_it_came(step, runs):
    run = runs[step]
    assert (run["kind"], run["lab"], run["step"]) == ("live run", 4, step)
    assert run["command"] == f"{live_run.COMMAND} step{step}"
    assert run["raised"] is None
    # what code finds today is what stands at the end of the kept text
    end = "\n".join(["", "Checked by code:", *run_lines(run)]) + "\n"
    assert text_of(step).endswith(end)


@pytest.mark.parametrize("step", STEPS)
def test_a_run_was_made_with_the_code_of_today(step, runs):
    kept, today = runs[step]["options"], build_options(step)
    assert runs[step]["question"] == live_run.QUESTION
    assert kept["system_prompt"] == today.system_prompt
    assert kept["agents"] == sorted(today.agents)
    assert kept["env"] == today.env
    assert kept["max_budget_usd"] == today.max_budget_usd


def test_the_kept_files_hold_no_key_and_no_path():
    files = sorted(RECORDED.iterdir())
    assert len(files) == 2 * len(STEPS)
    for path in files:
        text = path.read_text(encoding="utf-8")
        for private in ("sk-ant", "Users\\", "/home/", "/Users/"):
            assert private not in text


# Steps 1 and 2


def test_the_two_orders_and_their_seconds(runs, shown):
    fast, slow = (times(researchers(runs[step])) for step in (1, 2))
    assert (fast.one_response, slow.one_response) == (True, False)
    saved = fast.alone - fast.together
    between = slow.together - slow.alone
    longer = slow.alone - fast.alone
    seconds = [saved, between, longer, slow.together - fast.together]
    assert [round(one) for one in seconds] == [9, 6, 13, 28]
    for words in (
        "saved about 9 seconds",
        "needed about 28 seconds more",
        "About 6 went by",
        "In the other 13",
    ):
        assert words in shown


def test_the_second_order_brought_more_calls_and_no_new_page(runs, shown):
    calls = {step: calls_of(runs[step], SEARCHER) for step in (1, 2)}
    assert {step: len(one) for step, one in calls.items()} == {1: 29, 2: 37}
    assert "made 37 tool calls, and 29 in step 1" in shown
    first, second = (
        {given["name"] for tool, given in one if "read_web_page" in tool}
        for one in calls.values()
    )
    assert first == second and len(first) == 2
    for product in ("AP-Dock 8", "HD-11 Pro", "LP-D10"):
        assert product not in one_of(runs[1], SEARCHER).prompt
        assert product in one_of(runs[2], SEARCHER).prompt
        assert f"`{product}`" in shown


# Steps 3 to 5


@pytest.mark.parametrize("step", WITH_DATA)
def test_every_claim_arrived_and_the_gate_sent_nothing_back(step, runs):
    run = runs[step]
    found = claim_checks(run)
    sources = 1 if step == 4 else 0
    assert {label: len(one) for label, one in found.items()} == {
        "tools that the coordinator called itself": 0,
        "claims with their source": {3: 8, 4: 6, 5: 9}[step],
        "problems that the gate sent back": 0,
        "problems that passed the gate": 0,
        "sources that did not answer": sources,
        "failures that the coordinator heard of": {3: 1, 4: 1, 5: 0}[step],
        "silent sources that no failure names": 0,
        "claims that the prompt of report-writer lacks": 0,
        "claims that the final report lacks": 0,
        "claims in the wrong part of the report": 0,
        "gaps, with no claim at all": sources,
        "gaps that the report does not name": 0,
    }
    # the gate of today finds nothing in these reports, too
    assert [problems(one.report) for one in researchers(run)] == [[], []]
    # and the reader got the text of report-writer, word for word
    assert final_report(run).strip() == one_of(run, WRITER).report.strip()


def test_a_minimum_order_hides_no_price(runs, shown):
    for name in RESEARCHERS:
        rules = " ".join(PIPELINE[name].prompt.split())
        assert "A condition does not hide a value" in rules
    assert "state no price for one unit" in shown
    first = one_of(runs[1], "document-analyst").report
    assert first.count("Not stated; minimum order") == 2
    for step in (3, 5):
        claims = claims_of(runs[step])
        prices = {
            one.value: one.source.basis for one in claims
            if one.topic == "price per unit"
        }
        assert "200 units" in prices[41.0] and "500 units" in prices[33.5]
        report = final_report(runs[step])
        assert "200 units" in report and "500 units" in report


def test_the_fixed_format_lost_the_empty_search(runs):
    for step in (1, 2):
        report = one_of(runs[step], SEARCHER).report
        assert "nothing at all on Harbor Dock" in report or (
            "nothing for Harbor Dock" in report
        )
    for step in (3, 4):
        report = one_of(runs[step], SEARCHER).report
        assert "Harbor" not in report
        assert [one["failures"] for one in json_objects(report)] == [[]]
        prompt = writer_prompt(runs[step])
        assert re.search(r"no (delivery )?claim [^.]*Harbor Dock", prompt)
    # in step 5 no page printed a price, and nobody told the reader
    claims = [one for one in claims_of(runs[5]) if "://" in one.source.address]
    assert {one.topic for one in claims} == {"delivery time"}
    assert "web" not in final_report(runs[5]).lower()


def test_step_3_one_failure_and_no_silent_source(runs):
    failure, = failures_of(runs[3])
    assert "AP-Dock 12" in failure["attempted_query"]
    asked = one_of(runs[3], "document-analyst").prompt
    assert "or a value is not there, report it as a failure" in asked


def test_step_4_two_tries_and_then_the_report_goes_on(runs):
    tries = [
        given for _, given in calls_of(runs[4], "document-analyst")
        if given.get("name") == live_run.PRICE_LIST
    ]
    assert len(tries) == 2
    failure, = failures_of(runs[4])
    assert failure["failure_type"] == "timeout"
    assert all(failure.values())
    # the coordinator started each subagent one time
    assert len(subagent_runs(runs[4])) == 3
    gap = parts_of(final_report(runs[4]))["gaps"]
    assert live_run.PRICE_LIST in gap and "Next step" in gap


def test_two_values_changed_their_part_and_no_other_one(runs):
    parts = {step: statuses(runs[step]) for step in WITH_DATA}
    lotus = ("Lotus Port", "delivery time")
    harbor = ("Harbor Dock", "delivery time")
    assert [parts[step][lotus] for step in WITH_DATA] == [
        ESTABLISHED, ONE_SOURCE, ESTABLISHED,
    ]
    assert [parts[step][harbor] for step in WITH_DATA] == [
        ONE_SOURCE, ONE_SOURCE, CONTESTED,
    ]
    for step in WITH_DATA:
        others = {
            key: part for key, part in parts[step].items()
            if key not in (lotus, harbor)
        }
        assert others.pop(("Alder Peripherals", "delivery time")) == CHANGED
        assert set(others.values()) == {ONE_SOURCE}


def test_step_5_the_report_says_what_each_number_is(runs):
    contested = parts_of(final_report(runs[5]))[CONTESTED]
    for words in ("10 days", "17 days", "23 answers", "9 days", "31 days"):
        assert words in contested
    assert "13.5" not in final_report(runs[5])  # no mean value


# The README


def test_the_readme_shows_only_lines_of_the_kept_texts(shown):
    shown_blocks = re.findall(r"```text\n(.*?)\n```", shown, re.DOTALL)
    assert len(shown_blocks) == 5
    kept = [text_of(step) for step in STEPS]
    for block in shown_blocks:
        assert any(f"\n{block}\n" in text for text in kept), block


def test_the_readme_names_the_real_seconds_of_step_3(runs, shown):
    run = runs[3]
    whole = run["messages"][-1]["at"]
    research = researchers(run)
    end = max(one.end for one in research)
    writer = one_of(run, WRITER)
    copied = (writer.start - end) + (whole - writer.end)
    assert (
        f"the research took {times(research).together:.0f} of the "
        f"{whole:.0f} seconds"
    ) in shown
    assert f"needed {copied:.0f} seconds for this" in shown


def test_the_readme_names_the_real_price(runs, shown):
    costs = [run["messages"][-1]["total_cost_usd"] for run in runs.values()]
    *first, last = [f"{one:.2f}" for one in costs]
    together = f"cost {sum(costs):.2f} US dollars together"
    assert f"{together}: {', '.join(first)} and {last}" in shown
    text = (LAB / "README.md").read_text(encoding="utf-8")
    assert text.count(together) == 2  # and beside the commands

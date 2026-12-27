"""Step 3: findings as data, and a gate for a claim without its source."""

import asyncio
import copy
import json

import pytest

from eshopclaude.lab4_research_pipeline.agents import PIPELINE
from eshopclaude.lab4_research_pipeline.coordinator import build_options
from eshopclaude.lab4_research_pipeline.follow import (
    claim_checks,
    claims_in,
    claims_of,
)
from eshopclaude.lab4_research_pipeline.report_format import (
    MAX_BACK,
    REPORT_SCHEMA,
    RESEARCHERS,
    json_objects,
    problems,
)

ANALYST, SEARCHER, WRITER = "document-analyst", "web-searcher", "report-writer"
SOURCE_FIELDS = ("document", "address", "publisher", "date", "basis")


# The report of a subagent


@pytest.mark.parametrize("name", RESEARCHERS)
def test_a_report_with_all_sources_may_go(name, records, as_report):
    assert problems(as_report(records[name])) == []


def test_a_report_with_nothing_found_may_go(as_report, failure):
    assert problems(as_report([])) == []
    assert problems(as_report([], [failure])) == []


def test_words_around_the_json_do_not_matter(records, as_report):
    text = f"Here it is:\n```json\n{as_report(records[ANALYST])}\n```"
    assert problems(text) == []


@pytest.mark.parametrize("name", SOURCE_FIELDS)
def test_a_claim_without_a_part_of_its_source_goes_back(
    name, records, as_report
):
    for wrong in (None, ""):
        claims = copy.deepcopy(records[ANALYST])
        claims[2]["source"][name] = wrong
        assert any("claims[2]" in one for one in problems(as_report(claims)))
    del claims[2]["source"][name]
    assert any(name in one for one in problems(as_report(claims)))


def named(found, number):
    """True when a problem names this claim, and no problem another one."""
    return bool(found) and all(f"claims[{number}]" in one for one in found)


def test_an_excerpt_that_nobody_wrote_goes_back(records, as_report):
    claims = records[ANALYST]
    claims[0]["excerpt"] = "Lead time: 21 days, guaranteed."
    assert named(problems(as_report(claims)), 0)


def test_a_part_of_a_number_is_no_excerpt(records, as_report):
    claims = records[SEARCHER]
    claims[0] |= {"excerpt": "7 days on average", "value": 7}
    assert named(problems(as_report(claims)), 0)


def test_a_value_that_is_not_in_its_excerpt_goes_back(records, as_report):
    claims = records[ANALYST]
    claims[2]["value"] = 12
    assert named(problems(as_report(claims)), 2)


def test_a_unit_that_does_not_fit_the_topic_goes_back(records, as_report):
    claims = records[ANALYST]
    claims[0]["unit"] = "USD"
    assert named(problems(as_report(claims)), 0)


def test_a_claim_about_another_supplier_goes_back(records, as_report):
    claims = records[ANALYST]
    assert claims[2]["supplier"] == "Harbor Dock"
    claims[2]["supplier"] = "Lotus Port"
    assert named(problems(as_report(claims)), 2)


@pytest.mark.parametrize(
    ("name", "wrong"),
    [
        ("document", "alder_letter.md"),
        ("address", "https://alder.example/"),
        ("publisher", "Reuters"),
        ("publisher", "Alder Peripherals"),  # the source says GmbH
        ("date", "2026-12-01"),
    ],
)
@pytest.mark.parametrize("subagent", RESEARCHERS)
def test_a_wrong_part_of_a_source_goes_back(
    subagent, name, wrong, records, as_report
):
    claims = records[subagent]
    claims[1]["source"][name] = wrong
    assert named(problems(as_report(claims)), 1)


def test_all_problems_come_at_once(records, as_report):
    claims = records[ANALYST]
    del claims[1]["source"]["publisher"]
    claims[2]["value"] = 12
    found = problems(as_report(claims))
    assert any("claims[1]" in one for one in found)
    assert any("claims[2]" in one for one in found)


@pytest.mark.parametrize(
    "text",
    [
        "", "Alder needs 21 days.", '{"claims": []', "[]", "{} {}", "{}",
        '{"claims": 3, "failures": []}', '{"claims": "none", "failures": []}',
        '{"claims": [], "failures": 1}',
        '{"claims": [], "failures": []} {"claims": [], "failures": []}',
    ],
)
def test_a_message_of_another_form_goes_back(text):
    assert problems(text)


# The gate at the end of a subagent


def finish(hook, agent_id, message):
    """What the gate says when a subagent wants to stop."""
    data = {
        "agent_id": agent_id, "agent_type": ANALYST,
        "last_assistant_message": message,
    }
    return asyncio.run(hook(data, None, None))


@pytest.fixture(name="gate_and_log")
def gate_fixture():
    log = []
    matcher, = build_options(3, log).hooks["SubagentStop"]
    return matcher, log


def test_the_gate_lets_a_good_report_pass(gate_and_log, records, as_report):
    matcher, log = gate_and_log
    assert finish(matcher.hooks[0], "a", as_report(records[ANALYST])) == {}
    entry, = log
    assert entry["subagent"] == ANALYST
    assert not entry["problems"] and not entry["sent_back"]


def test_the_gate_says_what_is_wrong(gate_and_log, records, as_report):
    matcher, log = gate_and_log
    records[ANALYST][2]["value"] = 12
    report = as_report(records[ANALYST])
    answer = finish(matcher.hooks[0], "a", report)
    assert answer["decision"] == "block"
    assert "claims[2]" in answer["reason"]
    assert log[0]["sent_back"] is True
    # nobody else keeps a report that goes back
    assert log[0]["message"] == report


def test_the_gate_does_not_send_back_for_ever(gate_and_log):
    matcher, log = gate_and_log
    hook = matcher.hooks[0]
    answers = [finish(hook, "a", "no data") for _ in range(MAX_BACK + 1)]
    assert [bool(one) for one in answers] == [True] * MAX_BACK + [False]
    assert log[-1]["problems"] and not log[-1]["sent_back"]
    assert finish(hook, "b", "no data")  # another subagent counts alone


# What the prompts say


@pytest.mark.parametrize("name", RESEARCHERS)
def test_the_prompt_of_a_researcher_holds_the_schema(name):
    assert json_objects(PIPELINE[name].prompt)[0] == REPORT_SCHEMA


def test_the_writer_can_look_up_nothing():
    assert PIPELINE[WRITER].tools == []


def test_the_example_of_the_writer_gives_no_answer_away():
    prompt = PIPELINE[WRITER].prompt
    for name in ("Alder", "Harbor", "Lotus"):
        assert name not in prompt


# The way of a claim through a run


@pytest.fixture(name="whole_run")
def whole_run_fixture(records, as_report, written, prepared_run):
    """A run in which no claim gets lost. Its parts can be changed."""

    def whole_run(prompt=None, final=None, gate_log=()):
        first, second = (as_report(records[one]) for one in RESEARCHERS)
        claims = claims_in(first + second)
        return prepared_run(
            3,
            [
                (ANALYST, "p", "m1", 1.0, 5.0, first),
                (SEARCHER, "p", "m1", 1.5, 4.0, second),
                (WRITER, prompt or first + second, "m2", 6.0, 9.0, "w"),
            ],
            written(claims) if final is None else final,
            gate_log,
        )

    return whole_run


EMPTY = (
    "claims that the prompt of report-writer lacks",
    "claims that the final report lacks",
    "claims in the wrong part of the report",
    "gaps that the report does not name",
)


def test_a_run_that_loses_nothing(whole_run):
    checks = claim_checks(whole_run())
    assert len(checks["claims with their source"]) == 9
    assert all(checks[label] == [] for label in EMPTY)


def test_a_claim_that_the_coordinator_dropped_is_found(whole_run, records):
    short = [one for one in records[ANALYST] if one["value"] != 10]
    prompt = json.dumps({"all": {"a": short, "b": records[SEARCHER]}})
    checks = claim_checks(whole_run(prompt=prompt))
    assert checks[EMPTY[0]] == [
        "Harbor Dock, delivery time: 10 days "
        "(harbor_dock_terms.md, 2026-11-10)"
    ]


def test_a_claim_that_the_coordinator_changed_is_found(whole_run, records):
    records[ANALYST][3]["source"]["basis"] = "a price"
    prompt = json.dumps(records)
    records[ANALYST][3]["source"]["basis"] = "supply terms of the supplier"
    assert len(claim_checks(whole_run(prompt=prompt))[EMPTY[0]]) == 1


def test_a_line_without_its_source_is_found(whole_run):
    run = whole_run()
    final = run["messages"][-1]["result"]
    run["messages"][-1]["result"] = final.replace(
        "17 days: docking_station_delivery_survey.md, ", "17 days: a survey, "
    )
    assert len(claim_checks(run)[EMPTY[1]]) == 1


def test_a_tool_that_the_coordinator_called_itself_is_counted(whole_run):
    label = "tools that the coordinator called itself"
    run = whole_run()
    assert claim_checks(run)[label] == []
    name = "mcp__research__read_web_page"
    block = {"type": "ToolUseBlock", "id": "x", "name": name, "input": {}}
    own = {"at": 2.0, "type": "AssistantMessage", "content": [block]}
    inside = {**own, "parent_tool_use_id": "call-1"}
    run["messages"][1:1] = [own, inside]
    assert claim_checks(run)[label] == [name]


def test_the_gate_log_is_a_part_of_the_checks(whole_run):
    log = [
        {"subagent": ANALYST, "problems": ["one", "two"], "sent_back": True},
        {"subagent": ANALYST, "problems": ["two"], "sent_back": False},
        {"subagent": SEARCHER, "problems": [], "sent_back": False},
    ]
    checks = claim_checks(whole_run(gate_log=log))
    assert checks["problems that the gate sent back"] == [
        f"{ANALYST}: one", f"{ANALYST}: two",
    ]
    assert checks["problems that passed the gate"] == [f"{ANALYST}: two"]


def test_a_claim_with_a_wrong_unit_is_no_claim(records, as_report):
    records[ANALYST][0]["unit"] = "USD"
    assert len(claims_in(as_report(records[ANALYST]))) == 5


def test_one_claim_of_two_reports_counts_one_time(
    records, as_report, prepared_run
):
    text = as_report(records[ANALYST])
    calls = [(ANALYST, "p", "m", 1.0, 2.0, text)] * 2
    assert len(claims_of(prepared_run(3, calls))) == 6

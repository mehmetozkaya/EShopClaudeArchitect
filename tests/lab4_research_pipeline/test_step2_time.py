"""Step 2: two calls in one response, and the time that this saves."""

import pytest

from eshopclaude.lab4_research_pipeline.coordinator import (
    IN_ONE_RESPONSE,
    ONE_AFTER_THE_OTHER,
    coordinator_prompt,
)
from eshopclaude.lab4_research_pipeline.follow import (
    researchers,
    run_lines,
    subagent_runs,
    times,
)

ANALYST, SEARCHER = "document-analyst", "web-searcher"


@pytest.fixture(name="parallel")
def parallel_fixture(prepared_run):
    return prepared_run(1, [
        (ANALYST, "p", "msg-1", 2.0, 12.0, "r"),
        (SEARCHER, "p", "msg-1", 4.0, 11.0, "r"),
    ])


@pytest.fixture(name="in_turn")
def in_turn_fixture(prepared_run):
    return prepared_run(2, [
        (ANALYST, "p", "msg-1", 2.0, 12.0, "r"),
        (SEARCHER, "p", "msg-2", 15.0, 22.0, "r"),
    ])


def test_in_parallel_the_slowest_one_counts(parallel):
    measured = times(researchers(parallel))
    assert measured.together == pytest.approx(10.0)
    assert measured.alone == pytest.approx(17.0)


def test_one_after_the_other_the_times_add_up(in_turn):
    measured = times(researchers(in_turn))
    # 10 and 7 seconds of work, and 3 seconds of the coordinator between
    assert measured.together == pytest.approx(20.0)
    assert measured.alone == pytest.approx(17.0)


def test_one_response_starts_both(parallel, in_turn):
    assert times(researchers(parallel)).one_response is True
    assert times(researchers(in_turn)).one_response is False


def test_the_last_report_can_come_from_the_first_subagent(prepared_run):
    run = prepared_run(1, [
        (ANALYST, "p", "msg-1", 0.0, 30.0, "r"),
        (SEARCHER, "p", "msg-1", 1.0, 5.0, "r"),
    ])
    assert times(researchers(run)).together == pytest.approx(30.0)


def test_one_subagent_alone_is_not_parallel(prepared_run):
    run = prepared_run(1, [(ANALYST, "p", "msg-1", 0.0, 3.0, "r")])
    assert times(researchers(run)).one_response is False


def test_the_lines_for_a_reader_start_at_zero(parallel):
    lines = run_lines(parallel)
    assert lines[0].split() == [ANALYST, "0.0", "s", "to", "10.0", "s"]
    assert lines[1].split() == [SEARCHER, "2.0", "s", "to", "9.0", "s"]
    assert "  started in one response: yes" in lines


def test_a_call_inside_a_subagent_is_not_the_coordinator_s(prepared_run):
    run = prepared_run(1, [(ANALYST, "p", "msg-1", 0.0, 3.0, "r")] * 2)
    run["messages"][1]["parent_tool_use_id"] = "call-0"
    assert len(subagent_runs(run)) == 1


def test_the_report_comes_without_the_frame_of_claude_code(parallel):
    assert [one.report for one in subagent_runs(parallel)] == ["r", "r"]


def test_one_sentence_makes_the_difference():
    first, second = coordinator_prompt(1), coordinator_prompt(2)
    assert second == first.replace(IN_ONE_RESPONSE, ONE_AFTER_THE_OTHER)
    assert first != second
    for step in (3, 4, 5):
        assert IN_ONE_RESPONSE in coordinator_prompt(step)

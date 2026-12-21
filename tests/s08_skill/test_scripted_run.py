"""The script of the run of the skill, without Claude Code."""

from eshopclaude.s06_reviewer_subagent.stand_in_api import MAIN
from eshopclaude.s08_skill import scripted_run as runs


def test_two_runs_differ_only_in_the_field_disallowed_tools() -> None:
    first, second = runs.RUNS
    assert first["messages"] == second["messages"] == [
        runs.FIRST, runs.SECOND]
    assert first["allowed"] == second["allowed"]
    assert "Write" in first["allowed"]
    assert (first["drop_disallowed"], second["drop_disallowed"]) == (
        False, True)


def test_the_subagent_is_told_apart_by_the_text_of_the_skill() -> None:
    stand_in = runs.SkillStandIn(runs.scripts())
    skill = {"messages": [{"role": "user", "content": runs.SKILL_HEADING}]}
    other = {"messages": [{"role": "user", "content": "Hello."}],
             "tools": [{"name": "Agent"}]}
    assert stand_in.who_asks(skill) == runs.SUBAGENT
    assert stand_in.who_asks(other) == MAIN


def test_the_script_of_the_subagent_tries_one_write() -> None:
    steps = runs.scripts()[runs.SUBAGENT]
    names = [one.get("name") for one in steps if one["type"] == "tool_use"]
    assert names == ["Read", "Read", "Write"]
    assert steps[-1]["text"] == runs.MAP


def test_the_run_names_no_search_tool() -> None:
    assert runs.ALLOWED == ["Write"]
    for spec in runs.RUNS:
        assert spec["allowed"] == runs.ALLOWED

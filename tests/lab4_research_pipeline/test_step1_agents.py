"""Step 1: a coordinator that may start two subagents, and only these."""

from fnmatch import fnmatch

import pytest

from eshopclaude.lab4_research_pipeline.agents import RESEARCHERS
from eshopclaude.lab4_research_pipeline.coordinator import (
    BUDGET,
    MAX_TURNS,
    build_options,
    coordinator_prompt,
)
from eshopclaude.lab4_research_pipeline.sources import (
    LAB_TOOLS,
    lab_server,
)
from eshopclaude.s04_coordinators.agents import DOCUMENT_ANALYST
from eshopclaude.settings import MODEL

STEPS = (1, 2, 3, 4, 5)
TOOL_NAMES = {f"mcp__research__{one.name}" for one in LAB_TOOLS}


def allowed(tool, options):
    """True when an entry of allowed_tools names the tool, or its server."""
    return any(
        fnmatch(tool, entry) or tool.startswith(f"{entry}__")
        for entry in options.allowed_tools
    )


@pytest.mark.parametrize("step", STEPS)
def test_the_coordinator_may_start_subagents(step):
    options = build_options(step)
    assert options.tools == ["Agent"]  # "Task" in the exam guide
    assert allowed("Agent", options)
    assert options.permission_mode == "dontAsk"


@pytest.mark.parametrize("step", STEPS)
def test_the_tools_of_the_subagents_are_there_and_may_run(step):
    options = build_options(step)
    assert options.mcp_servers == {"research": lab_server}
    for agent in options.agents.values():
        for tool in agent.tools:
            assert tool in TOOL_NAMES
            assert allowed(tool, options), tool


def test_every_tool_has_a_subagent_that_uses_it():
    used = {tool for one in RESEARCHERS.values() for tool in one.tools}
    assert used == TOOL_NAMES


def test_the_gate_stands_behind_the_researchers_from_step_3_on():
    for step in STEPS:
        hooks = build_options(step).hooks or {}
        matchers = [one.matcher for one in hooks.get("SubagentStop", [])]
        both = "document-analyst|web-searcher"
        assert matchers == ([] if step < 3 else [both])


def test_the_first_steps_have_two_subagents():
    for step in (1, 2):
        agents = build_options(step).agents
        assert sorted(agents) == ["document-analyst", "web-searcher"]


def test_the_later_steps_have_one_more_that_writes():
    for step in (3, 4, 5):
        assert sorted(build_options(step).agents) == [
            "document-analyst", "report-writer", "web-searcher",
        ]


def test_only_the_subagents_of_the_lab_can_start():
    options = build_options(1)
    assert options.env["CLAUDE_AGENT_SDK_DISABLE_BUILTIN_AGENTS"] == "1"
    assert "Agent(fork)" in options.disallowed_tools


def test_the_coordinator_waits_for_its_subagents():
    env = build_options(1).env
    assert env["CLAUDE_CODE_DISABLE_BACKGROUND_TASKS"] == "1"


def test_a_run_has_a_limit_for_its_turns_and_its_money():
    options = build_options(1)
    assert options.max_turns == MAX_TURNS
    assert options.max_budget_usd == BUDGET <= 1


def test_nothing_of_this_computer_reaches_the_run():
    assert build_options(1).setting_sources == []


def test_the_coordinator_uses_the_model_of_the_settings():
    assert build_options(1).model == MODEL


@pytest.mark.parametrize("step", STEPS)
def test_each_step_has_its_own_prompt(step):
    assert build_options(step).system_prompt == coordinator_prompt(step)


def test_the_coordinator_answers_first_and_later_the_writer():
    for step in STEPS:
        prompt = coordinator_prompt(step)
        assert ("answer the catalog team yourself" in prompt) == (step < 3)
        assert ("start report-writer" in prompt) == (step >= 3)


def test_each_subagent_has_the_tools_of_its_role():
    assert RESEARCHERS["document-analyst"] is DOCUMENT_ANALYST
    tools = [set(agent.tools) for agent in RESEARCHERS.values()]
    assert not tools[0] & tools[1]
    for agent in RESEARCHERS.values():
        assert agent.description and agent.prompt
        assert "Agent" not in agent.tools  # no subagents of its own


def test_no_prompt_lets_a_model_choose_between_two_values():
    for prompt in (
        coordinator_prompt(5),
        build_options(5).agents["report-writer"].prompt,
    ):
        assert "never choose between" in " ".join(prompt.split())


def test_a_subagent_gets_what_it_needs_in_its_prompt():
    prompt = " ".join(coordinator_prompt(1).split())
    assert "a prompt that it can work from alone" in prompt
    assert "nothing of this conversation" in prompt

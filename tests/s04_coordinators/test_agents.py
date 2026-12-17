"""Tests of the agent definitions and the coordinator options.

They call no model: they read the configuration.
"""

from eshopclaude.s04_coordinators.agents import (
    AGENTS,
    CATALOG_SEARCHER,
    DOCUMENT_ANALYST,
)
from eshopclaude.s04_coordinators.coordinator import (
    COORDINATOR_PROMPT,
    SUBAGENT_TOOL,
    build_options,
)
from eshopclaude.s04_coordinators.research_tools import (
    list_supplier_documents_tool,
    read_supplier_document_tool,
    search_catalog_tool,
)

SERVER_TOOLS = {
    f"mcp__research__{tool.name}"
    for tool in [
        search_catalog_tool,
        list_supplier_documents_tool,
        read_supplier_document_tool,
    ]
}


def test_each_definition_has_a_description_a_prompt_and_tools():
    for definition in AGENTS.values():
        assert definition.description.strip()
        assert definition.prompt.strip()
        assert definition.tools


def test_each_subagent_has_only_the_tools_of_its_role():
    assert CATALOG_SEARCHER.tools == ["mcp__research__search_catalog"]
    assert DOCUMENT_ANALYST.tools == [
        "mcp__research__list_supplier_documents",
        "mcp__research__read_supplier_document",
    ]
    shared = set(CATALOG_SEARCHER.tools) & set(DOCUMENT_ANALYST.tools)
    assert shared == set()


def test_every_tool_of_a_definition_is_a_tool_of_the_server():
    for definition in AGENTS.values():
        assert set(definition.tools) <= SERVER_TOOLS


def test_no_subagent_can_start_a_subagent():
    for definition in AGENTS.values():
        assert "Agent" not in definition.tools
        assert "Task" not in definition.tools


def test_the_options_hold_the_two_kinds_of_subagent_that_we_define():
    options = build_options()
    assert sorted(options.agents) == [
        "catalog-searcher",
        "document-analyst",
    ]
    assert options.system_prompt == COORDINATOR_PROMPT


def test_the_tool_that_starts_subagents_is_there_and_is_allowed():
    options = build_options()
    assert SUBAGENT_TOOL == "Agent"
    assert options.tools == ["Agent"]
    assert "Agent" in options.allowed_tools
    assert "mcp__research__*" in options.allowed_tools
    assert options.permission_mode == "dontAsk"


def test_the_options_hold_one_server_a_turn_limit_and_the_wait():
    options = build_options()
    assert sorted(options.mcp_servers) == ["research"]
    assert options.max_turns == 12
    assert build_options(3).max_turns == 3
    assert options.env == {"CLAUDE_CODE_DISABLE_BACKGROUND_TASKS": "1"}


def test_the_options_load_no_settings_of_the_computer():
    assert build_options().setting_sources == []

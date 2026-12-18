"""Tests of the tool descriptions: a checklist that we can run.

No test can say which tool a model will choose. These tests check
what a description holds, by the list of the exam guide and of the
documentation: what the tool does, when to use it, what it takes with
an example, what it returns, and when to use the other tool.
"""

import re

import pytest

from eshopclaude.s06_tool_design import support_tools
from eshopclaude.s06_tool_design.support_tools import (
    DESCRIPTIONS,
    ONE_LINE,
    SCHEMAS,
    SUPPORT_TOOLS,
)

NAMES = ["get_customer", "lookup_order", "process_refund", "escalate_to_human"]
# For each tool: the tool that is easy to confuse with it.
NEIGHBOUR = {
    "get_customer": "lookup_order",
    "lookup_order": "get_customer",
    "process_refund": "escalate_to_human",
    "escalate_to_human": "lookup_order",
}
EXAMPLE_INPUT = {
    "get_customer": "anna.keller@example.com",
    "lookup_order": "5004",
    "process_refund": "59.00",
    "escalate_to_human": "buyer-1002",
}


def sentences(text: str) -> list[str]:
    """The sentences of a description. An address is not an end."""
    return [part for part in re.split(r"(?<=[.:]) (?=[A-Z])", text) if part]


def test_the_server_registers_the_full_descriptions() -> None:
    assert [tool.name for tool in SUPPORT_TOOLS] == NAMES
    for tool in SUPPORT_TOOLS:
        assert tool.description == DESCRIPTIONS[tool.name]
        assert tool.description != ONE_LINE[tool.name]
        assert tool.input_schema == SCHEMAS[tool.name]


@pytest.mark.parametrize("name", NAMES)
def test_a_full_description_has_at_least_four_sentences(name) -> None:
    assert len(sentences(DESCRIPTIONS[name])) >= 4
    assert len(sentences(ONE_LINE[name])) == 1


@pytest.mark.parametrize("name", NAMES)
def test_a_full_description_says_when_to_use_the_tool(name) -> None:
    assert "Use it" in DESCRIPTIONS[name]


@pytest.mark.parametrize("name", NAMES)
def test_a_full_description_says_what_the_tool_takes_and_returns(
    name,
) -> None:
    text = DESCRIPTIONS[name]
    assert "Input:" in text
    assert EXAMPLE_INPUT[name] in text  # an example of the format
    assert "It returns" in text


@pytest.mark.parametrize("name", NAMES)
def test_a_full_description_draws_the_line_to_its_neighbour(name) -> None:
    """The boundary: what this tool does not do, and which one does."""
    text = DESCRIPTIONS[name]
    assert re.search(r"It does not|Do not use it", text)
    assert f"use {NEIGHBOUR[name]}" in text or (
        f"that {NEIGHBOUR[name]}" in text
    )


def test_the_description_of_get_customer_names_the_empty_result() -> None:
    text = DESCRIPTIONS["get_customer"]
    assert "empty list" in text and "not an error" in text
    assert "found=false" in text


def test_the_one_line_versions_of_the_confusing_pair_differ_in_one_word(
) -> None:
    """The anti-pattern that the guide names: near-identical texts."""
    first = ONE_LINE["get_customer"].split()
    second = ONE_LINE["lookup_order"].split()
    assert len(first) == len(second)
    differ = [a for a, b in zip(first, second) if a != b]
    assert len(differ) == 1


@pytest.mark.parametrize("name", NAMES)
def test_every_parameter_has_a_description(name) -> None:
    schema = SCHEMAS[name]
    assert schema["type"] == "object"
    assert set(schema["required"]) == set(schema["properties"])
    for parameter in schema["properties"].values():
        assert len(parameter["description"]) > 20


def test_the_tools_keep_the_names_of_the_guide_scenario() -> None:
    assert set(DESCRIPTIONS) == set(ONE_LINE) == set(NAMES)
    assert support_tools.SERVER_NAME == "ordering"

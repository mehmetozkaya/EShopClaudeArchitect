"""Tests of the error builder: one shape for every failed tool call."""

import json

import pytest

from eshopclaude.s06_tool_design.tool_errors import (
    BUSINESS,
    CATEGORIES,
    PERMISSION,
    TRANSIENT,
    VALIDATION,
    error_fields,
    is_error,
    result_json,
    text_result,
    tool_error,
    uniform_error,
)


def test_the_guide_names_four_kinds_of_failure() -> None:
    assert CATEGORIES == (TRANSIENT, VALIDATION, BUSINESS, PERMISSION)


@pytest.mark.parametrize("category", CATEGORIES)
def test_an_error_result_has_the_flag_and_three_fields(category) -> None:
    result = tool_error(category, "What happened, and what to do.")
    assert result["is_error"] is True  # the MCP flag, as Python writes it
    assert "isError" not in result  # that spelling is for TypeScript
    assert [block["type"] for block in result["content"]] == ["text"]
    error = json.loads(result["content"][0]["text"])
    assert error == {
        "errorCategory": category,
        "isRetryable": False,
        "message": "What happened, and what to do.",
    }


def test_only_a_transient_error_can_be_retryable() -> None:
    again = tool_error(TRANSIENT, "Try again.", retryable=True)
    assert result_json(again)["isRetryable"] is True
    for category in (VALIDATION, BUSINESS, PERMISSION):
        with pytest.raises(ValueError):
            tool_error(category, "No.", retryable=True)


def test_an_unknown_category_is_refused() -> None:
    with pytest.raises(ValueError):
        tool_error("unknown", "No such kind.")


def test_a_business_error_can_carry_a_text_for_the_customer() -> None:
    result = tool_error(
        BUSINESS,
        "The policy says no.",
        customer_message="We cannot refund this order.",
        policyPoint=2,
    )
    error = result_json(result)
    assert error["customerMessage"] == "We cannot refund this order."
    assert error["policyPoint"] == 2
    assert error["isRetryable"] is False
    plain = result_json(tool_error(BUSINESS, "The policy says no."))
    assert "customerMessage" not in plain


def test_a_result_without_the_flag_is_not_an_error() -> None:
    empty = text_result({"found": True, "orderIds": []})
    assert "is_error" not in empty
    assert is_error(empty) is False
    assert result_json(empty) == {"found": True, "orderIds": []}


def test_a_uniform_error_gives_the_agent_nothing_to_choose_from() -> None:
    """The anti-pattern: a timeout and a policy rule read the same."""
    result = uniform_error()
    assert is_error(result) is True
    text = result_json(result)
    assert isinstance(text, str)  # no JSON: no category, no retry flag
    for name in ("errorCategory", "isRetryable", "transient", "business"):
        assert name not in text


def test_the_fields_of_an_error_are_found_also_behind_other_words() -> None:
    result = tool_error(BUSINESS, "The policy says no.", policyPoint=1)
    text = result["content"][0]["text"]
    assert error_fields(text)["errorCategory"] == "business"
    wrapped = error_fields(f"Tool error: {text} (end)")
    assert wrapped == error_fields(text)
    assert error_fields("Operation failed") is None
    assert error_fields('{"found": false}') is None  # no error
    assert error_fields("Input validation error: {broken") is None
    assert error_fields(None) is None

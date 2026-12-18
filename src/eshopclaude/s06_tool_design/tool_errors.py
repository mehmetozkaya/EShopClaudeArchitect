"""Structured error results for the support tools.

A tool that fails still answers. Its result says what kind of failure
it was, whether the same call can work later, and what to do next. So
the agent can choose the right recovery, and does not have to guess.

The exam guide names four kinds of failure, and the example fields
errorCategory and isRetryable. The MCP specification has one field
for a failed tool call: isError. A Python handler of the Claude Agent
SDK writes it as "is_error".
"""

import json
from typing import Any

TRANSIENT = "transient"  # a timeout, a service that is down
VALIDATION = "validation"  # an input that is not valid
BUSINESS = "business"  # a rule of the shop says no
PERMISSION = "permission"  # this agent may not do it
CATEGORIES = (TRANSIENT, VALIDATION, BUSINESS, PERMISSION)


def tool_error(
    category: str,
    message: str,
    retryable: bool = False,
    customer_message: str | None = None,
    **details: Any,
) -> dict[str, Any]:
    """One failed tool call, as a result that the agent can act on.

    isRetryable is true only when the same call can work later. So
    only a transient error can be retryable. After a validation
    error the agent corrects the input: that is a new call.
    """
    if category not in CATEGORIES:
        raise ValueError(f"Unknown error category: {category}")
    if retryable and category != TRANSIENT:
        raise ValueError("Only a transient error can be retryable.")
    error = {
        "errorCategory": category,
        "isRetryable": retryable,
        "message": message,  # for the agent: what happened, what to do
    }
    if customer_message is not None:
        error["customerMessage"] = customer_message  # for the customer
    error.update(details)
    return {
        "content": [{"type": "text", "text": json.dumps(error)}],
        "is_error": True,  # the MCP flag isError, in a Python handler
    }


def uniform_error() -> dict[str, Any]:
    """The anti-pattern, for comparison. No tool of this section uses it.

    Every failure gets the same text. The agent cannot tell a timeout
    from a rule of the shop, so it cannot choose a recovery.
    """
    return {
        "content": [{"type": "text", "text": "Operation failed"}],
        "is_error": True,
    }


def text_result(data: Any) -> dict[str, Any]:
    """A result that is not an error: one text block of JSON."""
    return {"content": [{"type": "text", "text": json.dumps(data)}]}


def is_error(result: dict[str, Any]) -> bool:
    """True when a tool result carries the error flag."""
    return result.get("is_error") is True


def error_fields(text: Any) -> dict[str, Any] | None:
    """The fields of a structured error inside a text, or None.

    A program between the tool and the model can put words before
    the JSON of an error. So this reads from the first brace to the
    last one, and it asks for the field errorCategory.
    """
    if not isinstance(text, str):
        return None
    start, end = text.find("{"), text.rfind("}")
    if start < 0 or end < start:
        return None
    try:
        data = json.loads(text[start : end + 1])
    except ValueError:
        return None
    if isinstance(data, dict) and "errorCategory" in data:
        return data
    return None


def result_json(result: dict[str, Any]) -> Any:
    """The JSON data of a tool result, or its text when it has none."""
    text = "".join(block.get("text", "") for block in result["content"])
    try:
        return json.loads(text)
    except ValueError:
        return text

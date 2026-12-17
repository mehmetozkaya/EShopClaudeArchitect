"""One format for every tool result, before the model reads it.

Our tools do not speak one format. lookup_order returns ISO 8601
times and a status as a word. process_refund answers as a payment
service does: a Unix timestamp and a numeric status code. A hook
after the tool call turns both into ISO 8601 times and status words.
"""

import json
from datetime import datetime, timezone
from typing import Any

# The status codes of the payment service behind process_refund.
REFUND_STATUS = {1: "Refunded", 2: "Pending", 3: "Rejected"}


def result_data(tool_response: Any) -> Any:
    """The JSON data of an MCP tool result, or None when it has none."""
    text = tool_response
    if isinstance(text, dict):
        text = text.get("content")
    if isinstance(text, list):
        text = "".join(
            block.get("text", "")
            for block in text
            if isinstance(block, dict)
        )
    if not isinstance(text, str):
        return None
    try:
        return json.loads(text)
    except ValueError:
        return None


def to_iso(seconds: float) -> str:
    """A Unix timestamp as an ISO 8601 time, in UTC."""
    moment = datetime.fromtimestamp(seconds, tz=timezone.utc)
    return moment.strftime("%Y-%m-%dT%H:%M:%SZ")


def is_number(value: Any) -> bool:
    """True for an int or a float. A bool is not a number here."""
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def normalize(value: Any, key: str = "") -> Any:
    """Return the data with ISO 8601 times and status words."""
    if isinstance(value, dict):
        return {name: normalize(item, name) for name, item in value.items()}
    if isinstance(value, list):
        return [normalize(item, key) for item in value]
    if is_number(value) and key.endswith("At"):
        return to_iso(value)
    if is_number(value) and key == "status":
        return REFUND_STATUS.get(value, f"Unknown ({value})")
    return value


async def normalize_result(
    input_data: dict[str, Any], tool_use_id: str | None, context: Any
) -> dict[str, Any]:
    """After a tool call: replace the result when its format differs."""
    data = result_data(input_data["tool_response"])
    normalized = normalize(data)
    if normalized == data:
        return {}  # nothing to change: the result stays as it is
    text = json.dumps(normalized)
    return {
        "hookSpecificOutput": {
            "hookEventName": "PostToolUse",
            "updatedToolOutput": [{"type": "text", "text": text}],
        }
    }

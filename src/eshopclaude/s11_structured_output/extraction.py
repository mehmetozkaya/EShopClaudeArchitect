"""One request for one document, and the record in its answer.

The same tool goes out with two settings:

  forced_tool: the setting of the exam guide. The model must call the
    tool. Several current models refuse this setting with an error.
  auto_strict: the setting for these models. The model can choose, so
    the message asks for the tool, and the code checks that a call came
    back. strict makes the input of the call follow the schema.
"""

from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator, FormatChecker

from eshopclaude.s11_structured_output.invoice_tool import INVOICE_TOOL
from eshopclaude.settings import MODEL
from eshopclaude.shop_data import DATA_DIR

HERE = Path(__file__).resolve().parent
INVOICE_DIR = DATA_DIR / "invoices"
MAX_TOKENS = 16000  # the thinking of the model counts toward this limit
SETTINGS: dict[str, dict[str, Any]] = {
    "forced_tool": {
        "tool_choice": {"type": "tool", "name": INVOICE_TOOL["name"]},
        "strict": False,
    },
    "auto_strict": {"tool_choice": {"type": "auto"}, "strict": True},
}


class NoRecord(Exception):
    """The answer holds no complete record. It says why."""


def load_document(name: str) -> str:
    """The text of one document, by its name without the ending."""
    return (INVOICE_DIR / f"{name}.txt").read_text(encoding="utf-8")


def system_prompt() -> str:
    """The rules for the values. They stand beside the schema."""
    path = HERE / "prompts" / "extraction.md"
    return path.read_text(encoding="utf-8")


def first_message(document: str) -> str:
    """The document, and the request to use the tool."""
    return (
        f"Record this document with the tool {INVOICE_TOOL['name']}.\n\n"
        f"<document>\n{document.strip()}\n</document>"
    )


def build_request(
    message: str, setting: str, tool: dict[str, Any], system: str
) -> dict[str, Any]:
    """A request to the Messages API, with one of the two settings."""
    chosen = SETTINGS[setting]
    tool = dict(tool)
    if chosen["strict"]:
        tool["strict"] = True
    return {
        "model": MODEL,
        "max_tokens": MAX_TOKENS,
        "system": system,
        "tools": [tool],
        "tool_choice": chosen["tool_choice"],
        "messages": [{"role": "user", "content": message}],
    }


def extraction_request(document: str, setting: str) -> dict[str, Any]:
    """The request that reads one document."""
    return build_request(
        first_message(document), setting, INVOICE_TOOL, system_prompt()
    )


def record_of(response: Any) -> dict[str, Any]:
    """The record: the input of the one tool call in the answer."""
    calls = [one for one in response.content if one.type == "tool_use"]
    if response.stop_reason != "tool_use":
        # cut off, refused, or text only: do not read what is there
        raise NoRecord(f"The stop reason is {response.stop_reason}.")
    if len(calls) != 1:
        raise NoRecord(f"The answer has {len(calls)} tool calls, not one.")
    return dict(calls[0].input)


def schema_errors(record: Any, schema: dict[str, Any]) -> list[str]:
    """Where a record does not follow the schema, one line for each place."""
    validator = Draft202012Validator(schema, format_checker=FormatChecker())
    lines = []
    for error in sorted(validator.iter_errors(record), key=str):
        place = ".".join(str(step) for step in error.path) or "record"
        # for anyOf, the reasons of its branches say more than the error
        reasons = [one.message for one in error.context] or [error.message]
        lines.append(f"{place}: {', '.join(reasons)}")
    return lines

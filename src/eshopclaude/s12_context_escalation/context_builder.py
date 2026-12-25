"""Build the context of one request: facts, summary, latest messages.

The Messages API keeps no history: what a request does not hold, the
model does not know. The complete history would hold everything, and it
grows with every message. So the older messages become a summary, the
latest ones stay as they are, and the case facts stand outside both.
"""

from pathlib import Path
from typing import Any

from eshopclaude.s12_context_escalation.case_facts import CaseFacts
from eshopclaude.settings import MODEL

HERE = Path(__file__).resolve().parent
MAX_TOKENS = 16000  # the thinking of the model counts toward this limit
AT_MOST = 6  # how many of the latest messages stay as they are
ROUND = 12  # so many older messages go into the summary at a time
SUMMARY_HEAD = "# Summary of the earlier conversation"
LATEST_HEAD = "# The latest messages"

Message = dict[str, Any]


def prompt(name: str) -> str:
    """One prompt file of this example."""
    return (HERE / "prompts" / f"{name}.md").read_text(encoding="utf-8")


def from_the_customer(message: Message) -> bool:
    """True for words of the customer, and not for a tool result."""
    return message["role"] == "user" and isinstance(message["content"], str)


def split_history(
    messages: list[Message], at_most: int = AT_MOST
) -> tuple[list[Message], list[Message]]:
    """The older messages, and the latest ones.

    The window starts with words of the customer. If it started with a
    tool result, the call of this result would be cut off, and the API
    refuses such a request.
    """
    start = max(len(messages) - at_most, 0)
    while start < len(messages) and not from_the_customer(messages[start]):
        start += 1
    return messages[:start], messages[start:]


def as_lines(messages: list[Message]) -> str:
    """Messages as plain lines, for the request that sums them up."""
    lines = []
    for message in messages:
        if isinstance(message["content"], str):
            who = "Customer" if message["role"] == "user" else "Agent"
            lines.append(f"{who}: {message['content']}")
            continue
        for block in message["content"]:
            if block["type"] == "tool_use":
                lines.append(f"Tool call: {block['name']} {block['input']}")
            elif block["type"] == "tool_result":
                lines.append(f"Tool result: {block['content']}")
    return "\n".join(lines)


def summary_request(summary: str, messages: list[Message]) -> dict[str, Any]:
    """The request that puts the next messages into the summary."""
    return {
        "model": MODEL,
        "max_tokens": MAX_TOKENS,
        "system": prompt("summary"),
        "messages": [{"role": "user", "content": (
            f"<summary_so_far>\n{summary or 'none yet'}\n</summary_so_far>\n\n"
            f"<next_messages>\n{as_lines(messages)}\n</next_messages>"
        )}],
    }


def build_request(
    facts: CaseFacts | None, summary: str, latest: list[Message], question: str
) -> dict[str, Any]:
    """The request that answers the customer.

    The case facts come first, then the summary, then the latest
    messages. With facts=None the block is left out, and nothing else
    changes.
    """
    parts = [facts.to_text()] if facts else []
    parts += [f"{SUMMARY_HEAD}\n{summary}", LATEST_HEAD]
    head = {"type": "text", "text": "\n\n".join(parts)}
    messages = [*latest, {"role": "user", "content": question}]
    first = {"type": "text", "text": messages[0]["content"]}
    return {
        "model": MODEL,
        "max_tokens": MAX_TOKENS,
        "system": prompt("support"),
        "messages": [
            {"role": "user", "content": [head, first]}, *messages[1:]
        ],
    }

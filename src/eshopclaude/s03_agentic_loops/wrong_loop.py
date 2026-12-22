"""A wrong loop, for comparison: it ends at the first text.

A response can hold text and a tool call together, so text is not a
sign that the work is finished. This loop never reads stop_reason.
"""

from typing import Any, Callable

from eshopclaude.s03_agentic_loops.loop import (
    MAX_TOKENS,
    SYSTEM_PROMPT,
    LoopResult,
    tool_results,
)
from eshopclaude.s03_agentic_loops.tools import TOOLS
from eshopclaude.settings import MODEL


def run_wrong_loop(
    create_message: Callable[..., Any],
    user_message: str,
) -> LoopResult:
    """Run a loop that ends as soon as a response holds text."""
    messages = [{"role": "user", "content": user_message}]
    tool_turns = 0
    while True:
        response = create_message(
            model=MODEL,
            max_tokens=MAX_TOKENS,
            system=SYSTEM_PROMPT,
            tools=TOOLS,
            messages=messages,
        )
        messages.append({"role": "assistant", "content": response.content})
        # Wrong: text is taken as the sign that the work is finished.
        if any(block.type == "text" for block in response.content):
            return LoopResult(response, messages, tool_turns)
        messages.append({"role": "user", "content": tool_results(response)})
        tool_turns += 1

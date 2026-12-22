"""The agentic loop of the support agent, on stop_reason."""

from dataclasses import dataclass
from typing import Any, Callable

from eshopclaude.s03_agentic_loops.tools import TOOLS, run_tool
from eshopclaude.settings import MODEL

SYSTEM_PROMPT = (
    "You are the support agent of the EShopClaude online shop. "
    "Verify the customer with get_customer before you look up an "
    "order. Answer only from the results of your tools. Be brief."
)
MAX_TOKENS = 16000  # the thinking of the model counts toward this limit


@dataclass
class LoopResult:
    """The end of a loop: the last response and the full history."""

    response: Any
    messages: list[dict[str, Any]]
    tool_turns: int

    @property
    def completed(self) -> bool:
        """True only when the model ended its turn."""
        return self.response.stop_reason == "end_turn"

    @property
    def answer(self) -> str:
        """The text of the text blocks of the last response, joined."""
        return "\n".join(
            block.text
            for block in self.response.content
            if block.type == "text"
        )


class LoopLimitReached(Exception):
    """The safety limit of tool turns was reached."""

    def __init__(self, max_tool_turns: int) -> None:
        super().__init__(
            f"The safety limit of {max_tool_turns} tool turns was reached."
        )


def run_support_loop(
    create_message: Callable[..., Any],
    user_message: str,
    max_tool_turns: int = 10,
) -> LoopResult:
    """Run the agentic loop until the model stops asking for tools."""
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
        if response.stop_reason != "tool_use":
            return LoopResult(response, messages, tool_turns)
        if tool_turns == max_tool_turns:
            # A safety limit. It is not the way a loop ends.
            raise LoopLimitReached(max_tool_turns)
        messages.append({"role": "user", "content": tool_results(response)})
        tool_turns += 1


def tool_results(response: Any) -> list[dict[str, Any]]:
    """One tool_result block for each tool_use block of the response."""
    return [
        tool_result(block)
        for block in response.content
        if block.type == "tool_use"
    ]


def tool_result(block: Any) -> dict[str, Any]:
    """Run one tool. A tool that fails gets its tool_result too."""
    result = {"type": "tool_result", "tool_use_id": block.id}
    try:
        result["content"] = run_tool(block.name, block.input)
    except Exception as error:
        # Section 6 of the course gives such errors a structure.
        result["content"] = f"The tool failed: {error}"
        result["is_error"] = True
    return result

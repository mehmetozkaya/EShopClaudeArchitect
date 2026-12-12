"""The support agent as one agent of the Claude Agent SDK.

The loop is built in: one query() call lets the agent take as many
turns as it needs. It has the same system prompt as the loop.
"""

from typing import Any

from claude_agent_sdk import ClaudeAgentOptions, query

from eshopclaude.s03_agentic_loops.loop import SYSTEM_PROMPT
from eshopclaude.s03_agentic_loops.sdk_tools import (
    SERVER_NAME,
    ordering_server,
)

ALLOWED_TOOLS = [
    "mcp__ordering__get_customer",
    "mcp__ordering__lookup_order",
]
MAX_TURNS = 8


def build_options(max_turns: int = MAX_TURNS) -> ClaudeAgentOptions:
    """The configuration of the support agent."""
    return ClaudeAgentOptions(
        system_prompt=SYSTEM_PROMPT,
        mcp_servers={SERVER_NAME: ordering_server},
        tools=[],  # no built-in tool: only the tools of our server
        allowed_tools=ALLOWED_TOOLS,  # these run without a prompt
        permission_mode="dontAsk",  # never ask: deny what is not allowed
        max_turns=max_turns,  # a safety limit, not the way a run ends
    )


async def run_support_agent(
    question: str, max_turns: int = MAX_TURNS
) -> tuple[list[Any], str | None]:
    """Run the agent. Return its messages and the error text, if any."""
    messages: list[Any] = []
    try:
        options = build_options(max_turns)
        async for message in query(prompt=question, options=options):
            messages.append(message)
    except Exception as error:  # query() raises after an error result
        return messages, str(error)
    return messages, None

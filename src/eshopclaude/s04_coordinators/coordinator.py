"""The research coordinator: one agent that delegates to subagents.

The coordinator splits the question, starts the subagents and writes
the answer. Each subagent works in its own context and sees only the
prompt that the coordinator writes for it.
"""

from typing import Any

from claude_agent_sdk import ClaudeAgentOptions, query

from eshopclaude.s04_coordinators.agents import AGENTS
from eshopclaude.s04_coordinators.research_tools import (
    SERVER_NAME,
    research_server,
)

COORDINATOR_PROMPT = """\
You are the research coordinator of the EShopClaude catalog team.
You answer one research question with the help of your subagents.

What a good run looks like:
- Every part of the question has one subagent that owns it, and no
  two subagents do the same work.
- Only the subagents that the question needs are started. When it
  needs more than one, they start in one response, in parallel.
- Each subagent gets a prompt that it can work from alone: the goal,
  what a good result looks like, the format of the report, and what
  is out of scope. A subagent sees only this prompt.
- The subagents search and read. You delegate, and you do not search
  or read documents yourself.
- The answer to the catalog team has at most 150 words, and it names
  the document behind every supplier fact.
"""

# The exam guide calls this tool "Task". Today its name is "Agent".
SUBAGENT_TOOL = "Agent"
ALLOWED_TOOLS = [SUBAGENT_TOOL, "mcp__research__*"]
MAX_TURNS = 12


def build_options(max_turns: int = MAX_TURNS) -> ClaudeAgentOptions:
    """The configuration of the research coordinator."""
    return ClaudeAgentOptions(
        system_prompt=COORDINATOR_PROMPT,
        agents=AGENTS,  # the two kinds of subagent that we define
        mcp_servers={SERVER_NAME: research_server},
        tools=[SUBAGENT_TOOL],  # one built-in tool: start a subagent
        allowed_tools=ALLOWED_TOOLS,  # these run without a prompt
        permission_mode="dontAsk",  # never ask: deny what is not allowed
        max_turns=max_turns,  # a safety limit, not the way a run ends
        setting_sources=[],  # no settings, no CLAUDE.md of this computer
        # wait for each subagent: its report comes back as the result
        env={"CLAUDE_CODE_DISABLE_BACKGROUND_TASKS": "1"},
    )


async def run_coordinator(
    question: str, max_turns: int = MAX_TURNS
) -> tuple[list[Any], str | None]:
    """Run the coordinator. Return its messages and the error text."""
    messages: list[Any] = []
    try:
        options = build_options(max_turns)
        async for message in query(prompt=question, options=options):
            messages.append(message)
    except Exception as error:  # query() raises after an error result
        return messages, str(error)
    return messages, None

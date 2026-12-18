"""The support agent with its designed tools, in the Claude Agent SDK.

The agent of Section 5 keeps its hooks: the refund gate, the limit
and the one format for tool results. This section changes its tools:
full descriptions, and a structured error for each kind of failure.
"""

from claude_agent_sdk import ClaudeAgentOptions

from eshopclaude.s03_agentic_loops.sdk_tools import SERVER_NAME
from eshopclaude.s05_workflow_control.refund_hooks import RefundGate
from eshopclaude.s05_workflow_control.support_agent import (
    ALLOWED_TOOLS,
    MAX_TURNS,
    build_hooks,
)
from eshopclaude.s06_tool_design.support_tools import support_server

SYSTEM_PROMPT = (
    "You are the support agent of the EShopClaude online shop. "
    "Verify the customer with get_customer before you look up an "
    "order or refund one. Answer only from the results of your "
    "tools. When a tool call is denied, read the reason and follow "
    "it. When a tool returns an error, read its message and follow "
    "it: call the tool again with the same input only when "
    "isRetryable is true. Be brief."
)


def build_options(
    system_prompt: str = SYSTEM_PROMPT, max_turns: int = MAX_TURNS
) -> ClaudeAgentOptions:
    """The configuration of the support agent, with the new tools."""
    return ClaudeAgentOptions(
        system_prompt=system_prompt,
        mcp_servers={SERVER_NAME: support_server},  # the designed tools
        tools=[],  # no built-in tool: only the tools of our server
        allowed_tools=ALLOWED_TOOLS,  # these run without a prompt
        permission_mode="dontAsk",  # never ask: deny what is not allowed
        hooks=build_hooks(RefundGate()),  # the rules of Section 5 stay
        max_turns=max_turns,  # a safety limit, not the way a run ends
        setting_sources=[],  # no settings, no hooks of this computer
        # Four tools: load every tool definition at the start, so the
        # model reads each description before it chooses a tool.
        env={"ENABLE_TOOL_SEARCH": "false"},
    )

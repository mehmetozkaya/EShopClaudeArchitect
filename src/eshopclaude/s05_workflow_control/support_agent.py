"""The support agent with its refund rules, in the Claude Agent SDK.

The agent of Section 3 gets two more tools, and three hooks. The
hooks are registered in the options, beside the tools.
"""

from typing import Any

from claude_agent_sdk import ClaudeAgentOptions, HookMatcher, query

from eshopclaude.s03_agentic_loops.sdk_tools import SERVER_NAME
from eshopclaude.s05_workflow_control.refund_hooks import (
    CUSTOMER_TOOL,
    REFUND_TOOL,
    RefundGate,
    limit_refund,
)
from eshopclaude.s05_workflow_control.refund_tools import support_server
from eshopclaude.s05_workflow_control.result_format import normalize_result

SYSTEM_PROMPT = (
    "You are the support agent of the EShopClaude online shop. "
    "Verify the customer with get_customer before you look up an "
    "order or refund one. Answer only from the results of your "
    "tools. When a tool call is denied, read the reason and follow "
    "it. Be brief."
)
ALLOWED_TOOLS = [
    "mcp__ordering__get_customer",
    "mcp__ordering__lookup_order",
    "mcp__ordering__process_refund",
    "mcp__ordering__escalate_to_human",
]
EVERY_ORDERING_TOOL = "mcp__ordering__.*"
MAX_TURNS = 10


def build_hooks(gate: RefundGate) -> dict[str, list[HookMatcher]]:
    """Which hook runs for which tool, before and after its call."""
    return {
        "PreToolUse": [
            HookMatcher(
                matcher=REFUND_TOOL,
                hooks=[gate.require_customer, limit_refund],
                on_failure="block",  # a hook that fails blocks the call
            ),
        ],
        "PostToolUse": [
            HookMatcher(
                matcher=CUSTOMER_TOOL, hooks=[gate.remember_customer]
            ),
            HookMatcher(
                matcher=EVERY_ORDERING_TOOL, hooks=[normalize_result]
            ),
        ],
    }


def build_options(
    system_prompt: str = SYSTEM_PROMPT, max_turns: int = MAX_TURNS
) -> ClaudeAgentOptions:
    """The configuration of the support agent, with its hooks."""
    return ClaudeAgentOptions(
        system_prompt=system_prompt,
        mcp_servers={SERVER_NAME: support_server},
        tools=[],  # no built-in tool: only the tools of our server
        allowed_tools=ALLOWED_TOOLS,  # these run without a prompt
        permission_mode="dontAsk",  # never ask: deny what is not allowed
        hooks=build_hooks(RefundGate()),  # the rules that must hold
        max_turns=max_turns,  # a safety limit, not the way a run ends
        setting_sources=[],  # no settings, no hooks of this computer
    )


async def run_support_agent(
    question: str, options: ClaudeAgentOptions
) -> tuple[list[Any], str | None]:
    """Run the agent. Return its messages and the error text, if any."""
    messages: list[Any] = []
    try:
        async for message in query(prompt=question, options=options):
            messages.append(message)
    except Exception as error:  # query() raises after an error result
        return messages, str(error)
    return messages, None

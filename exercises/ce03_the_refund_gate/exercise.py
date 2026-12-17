"""Coding exercise: the refund gate.

Complete the function refund_gate at the end of this file. It holds
the logic of a hook: code that runs before a tool call of the
support agent. In the lecture a hook is an async function of the
SDK. Here it is a plain function, so that it needs only the
standard library. No model is called: the tests call your function.
"""

REFUND_TOOL = "mcp__ordering__process_refund"
REFUND_LIMIT_USD = 500.00
NOT_VERIFIED = (
    "No customer is verified in this session. Call get_customer "
    "first. Then try the refund again."
)
ABOVE_LIMIT = (
    "A refund above 500.00 USD is decided by a person. Do not try "
    "it again. Call escalate_to_human with a handoff summary."
)


def deny(reason):
    """The hook output that blocks a tool call. Claude reads the reason."""
    return {
        "hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": "deny",
            "permissionDecisionReason": reason,
        }
    }


def refund_gate(hook_input, verified_customers):
    """Decide one tool call of the support agent, before it runs.

    hook_input is a dictionary with the keys "session_id",
    "tool_name" and "tool_input". For the tool process_refund,
    tool_input has the keys "order_id", "amount" and "reason".

    verified_customers is a dictionary. Its keys are session ids.
    The value is the customer ID that get_customer returned in that
    session.

    Return deny(reason) to block the call. Return {} to make no
    decision: then the call goes on.
    """
    # TODO 1: this hook decides only calls of the tool REFUND_TOOL.
    #         For every other tool, return {}.
    # TODO 2: when the session of this call has no verified
    #         customer, block the call with the reason NOT_VERIFIED.
    # TODO 3: when the amount is above REFUND_LIMIT_USD, block the
    #         call with the reason ABOVE_LIMIT.
    # TODO 4: in every other case, return {}.
    return {}

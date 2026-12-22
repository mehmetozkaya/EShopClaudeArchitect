import copy
from unittest import TestCase

from exercise import ABOVE_LIMIT, NOT_VERIFIED, REFUND_TOOL, deny, refund_gate

VERIFIED = {"session-1": "buyer-1002"}
OTHER_TOOLS = [
    "mcp__ordering__get_customer",
    "mcp__ordering__lookup_order",
    "mcp__ordering__escalate_to_human",
]


def refund_call(amount, session_id="session-1"):
    """The input of the hook before one call of process_refund."""
    return {
        "session_id": session_id,
        "tool_name": REFUND_TOOL,
        "tool_input": {
            "order_id": 5004,
            "amount": amount,
            "reason": "Arrived damaged.",
        },
    }


class Evaluate(TestCase):
    longMessage = False  # a failed test shows only its message

    def decide(self, hook_input, verified):
        try:
            output = refund_gate(
                copy.deepcopy(hook_input), copy.deepcopy(verified)
            )
        except Exception as error:
            self.fail(
                "Your function raised " + type(error).__name__ + ": "
                + str(error) + ". It must return a dictionary for "
                "every call. Only a call of process_refund has an "
                "amount: check the tool name first, and read the "
                "amount after that check."
            )
        self.assertIsInstance(
            output,
            dict,
            "Every path of the hook returns a dictionary: deny(reason) "
            "to block the call, or {} to make no decision. A hook that "
            "returns nothing counts as a hook that failed.",
        )
        return output

    def test_a_refund_without_a_verified_customer_is_blocked(self):
        self.assertEqual(
            self.decide(refund_call(78.90), {}),
            deny(NOT_VERIFIED),
            "No customer is verified in this session, so the refund "
            "must be blocked: return deny(NOT_VERIFIED). The full name "
            "of the refund tool is in REFUND_TOOL: compare with it.",
        )

    def test_the_customer_of_another_session_does_not_count(self):
        verified = {"session-2": "buyer-1003"}
        self.assertEqual(
            self.decide(refund_call(78.90), verified),
            deny(NOT_VERIFIED),
            "Look for the session of this call: "
            'hook_input["session_id"]. A customer who was verified in '
            "another session does not open the gate for this one.",
        )

    def test_a_small_refund_passes_for_a_verified_customer(self):
        self.assertEqual(
            self.decide(refund_call(78.90), VERIFIED),
            {},
            "The customer is verified and 78.90 USD is under the "
            "limit: return {}. The hook only blocks. It does not "
            'approve a call, so do not return the decision "allow".',
        )

    def test_a_refund_above_the_limit_is_blocked(self):
        self.assertEqual(
            self.decide(refund_call(677.99), VERIFIED),
            deny(ABOVE_LIMIT),
            "677.99 USD is above the limit: return deny(ABOVE_LIMIT). "
            "The reason sends the agent to escalate_to_human, so a "
            "person decides.",
        )

    def test_exactly_500_dollars_still_pass(self):
        self.assertEqual(
            self.decide(refund_call(500.00), VERIFIED),
            {},
            "The agent can refund up to 500.00 USD. Block only an "
            "amount that is above the limit: use >, not >=.",
        )

    def test_one_cent_above_the_limit_is_blocked(self):
        self.assertEqual(
            self.decide(refund_call(500.01), VERIFIED),
            deny(ABOVE_LIMIT),
            "500.01 USD is above the limit. Compare the amount with "
            "REFUND_LIMIT_USD.",
        )

    def test_the_customer_is_checked_before_the_amount(self):
        self.assertEqual(
            self.decide(refund_call(677.99), {}),
            deny(NOT_VERIFIED),
            "Check the customer first: the handoff to a person needs "
            "the ID of a verified customer. While nobody is verified, "
            "the reason is NOT_VERIFIED, whatever the amount is.",
        )

    def test_other_tools_are_never_blocked(self):
        for tool_name in OTHER_TOOLS:
            hook_input = {
                "session_id": "session-1",
                "tool_name": tool_name,
                "tool_input": {"email": "anna.keller@example.com"},
            }
            self.assertEqual(
                self.decide(hook_input, {}),
                {},
                "This hook decides only calls of process_refund. For "
                "every other tool it returns {}. A gate that blocks "
                "get_customer can never open: no customer could be "
                "verified.",
            )

    def test_the_input_of_the_hook_is_not_changed(self):
        hook_input = refund_call(78.90)
        verified = dict(VERIFIED)
        refund_gate(hook_input, verified)
        self.assertEqual(
            (hook_input, verified),
            (refund_call(78.90), VERIFIED),
            "Only read hook_input and verified_customers. Do not "
            "change them.",
        )

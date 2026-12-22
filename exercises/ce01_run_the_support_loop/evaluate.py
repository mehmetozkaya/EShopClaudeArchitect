import copy
from unittest import TestCase

from exercise import run_support_loop, run_tool

QUESTION = (
    "Where is my order 5001? My email is anna.keller@example.com."
)
EMAIL = "anna.keller@example.com"


class Script:
    """The model as a script: it returns prepared responses in order."""

    def __init__(self, responses):
        self.responses = list(responses)
        self.calls = []

    def create_message(self, messages):
        self.calls.append(copy.deepcopy(messages))
        if len(self.calls) > len(self.responses):
            raise AssertionError(
                "The loop called the model again after the last response."
            )
        return copy.deepcopy(self.responses[len(self.calls) - 1])


def text(value):
    return {"type": "text", "text": value}


def tool_use(id, name, tool_input):
    return {"type": "tool_use", "id": id, "name": name, "input": tool_input}


def response(stop_reason, *blocks):
    return {"stop_reason": stop_reason, "content": list(blocks)}


def standard_responses():
    return [
        response(
            "tool_use",
            text("I will verify your account first."),
            tool_use("toolu_1", "get_customer", {"email": EMAIL}),
        ),
        response(
            "tool_use",
            tool_use("toolu_2", "lookup_order", {"order_id": 5001}),
        ),
        response("end_turn", text("Your order 5001 was shipped.")),
    ]


def run(responses):
    script = Script(responses)
    history = run_support_loop(script.create_message, QUESTION)
    return script, history


RESULT_BLOCK = (
    'Each tool_result block has three keys: "type" is "tool_result", '
    '"tool_use_id" is the id of the tool_use block, and "content" is '
    "the text that run_tool returned."
)
LAST_RESPONSE = (
    "The last response is missing in the history. Add every response "
    "to the history before you look at its stop reason."
)


class Evaluate(TestCase):
    longMessage = False  # a failed test shows only its message

    def test_goes_on_while_the_stop_reason_is_tool_use(self):
        script, _ = run(standard_responses())
        self.assertEqual(
            len(script.calls),
            3,
            "The loop must call the model again after every response "
            "with the stop reason tool_use.",
        )

    def test_stops_on_end_turn(self):
        script, history = run([response("end_turn", text("Hello."))])
        self.assertEqual(
            len(script.calls),
            1,
            "The loop must stop when the stop reason is end_turn.",
        )
        self.assertEqual(len(history), 2, LAST_RESPONSE)

    def test_text_does_not_end_the_loop(self):
        _, history = run(standard_responses())
        self.assertGreater(
            len(history),
            2,
            "A response can hold text and a tool call together. "
            "Only the stop reason decides.",
        )

    def test_adds_the_content_of_the_assistant_unchanged(self):
        message = (
            "Add the content of every response to the history, "
            "unchanged, as an assistant message."
        )
        responses = standard_responses()
        _, history = run(responses)
        self.assertGreaterEqual(len(history), 2, message)
        self.assertEqual(
            history[1],
            {"role": "assistant", "content": responses[0]["content"]},
            message,
        )

    def test_adds_one_tool_result_for_each_tool_use(self):
        message = (
            "Add one tool_result block for each tool_use block, in the "
            "order of the calls, and all of them in one user message."
        )
        customer_input = {"email": EMAIL}
        order_input = {"order_id": 5001}
        _, history = run(
            [
                response(
                    "tool_use",
                    tool_use("toolu_a", "get_customer", customer_input),
                    tool_use("toolu_b", "lookup_order", order_input),
                ),
                response("end_turn", text("Your order 5001 was shipped.")),
            ]
        )
        self.assertGreaterEqual(len(history), 3, message)
        expected = {
            "role": "user",
            "content": [
                {
                    "type": "tool_result",
                    "tool_use_id": "toolu_a",
                    "content": run_tool("get_customer", customer_input),
                },
                {
                    "type": "tool_result",
                    "tool_use_id": "toolu_b",
                    "content": run_tool("lookup_order", order_input),
                },
            ],
        }
        self.assertEqual(history[2].get("role"), "user", message)
        blocks = history[2].get("content")
        self.assertIsInstance(blocks, list, message)
        self.assertEqual(len(blocks), 2, message)
        self.assertEqual(history[2], expected, RESULT_BLOCK)

    def test_the_model_sees_the_tool_result(self):
        message = (
            "The next call must hold the result of the tool: send the "
            "whole history, and its last message is the user message "
            "with the tool_result block."
        )
        script, _ = run(standard_responses())
        self.assertGreaterEqual(len(script.calls), 2, message)
        last = script.calls[1][-1]
        self.assertEqual(last.get("role"), "user", message)
        self.assertIsInstance(last.get("content"), list, message)
        expected = {
            "role": "user",
            "content": [
                {
                    "type": "tool_result",
                    "tool_use_id": "toolu_1",
                    "content": run_tool("get_customer", {"email": EMAIL}),
                }
            ],
        }
        self.assertEqual(last, expected, RESULT_BLOCK)

    def test_returns_the_full_history(self):
        _, history = run(standard_responses())
        self.assertEqual(
            [message["role"] for message in history],
            ["user", "assistant", "user", "assistant", "user", "assistant"],
            "Return the full history: every assistant message and every "
            "message with tool results.",
        )

    def test_another_stop_reason_ends_the_loop(self):
        script, _ = run(
            [
                response("max_tokens", text("Your order 5001 was")),
                response("end_turn", text("A second call.")),
            ]
        )
        self.assertEqual(
            len(script.calls),
            1,
            "Any stop reason other than tool_use ends the loop. "
            "Do not go on after max_tokens.",
        )

    def test_a_cut_off_tool_call_is_not_run(self):
        message = (
            "When the stop reason is max_tokens, stop, also when the "
            "content holds a tool call: the call can be cut off."
        )
        script, history = run(
            [
                response(
                    "max_tokens", tool_use("toolu_x", "lookup_order", {})
                ),
                response("end_turn", text("A second call.")),
            ]
        )
        self.assertEqual(len(script.calls), 1, message)
        self.assertEqual(len(history), 2, LAST_RESPONSE)

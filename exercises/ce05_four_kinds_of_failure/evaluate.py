import json
from unittest import TestCase

from exercise import (
    InvalidInput,
    PermissionMissing,
    PolicyViolation,
    ServiceTimeout,
    error_result,
    ok_result,
    tool_result,
)

TIMEOUT = "The order service did not answer in time."
BAD_INPUT = "order_id must be a whole number, for example 5004."
POLICY = "Order 5008 is not delivered yet. No refund before delivery."
NO_PERMISSION = "This account has no permission refunds:write."
FOUR_KINDS = [
    (ServiceTimeout, TIMEOUT, "transient", True),
    (InvalidInput, BAD_INPUT, "validation", False),
    (PolicyViolation, POLICY, "business", False),
    (PermissionMissing, NO_PERMISSION, "permission", False),
]


class Work:
    """The work of one tool call: it returns data, or it raises."""

    def __init__(self, data=None, error=None):
        self.data = data
        self.error = error
        self.calls = 0

    def __call__(self):
        self.calls += 1
        if self.error is not None:
            raise self.error
        return self.data


def fields(result):
    """The JSON of the text block of a result."""
    return json.loads(result["content"][0]["text"])


class Evaluate(TestCase):
    longMessage = False  # a failed test shows only its message

    def run_tool(self, work):
        try:
            result = tool_result(work)
        except Exception as error:
            self.fail(
                "Your function raised " + type(error).__name__ + ": "
                + str(error) + "\nA tool that fails still answers: "
                "catch each of the four exceptions of this file, and "
                "return error_result(category, retryable, message)."
            )
        self.assertIsInstance(
            result,
            dict,
            "Every path returns a result: ok_result(data), or "
            "error_result(category, retryable, message).",
        )
        return result

    def check_kind(self, kind, text, category, retryable):
        result = self.run_tool(Work(error=kind(text)))
        self.assertIs(
            result.get("is_error"),
            True,
            kind.__name__ + " is a failure: return error_result(...), "
            "so that the result carries the error flag. A failure "
            "that looks like a normal result hides the problem.",
        )
        self.assertEqual(
            (fields(result)["errorCategory"], fields(result)["isRetryable"]),
            (category, retryable),
            kind.__name__ + ' is the category "' + category + '", and '
            "isRetryable is " + str(retryable) + " for it. Only a "
            "transient error is retryable: the same call can work "
            "later. For the other three kinds the same call fails "
            "again.",
        )

    def test_data_comes_back_without_the_error_flag(self):
        self.assertEqual(
            self.run_tool(Work(data=[5003, 5004])),
            ok_result([5003, 5004]),
            "The work returned two order numbers: return "
            "ok_result(data).",
        )

    def test_an_empty_list_is_an_answer_and_not_an_error(self):
        self.assertEqual(
            self.run_tool(Work(data=[])),
            ok_result([]),
            "The service answered: this customer has no orders. That "
            "is a valid result, not a failure: return ok_result([]). "
            "Do not test the data with 'if not data'.",
        )

    def test_a_timeout_is_transient_and_retryable(self):
        self.check_kind(*FOUR_KINDS[0])

    def test_a_bad_input_is_a_validation_error(self):
        self.check_kind(*FOUR_KINDS[1])

    def test_a_policy_rule_is_a_business_error(self):
        self.check_kind(*FOUR_KINDS[2])

    def test_a_missing_permission_is_a_permission_error(self):
        self.check_kind(*FOUR_KINDS[3])

    def test_a_timeout_is_never_reported_as_an_empty_result(self):
        result = self.run_tool(Work(error=ServiceTimeout(TIMEOUT)))
        self.assertNotEqual(
            result,
            ok_result([]),
            "The service did not answer, so we do not know the orders "
            "of this customer. An empty list would tell the agent "
            "that there are none. Return the transient error.",
        )

    def test_each_error_keeps_its_own_message(self):
        for kind, text, category, retryable in FOUR_KINDS:
            result = self.run_tool(Work(error=kind(text)))
            self.assertIn(
                json.dumps(text),
                result["content"][0]["text"],
                "Use the text of the exception as the message: "
                "str(error). One text for every failure, such as "
                '"Operation failed", gives the agent nothing to '
                "choose a recovery from.",
            )
            self.assertEqual(
                result,
                error_result(category, retryable, text),
                "For " + kind.__name__ + ", return error_result with "
                "the category and the retry flag of the table, and "
                "with the text of the exception.",
            )

    def test_the_work_runs_exactly_once(self):
        for kind, text, _, _ in FOUR_KINDS:
            work = Work(error=kind(text))
            self.run_tool(work)
            self.assertEqual(
                work.calls,
                1,
                "Call work() one time, also when it fails. This "
                "function reports the failure, and the agent decides "
                "about a retry. A hidden second call could refund an "
                "order twice.",
            )

    def test_an_unknown_error_gets_no_category(self):
        work = Work(error=KeyError("customer"))
        try:
            result = tool_result(work)
        except KeyError:
            return
        except Exception as error:
            self.fail(
                "Your function turned a KeyError into "
                + type(error).__name__ + ". Catch only the four "
                "exceptions of this file."
            )
        self.fail(
            "A KeyError is a bug in the tool, and it has none of the "
            "four kinds. Your function returned " + str(result) + ". "
            "Catch only the four exceptions of this file, and no "
            "other: a bug that is reported as a transient error is "
            "tried again and again."
        )

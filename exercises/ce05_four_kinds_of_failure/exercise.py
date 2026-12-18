"""Coding exercise: four kinds of failure.

Complete the function tool_result at the end of this file. It is the
last step of a tool of the support agent: it runs the work of the
tool, and it turns what happens into the result that the agent reads.
A failure gets a structured error, so that the agent can choose the
right recovery. No model is called: the tests call your function.
"""

import json


class ServiceTimeout(Exception):
    """A service did not answer in time. The same call can work later."""


class InvalidInput(Exception):
    """The input of the tool call is not valid."""


class PolicyViolation(Exception):
    """A rule of the shop says no."""


class PermissionMissing(Exception):
    """The account of the agent may not do this."""


def ok_result(data):
    """A result that is not an error: the data as one text block."""
    return {"content": [{"type": "text", "text": json.dumps(data)}]}


def error_result(category, retryable, message):
    """A failed tool call, with the three fields that the agent reads."""
    error = {
        "errorCategory": category,
        "isRetryable": retryable,
        "message": message,
    }
    return {
        "content": [{"type": "text", "text": json.dumps(error)}],
        "is_error": True,
    }


def tool_result(work):
    """Run the work of one tool call, and return the result for the agent.

    work is a function without arguments. It asks a service of the
    shop for data. It returns the data, for example a list of order
    numbers, and this list can be empty. Or it raises one of the four
    exceptions of this file.

    Return ok_result(data) when the work returns data. Return
    error_result(category, retryable, message) for each of the four
    exceptions, with the text of the exception as the message.
    """
    # TODO 1: call work() one time. When it returns data, return
    #         ok_result(data). An empty list is data too.
    # TODO 2: ServiceTimeout is the category "transient". It is the
    #         only kind that is retryable.
    # TODO 3: InvalidInput is the category "validation".
    # TODO 4: PolicyViolation is the category "business".
    # TODO 5: PermissionMissing is the category "permission".
    # TODO 6: catch no other exception: it has none of these kinds.
    return ok_result(work())

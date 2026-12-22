"""Prove the coding exercise CE01 with the test command of the repository.

The evaluation file runs against the solution, which must pass. It
runs against the file of the student and against five wrong loops,
which must fail with the message that explains their fault.
"""

import importlib.util
import json
import sys
import unittest
from pathlib import Path

import pytest

FOLDER = (
    Path(__file__).resolve().parents[2]
    / "exercises"
    / "ce01_run_the_support_loop"
)
EVALUATE_MODULE = "ce01_evaluate"
TODO = "    # TODO 1:"
LOOP = """\
    while True:
        response = create_message(messages)
        messages.append(
            {"role": "assistant", "content": response["content"]}
        )
        if response["stop_reason"] != "tool_use":
            return messages
        results = [
            {
                "type": "tool_result",
                "tool_use_id": block["id"],
                "content": run_tool(block["name"], block["input"]),
            }
            for block in response["content"]
            if block["type"] == "tool_use"
        ]
        messages.append({"role": "user", "content": results})
"""
STOP = 'if response["stop_reason"] != "tool_use":'
SEND = '        messages.append({"role": "user", "content": results})\n'
# For each wrong loop: its code, and the messages that the student reads.
WRONG_LOOPS = {
    "it_goes_on_until_end_turn": (
        LOOP.replace(STOP, 'if response["stop_reason"] == "end_turn":'),
        ["Do not go on after max_tokens.", "the call can be cut off."],
    ),
    "it_ends_at_the_first_text": (
        LOOP.replace(
            STOP,
            'if any(b["type"] == "text" for b in response["content"]):',
        ),
        ["Only the stop reason decides."],
    ),
    "it_sends_one_message_for_each_result": (
        LOOP.replace(
            SEND,
            "        for one in results:\n"
            '            messages.append({"role": "user", '
            '"content": [one]})\n',
        ),
        ["and all of them in one user message."],
    ),
    "a_result_block_has_a_wrong_key": (
        LOOP.replace('"content": run_tool(', '"output": run_tool('),
        ["Each tool_result block has three keys"],
    ),
    "the_last_response_is_not_added": (
        LOOP.replace(STOP, "if False:").replace(
            "        messages.append(\n",
            "        " + STOP + "\n            return messages\n"
            "        messages.append(\n",
        ),
        ["The last response is missing in the history."],
    ),
}


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def run_evaluation(path):
    """Run evaluate.py with the file at path loaded as exercise."""
    try:
        _load("exercise", path)
        evaluate = _load(EVALUATE_MODULE, FOLDER / "evaluate.py")
        suite = unittest.defaultTestLoader.loadTestsFromTestCase(
            evaluate.Evaluate
        )
        result = unittest.TestResult()
        suite.run(result)
        return result
    finally:
        sys.modules.pop("exercise", None)
        sys.modules.pop(EVALUATE_MODULE, None)


def test_ce01_evaluation_passes_on_the_solution():
    result = run_evaluation(FOLDER / "solution.py")
    assert result.wasSuccessful(), result.failures + result.errors
    assert result.testsRun == 9


def test_ce01_evaluation_fails_on_the_exercise_file():
    result = run_evaluation(FOLDER / "exercise.py")
    assert not result.wasSuccessful()
    assert not result.errors, "Every failure must carry its message."


@pytest.mark.parametrize("name", sorted(WRONG_LOOPS))
def test_ce01_a_wrong_loop_gets_the_message_that_explains_it(
    name, tmp_path
):
    body, expected = WRONG_LOOPS[name]
    assert body != LOOP
    given = (FOLDER / "exercise.py").read_text(encoding="utf-8")
    path = tmp_path / "exercise.py"
    path.write_text(given.split(TODO)[0] + body, encoding="utf-8")
    result = run_evaluation(path)
    assert not result.errors
    shown = "\n".join(text for _, text in result.failures)
    for sentence in expected:
        assert sentence in shown


def test_ce01_a_tool_that_finds_nothing_returns_no_record():
    for file_name in ("exercise.py", "solution.py"):
        try:
            given = _load("exercise", FOLDER / file_name)
        finally:
            sys.modules.pop("exercise", None)
        nobody = given.run_tool("get_customer", {"email": "x@example.com"})
        assert json.loads(nobody) == {"found": False}
        nothing = given.run_tool("lookup_order", {"order_id": 9999})
        assert json.loads(nothing) == {"found": False}

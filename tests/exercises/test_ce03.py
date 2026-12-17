"""Prove the coding exercise CE03 with the test command of the repository.

The evaluation file runs against the solution, which must pass. It
runs against the file of the student and against seven wrong
solutions, which must fail.
"""

import importlib.util
import sys
import unittest
from pathlib import Path

FOLDER = (
    Path(__file__).resolve().parents[2] / "exercises" / "ce03_the_refund_gate"
)
EVALUATE_MODULE = "ce03_evaluate"
TODO = "    # TODO 1:"
ONLY_REFUNDS = (
    '    if hook_input["tool_name"] != REFUND_TOOL:\n'
    "        return {}\n"
)
GATE = (
    '    if hook_input["session_id"] not in verified_customers:\n'
    "        return deny(NOT_VERIFIED)\n"
)
LIMIT = (
    '    if hook_input["tool_input"]["amount"] > REFUND_LIMIT_USD:\n'
    "        return deny(ABOVE_LIMIT)\n"
)
WRONG_SOLUTIONS = {
    "the_limit_blocks_500_dollars": (
        ONLY_REFUNDS + GATE + LIMIT.replace(" > ", " >= ") + "    return {}\n"
    ),
    "any_session_opens_the_gate": (
        ONLY_REFUNDS
        + "    if not verified_customers:\n"
        + "        return deny(NOT_VERIFIED)\n"
        + LIMIT
        + "    return {}\n"
    ),
    "the_gate_blocks_every_tool": GATE + LIMIT + "    return {}\n",
    "the_amount_is_checked_first": (
        ONLY_REFUNDS + LIMIT + GATE + "    return {}\n"
    ),
    "the_hook_approves_the_call": (
        ONLY_REFUNDS
        + GATE
        + LIMIT
        + '    return {"hookSpecificOutput": {\n'
        + '        "hookEventName": "PreToolUse",\n'
        + '        "permissionDecision": "allow"}}\n'
    ),
    "a_path_returns_nothing": ONLY_REFUNDS + GATE + LIMIT,
    "the_amount_is_read_too_early": (
        '    amount = hook_input["tool_input"]["amount"]\n'
        + ONLY_REFUNDS
        + GATE
        + "    if amount > REFUND_LIMIT_USD:\n"
        + "        return deny(ABOVE_LIMIT)\n"
        + "    return {}\n"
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


def test_ce03_evaluation_passes_on_the_solution():
    result = run_evaluation(FOLDER / "solution.py")
    assert result.wasSuccessful(), result.failures + result.errors
    assert result.testsRun == 9


def test_ce03_evaluation_fails_on_the_exercise_file():
    result = run_evaluation(FOLDER / "exercise.py")
    assert not result.wasSuccessful()
    assert len(result.failures) == 5
    assert not result.errors, "Every failure must carry its message."


def test_ce03_evaluation_fails_on_seven_wrong_solutions(tmp_path):
    given = (FOLDER / "exercise.py").read_text(encoding="utf-8")
    start = given.split(TODO)[0]
    for name, body in WRONG_SOLUTIONS.items():
        path = tmp_path / f"{name}.py"
        path.write_text(start + body, encoding="utf-8")
        result = run_evaluation(path)
        assert not result.wasSuccessful(), name
        assert not result.errors, name

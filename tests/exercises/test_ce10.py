"""Prove the coding exercise CE10 with the test command of the repository.

The evaluation file runs against the solution and against three other
right answers, which must pass. It runs against the file of the
student and against ten wrong solutions, which must fail.
"""

import importlib.util
import sys
import unittest
from pathlib import Path

import pytest

FOLDER = (
    Path(__file__).resolve().parents[2]
    / "exercises"
    / "ce10_the_batch_window"
)
EVALUATE_MODULE = "ce10_evaluate"
TODO = "    # TODO:"
SOLUTION = """\
    types = {one["custom_id"]: one["type"] for one in results}
    ways = {"batch": [], "now": []}
    for custom_id, age in documents.items():
        if types[custom_id] == "succeeded":
            continue
        hours_left = PROMISE_HOURS - age
        way = "batch" if hours_left >= PROCESSING_HOURS else "now"
        ways[way].append(custom_id)
    return ways
"""
CHOICE = '"batch" if hours_left >= PROCESSING_HOURS else "now"'
RIGHT_SOLUTIONS = {
    "with_the_age": SOLUTION.replace(
        "hours_left >= PROCESSING_HOURS",
        "age <= PROMISE_HOURS - PROCESSING_HOURS",
    ),
    "an_expired_one_is_always_late": SOLUTION.replace(
        CHOICE,
        '"now" if types[custom_id] == "expired" or hours_left < 24 '
        'else "batch"',
    ),
    "two_lists": """\
    failed = {
        one["custom_id"] for one in results
        if one["type"] in ("errored", "expired")
    }
    limit = PROMISE_HOURS - PROCESSING_HOURS
    return {
        "batch": [
            one for one in documents
            if one in failed and documents[one] <= limit
        ],
        "now": [
            one for one in documents
            if one in failed and documents[one] > limit
        ],
    }
""",
}
WRONG_SOLUTIONS = {
    "always_a_batch": SOLUTION.replace(CHOICE, '"batch"'),
    "never_a_batch": SOLUTION.replace(CHOICE, '"now"'),
    "one_hour_is_enough": SOLUTION.replace(
        "hours_left >= PROCESSING_HOURS", "hours_left >= 1"
    ),
    "time_is_left_at_all": SOLUTION.replace(
        "hours_left >= PROCESSING_HOURS", "age < PROCESSING_HOURS"
    ),
    "24_is_not_enough": SOLUTION.replace(
        "hours_left >= PROCESSING_HOURS", "hours_left > PROCESSING_HOURS"
    ),
    "all_documents_once_more": SOLUTION.replace(
        '        if types[custom_id] == "succeeded":\n            continue\n',
        "",
    ),
    "an_error_is_left_out": SOLUTION.replace(
        '== "succeeded"', '!= "expired"'
    ),
    "an_expired_one_is_left_out": SOLUTION.replace(
        '== "succeeded"', '!= "errored"'
    ),
    "the_order_of_the_results": SOLUTION.replace(
        '{one["custom_id"]: one["type"] for one in results}',
        "dict(zip(documents, (one['type'] for one in results)))",
    ),
    "the_lists_in_the_order_of_the_results": SOLUTION.replace(
        "    for custom_id, age in documents.items():\n",
        "    for custom_id in types:\n"
        "        age = documents[custom_id]\n",
    ),
}
# The message that explains the fault of a wrong solution.
MESSAGES = {
    "always_a_batch": "a batch can take 24 hours. Send it now",
    "never_a_batch": "it costs half the price",
    "one_hour_is_enough": "Most batches are ready much earlier",
    "time_is_left_at_all": "one hour too few",
    "24_is_not_enough": "use >=, and not >",
    "all_documents_once_more": "Send only the failed documents again",
    "an_error_is_left_out": "so it has no record",
    "an_expired_one_is_left_out": "so nobody has read it",
    "the_order_of_the_results": "Find each result by its custom_id",
    "the_lists_in_the_order_of_the_results": "Keep the order of documents",
}
ONE_FAULT = (
    "24_is_not_enough",
    "the_lists_in_the_order_of_the_results",
)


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


def run_body(body, tmp_path):
    """Run the evaluation with a body in the place of the TODO."""
    given = (FOLDER / "exercise.py").read_text(encoding="utf-8")
    path = tmp_path / "exercise.py"
    path.write_text(given.split(TODO)[0] + body, encoding="utf-8")
    return run_evaluation(path)


def test_ce10_evaluation_passes_on_the_solution():
    result = run_evaluation(FOLDER / "solution.py")
    assert result.wasSuccessful(), result.failures + result.errors
    assert result.testsRun == 10


def test_ce10_evaluation_fails_on_the_exercise_file():
    result = run_evaluation(FOLDER / "exercise.py")
    assert len(result.failures) == 8
    assert not result.errors, "Every failure must carry its message."


@pytest.mark.parametrize("name", sorted(RIGHT_SOLUTIONS))
def test_ce10_another_right_answer_passes(name, tmp_path):
    result = run_body(RIGHT_SOLUTIONS[name], tmp_path)
    assert result.wasSuccessful(), result.failures + result.errors


@pytest.mark.parametrize("name", sorted(WRONG_SOLUTIONS))
def test_ce10_a_wrong_solution_fails_with_its_message(name, tmp_path):
    assert WRONG_SOLUTIONS[name] != SOLUTION
    result = run_body(WRONG_SOLUTIONS[name], tmp_path)
    assert result.failures and not result.errors
    shown = " ".join(text for _, text in result.failures)
    assert MESSAGES[name] in shown
    if name in ONE_FAULT:
        assert len(result.failures) == 1


def test_ce10_solution_is_the_exercise_with_the_todo_done():
    given = (FOLDER / "exercise.py").read_text(encoding="utf-8")
    solution = (FOLDER / "solution.py").read_text(encoding="utf-8")
    assert solution.startswith(given.split(TODO)[0])
    assert "TODO" not in solution

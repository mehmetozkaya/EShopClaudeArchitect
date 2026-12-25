"""Prove the coding exercise CE12 with the test command of the repository.

The evaluation file runs against the solution and against three other
right answers, which must pass. It runs against the file of the
student and against fourteen wrong solutions, which must fail.
"""

import importlib.util
import sys
import unittest
from pathlib import Path

import pytest

FOLDER = (
    Path(__file__).resolve().parents[2]
    / "exercises"
    / "ce12_escalate_or_resolve"
)
EVALUATE_MODULE = "ce12_evaluate"
TODO = "    # TODO:"
PERSON = """\
    if case["wants_person"] == "clearly":
        return "person"
"""
CUSTOMERS = """\
    if len(case["customers"]) > 1:
        return "ask"
"""
POLICY = """\
    if case["policy"] == "silent":
        return "person"
"""
TRIES = """\
    if case["tries"] >= MAX_TRIES:
        return "person"
"""
GO_ON = '    return "go on"\n'
SOLUTION = PERSON + TRIES + CUSTOMERS + POLICY + GO_ON


def angry_and(condition):
    """The solution, and anger with another field calls a person."""
    return SOLUTION.replace(
        GO_ON,
        f'    if case["sentiment"] == "angry" and {condition}:\n'
        '        return "person"\n' + GO_ON,
    )


RIGHT_SOLUTIONS = {
    "tries_at_the_end": PERSON + CUSTOMERS + POLICY + TRIES + GO_ON,
    "one_line_for_two_reasons": PERSON + CUSTOMERS + """\
    if case["policy"] not in ("yes", "no") or case["tries"] >= MAX_TRIES:
        return "person"
""" + GO_ON,
    "with_elif": """\
    if case["wants_person"] == "clearly":
        step = "person"
    elif len(case["customers"]) >= 2:
        step = "ask"
    elif case["policy"] == "silent" or case["tries"] > MAX_TRIES - 1:
        step = "person"
    else:
        step = "go on"
    return step
""",
}
WRONG_SOLUTIONS = {
    "anger_goes_to_a_person": SOLUTION.replace(
        GO_ON,
        '    if case["sentiment"] == "angry":\n        return "person"\n'
        + GO_ON,
    ),
    "a_low_score_goes_to_a_person": SOLUTION.replace(
        GO_ON,
        '    if case["confidence"] < 0.7:\n        return "person"\n' + GO_ON,
    ),
    "a_sure_model_goes_on": '    if case["confidence"] > 0.9:\n'
        '        return "go on"\n' + SOLUTION,
    "the_question_comes_first": CUSTOMERS + PERSON + TRIES + POLICY + GO_ON,
    "the_policy_comes_first": PERSON + POLICY + TRIES + CUSTOMERS + GO_ON,
    "maybe_is_enough": SOLUTION.replace('== "clearly"', '!= "no"'),
    "no_goes_to_a_person": SOLUTION.replace('== "silent"', '!= "yes"'),
    "the_first_customer_is_taken": SOLUTION.replace(CUSTOMERS, ""),
    "two_customers_go_to_a_person": SOLUTION.replace(
        'return "ask"', 'return "person"'
    ),
    "one_try_only": SOLUTION.replace("MAX_TRIES", "1"),
    "three_tries": SOLUTION.replace(">= MAX_TRIES", "> MAX_TRIES"),
    "anger_with_a_low_score": angry_and('case["confidence"] < 0.5'),
    "anger_with_a_failed_try": angry_and('case["tries"] > 0'),
    "anger_with_a_no": angry_and('case["policy"] == "no"'),
}
# The message that explains the fault of a wrong solution.
MESSAGES = {
    "anger_goes_to_a_person": "Anger does not say how hard a case is",
    "a_low_score_goes_to_a_person": "so do not use it",
    "a_sure_model_goes_on": "also when it is very sure",
    "the_question_comes_first": "Do not ask for a detail first",
    "the_policy_comes_first": "First ask who the customer is",
    "maybe_is_enough": "The agent offers its solution first",
    "no_goes_to_a_person": "Only a silent policy needs a person",
    "the_first_customer_is_taken": "Do not pick one",
    "two_customers_go_to_a_person": "do not call a person for it",
    "one_try_only": "The agent tries once more",
    "three_tries": "The agent does not try forever",
    "anger_with_a_low_score": "also not together with another field",
    "anger_with_a_failed_try": "also not together with another field",
    "anger_with_a_no": "also not together with another field",
}
ONE_FAULT = (
    "a_sure_model_goes_on",
    "the_question_comes_first",
    "the_policy_comes_first",
    "maybe_is_enough",
    "no_goes_to_a_person",
    "one_try_only",
    "three_tries",
    "anger_with_a_low_score",
    "anger_with_a_failed_try",
    "anger_with_a_no",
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


def test_ce12_evaluation_passes_on_the_solution():
    result = run_evaluation(FOLDER / "solution.py")
    assert result.wasSuccessful(), result.failures + result.errors
    assert result.testsRun == 13


def test_ce12_evaluation_fails_on_the_exercise_file():
    result = run_evaluation(FOLDER / "exercise.py")
    assert len(result.failures) == 6
    assert not result.errors, "Every failure must carry its message."


@pytest.mark.parametrize("name", sorted(RIGHT_SOLUTIONS))
def test_ce12_another_right_answer_passes(name, tmp_path):
    assert RIGHT_SOLUTIONS[name] != SOLUTION
    result = run_body(RIGHT_SOLUTIONS[name], tmp_path)
    assert result.wasSuccessful(), result.failures + result.errors


@pytest.mark.parametrize("name", sorted(WRONG_SOLUTIONS))
def test_ce12_a_wrong_solution_fails_with_its_message(name, tmp_path):
    assert WRONG_SOLUTIONS[name] != SOLUTION
    result = run_body(WRONG_SOLUTIONS[name], tmp_path)
    assert result.failures and not result.errors
    shown = " ".join(text for _, text in result.failures)
    assert MESSAGES[name] in shown
    if name in ONE_FAULT:
        assert len(result.failures) == 1


def test_ce12_solution_is_the_exercise_with_the_todo_done():
    given = (FOLDER / "exercise.py").read_text(encoding="utf-8")
    solution = (FOLDER / "solution.py").read_text(encoding="utf-8")
    assert solution.startswith(given.split(TODO)[0])
    assert "TODO" not in solution

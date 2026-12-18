"""Prove the coding exercise CE05 with the test command of the repository.

The evaluation file runs against the solution, which must pass. It
runs against the file of the student and against eight wrong
solutions, which must fail.
"""

import importlib.util
import sys
import unittest
from pathlib import Path

FOLDER = (
    Path(__file__).resolve().parents[2]
    / "exercises"
    / "ce05_four_kinds_of_failure"
)
EVALUATE_MODULE = "ce05_evaluate"
TODO = "    # TODO 1:"
TRY = "    try:\n        return ok_result(work())\n"


def caught(kind, category, retryable, message="str(error)"):
    """One except block of a solution."""
    return (
        f"    except {kind} as error:\n"
        f'        return error_result("{category}", {retryable}, {message})\n'
    )


TIMEOUT = caught("ServiceTimeout", "transient", True)
INPUT = caught("InvalidInput", "validation", False)
POLICY = caught("PolicyViolation", "business", False)
PERMISSION = caught("PermissionMissing", "permission", False)
ALL_FOUR = TIMEOUT + INPUT + POLICY + PERMISSION
WRONG_SOLUTIONS = {
    "an_empty_list_is_an_error": (
        "    try:\n"
        "        data = work()\n"
        "        if not data:\n"
        '            return error_result("business", False, "Nothing.")\n'
        "        return ok_result(data)\n" + ALL_FOUR
    ),
    "one_category_for_every_failure": (
        TRY
        + "    except (ServiceTimeout, InvalidInput, PolicyViolation,\n"
        + "            PermissionMissing) as error:\n"
        + '        return error_result("transient", True, str(error))\n'
    ),
    "every_error_is_retryable": (
        TRY
        + TIMEOUT
        + caught("InvalidInput", "validation", True)
        + caught("PolicyViolation", "business", True)
        + caught("PermissionMissing", "permission", True)
    ),
    "a_timeout_becomes_an_empty_list": (
        TRY
        + "    except ServiceTimeout:\n"
        + "        return ok_result([])\n"
        + INPUT
        + POLICY
        + PERMISSION
    ),
    "one_text_for_every_failure": (
        TRY
        + caught("ServiceTimeout", "transient", True, '"Operation failed"')
        + caught("InvalidInput", "validation", False, '"Operation failed"')
        + caught("PolicyViolation", "business", False, '"Operation failed"')
        + caught(
            "PermissionMissing", "permission", False, '"Operation failed"'
        )
    ),
    "every_exception_is_caught": (
        TRY + ALL_FOUR + caught("Exception", "transient", True)
    ),
    "the_work_is_tried_twice": (
        "    try:\n"
        "        return ok_result(work())\n"
        "    except ServiceTimeout:\n"
        "        try:\n"
        "            return ok_result(work())\n"
        "        except ServiceTimeout as error:\n"
        '            return error_result("transient", True, str(error))\n'
        + INPUT
        + POLICY
        + PERMISSION
    ),
    "a_policy_rule_is_a_validation_error": (
        TRY
        + TIMEOUT
        + INPUT
        + caught("PolicyViolation", "validation", False)
        + PERMISSION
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


def test_ce05_evaluation_passes_on_the_solution():
    result = run_evaluation(FOLDER / "solution.py")
    assert result.wasSuccessful(), result.failures + result.errors
    assert result.testsRun == 10


def test_ce05_evaluation_fails_on_the_exercise_file():
    result = run_evaluation(FOLDER / "exercise.py")
    assert not result.wasSuccessful()
    assert len(result.failures) == 7
    assert not result.errors, "Every failure must carry its message."


def test_ce05_evaluation_fails_on_eight_wrong_solutions(tmp_path):
    given = (FOLDER / "exercise.py").read_text(encoding="utf-8")
    start = given.split(TODO)[0]
    assert len(WRONG_SOLUTIONS) == 8
    for name, body in WRONG_SOLUTIONS.items():
        path = tmp_path / f"{name}.py"
        path.write_text(start + body, encoding="utf-8")
        result = run_evaluation(path)
        assert not result.wasSuccessful(), name
        assert not result.errors, name

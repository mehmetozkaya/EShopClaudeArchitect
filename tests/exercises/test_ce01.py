"""Prove the coding exercise CE01 with the test command of the repository.

The evaluation file runs against the solution, which must pass, and
against the file of the student, which must fail.
"""

import importlib.util
import sys
import unittest
from pathlib import Path

FOLDER = (
    Path(__file__).resolve().parents[2]
    / "exercises"
    / "ce01_run_the_support_loop"
)
EVALUATE_MODULE = "ce01_evaluate"


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def run_evaluation(file_name):
    """Run evaluate.py with file_name loaded as the module exercise."""
    try:
        _load("exercise", FOLDER / file_name)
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
    result = run_evaluation("solution.py")
    assert result.wasSuccessful(), result.failures + result.errors
    assert result.testsRun == 9


def test_ce01_evaluation_fails_on_the_exercise_file():
    result = run_evaluation("exercise.py")
    assert not result.wasSuccessful()

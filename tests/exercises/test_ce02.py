"""Prove the coding exercise CE02 with the test command of the repository.

The evaluation file runs against the solution, which must pass. It
runs against the file of the student and against three wrong
solutions, which must fail.
"""

import importlib.util
import sys
import unittest
from pathlib import Path

FOLDER = (
    Path(__file__).resolve().parents[2]
    / "exercises"
    / "ce02_write_the_subagent_prompt"
)
EVALUATE_MODULE = "ce02_evaluate"
TODO = "    # TODO 1:"
HEAD = '    head = objective + "\\n" + FINDINGS_HEAD + "\\n"\n'
SOURCE = (
    '"source": {"document": f["document"], '
    '"section": f["section"], "date": f["date"]}'
)
CONTENT = '"id": f["id"], "claim": f["claim"], "excerpt": f["excerpt"]'
WRONG_SOLUTIONS = {
    "without_a_source": (
        HEAD
        + "    items = [{" + CONTENT + "} for f in findings]\n"
        + "    return head + json.dumps(items)\n"
    ),
    "source_beside_the_claim": (
        HEAD + "    return head + json.dumps(findings)\n"
    ),
    "cut_after_three": (
        HEAD
        + "    items = [\n"
        + "        {" + CONTENT + ", " + SOURCE + "}\n"
        + "        for f in findings[:3]\n"
        + "    ]\n"
        + "    return head + json.dumps(items)\n"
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


def test_ce02_evaluation_passes_on_the_solution():
    result = run_evaluation(FOLDER / "solution.py")
    assert result.wasSuccessful(), result.failures + result.errors
    assert result.testsRun == 10


def test_ce02_evaluation_fails_on_the_exercise_file():
    result = run_evaluation(FOLDER / "exercise.py")
    assert not result.wasSuccessful()
    assert not result.errors, "Every failure must carry its message."


def test_ce02_evaluation_fails_on_three_wrong_solutions(tmp_path):
    given = (FOLDER / "exercise.py").read_text(encoding="utf-8")
    start = given.split(TODO)[0]
    for name, body in WRONG_SOLUTIONS.items():
        path = tmp_path / f"{name}.py"
        path.write_text(start + body, encoding="utf-8")
        result = run_evaluation(path)
        assert not result.wasSuccessful(), name
        assert not result.errors, name

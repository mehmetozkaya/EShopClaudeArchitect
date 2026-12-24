"""Prove the coding exercise CE07 with the test command of the repository.

The evaluation file runs against the solution and against two other
right answers, which must pass. It runs against the file of the
student and against nine wrong solutions, which must fail.
"""

import importlib.util
import sys
import unittest
from pathlib import Path

import pytest

FOLDER = (
    Path(__file__).resolve().parents[2]
    / "exercises"
    / "ce07_which_category_do_we_switch_off"
)
EVALUATE_MODULE = "ce07_evaluate"
TODO = "    # TODO:"
NAMES = "    names = sorted({one['category'] for one in findings})\n"
START = (
    NAMES
    + "    noisy = []\n"
    + "    for name in names:\n"
    + "        counts = count_labels(findings, name)\n"
    + "        decided = counts['accepted'] + counts['dismissed']\n"
)
ENOUGH = "        if decided < MIN_DECISIONS:\n            continue\n"
ABOVE = (
    "        if counts['dismissed'] / decided > 0.5:\n"
    "            noisy.append(name)\n"
)
END = "    return noisy\n"
SOLUTION = START + ENOUGH + ABOVE + END
RIGHT_SOLUTIONS = {
    "more_dismissed_than_accepted": SOLUTION.replace(
        "counts['dismissed'] / decided > 0.5",
        "counts['dismissed'] > counts['accepted']",
    ),
    "one_expression": (
        "    counts = {\n"
        "        one['category']: count_labels(findings, one['category'])\n"
        "        for one in findings\n"
        "    }\n"
        "    return sorted(\n"
        "        name for name, one in counts.items()\n"
        "        if one['accepted'] + one['dismissed'] >= MIN_DECISIONS\n"
        "        and one['dismissed'] > one['accepted']\n"
        "    )\n"
    ),
}
WRONG_SOLUTIONS = {
    "the_most_dismissed": (
        NAMES
        + "    return [max(names, key=lambda name:"
        + " count_labels(findings, name)['dismissed'])] if names else []\n"
    ),
    "more_than_five_dismissed": SOLUTION.replace(
        "counts['dismissed'] / decided > 0.5",
        "counts['dismissed'] > MIN_DECISIONS",
    ),
    "open_counts_as_right": SOLUTION.replace(
        "counts['dismissed'] / decided > 0.5",
        "counts['dismissed'] / sum(counts.values()) > 0.5",
    ),
    "open_counts_as_wrong": SOLUTION.replace(
        "counts['dismissed'] / decided > 0.5",
        "1 - counts['accepted'] / sum(counts.values()) > 0.5",
    ),
    "half_is_enough": SOLUTION.replace("> 0.5", ">= 0.5"),
    "no_minimum": START + ABOVE + END,
    "the_minimum_is_not_enough": SOLUTION.replace(
        "decided < MIN", "decided <= MIN"
    ),
    "the_worst_first": SOLUTION.replace(
        "    return noisy\n", "    return sorted(noisy, reverse=True)\n"
    ),
    "the_share_of_all_findings": SOLUTION.replace(
        "counts['dismissed'] / decided > 0.5",
        "counts['dismissed'] / len(findings) > 0.5",
    ),
}
# The message that explains the fault of a wrong solution.
MESSAGES = {
    "the_most_dismissed": "Compare the share inside each category",
    "open_counts_as_right": "so they are neither right nor wrong",
    "open_counts_as_wrong": "An open finding is no false positive",
    "half_is_enough": "use >, and not >=",
    "no_minimum": "Check the number of decisions before you divide",
    "the_minimum_is_not_enough": "style has exactly 5 decisions",
    "the_worst_first": "in the order of the alphabet",
}
ONE_FAULT = (
    "open_counts_as_right",
    "open_counts_as_wrong",
    "half_is_enough",
    "the_minimum_is_not_enough",
    "the_worst_first",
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


def test_ce07_evaluation_passes_on_the_solution():
    result = run_evaluation(FOLDER / "solution.py")
    assert result.wasSuccessful(), result.failures + result.errors
    assert result.testsRun == 9


def test_ce07_evaluation_fails_on_the_exercise_file():
    result = run_evaluation(FOLDER / "exercise.py")
    assert not result.wasSuccessful()
    assert len(result.failures) == 5
    assert not result.errors, "Every failure must carry its message."


@pytest.mark.parametrize("name", sorted(RIGHT_SOLUTIONS))
def test_ce07_another_right_answer_passes(name, tmp_path):
    result = run_body(RIGHT_SOLUTIONS[name], tmp_path)
    assert result.wasSuccessful(), result.failures + result.errors


@pytest.mark.parametrize("name", sorted(WRONG_SOLUTIONS))
def test_ce07_a_wrong_solution_fails_with_its_message(name, tmp_path):
    result = run_body(WRONG_SOLUTIONS[name], tmp_path)
    assert result.failures and not result.errors
    shown = " ".join(text for _, text in result.failures)
    assert MESSAGES.get(name, "") in shown
    if name in ONE_FAULT:
        assert len(result.failures) == 1


def test_ce07_solution_is_the_exercise_with_the_todo_done():
    given = (FOLDER / "exercise.py").read_text(encoding="utf-8")
    solution = (FOLDER / "solution.py").read_text(encoding="utf-8")
    assert solution.startswith(given.split(TODO)[0])
    assert "TODO" not in solution

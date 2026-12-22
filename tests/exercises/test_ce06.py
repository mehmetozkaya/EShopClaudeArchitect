"""Prove the coding exercise CE06 with the test command of the repository.

The evaluation file runs against the solution, which must pass. It
runs against the file of the student and against ten wrong
solutions, which must fail.
"""

import importlib.util
import sys
import unittest
from pathlib import Path

import pytest

FOLDER = (
    Path(__file__).resolve().parents[2]
    / "exercises"
    / "ce06_the_second_review_run"
)
EVALUATE_MODULE = "ce06_evaluate"
TODO = "    # TODO:"
LINES = (
    "    lines = [\n"
    "        finding_line(number, finding)\n"
    "        for number, finding in enumerate(earlier, start=1)\n"
    "    ]\n"
)
FIRST = "    if not earlier:\n        return FIRST_PROMPT\n"
SOLUTION = (
    FIRST
    + LINES
    + "    return SECOND_INTRO + '\\n\\n' + '\\n'.join(lines)"
    + " + '\\n\\n' + RULE_B\n"
)
WRONG_SOLUTIONS = {
    "only_the_count": (
        FIRST
        + "    count = str(len(earlier)) + ' findings'\n"
        + "    return SECOND_INTRO + '\\n\\n' + count + '\\n\\n'"
        + " + RULE_B\n"
    ),
    "only_the_last_finding": (
        FIRST
        + "    last = finding_line(1, earlier[-1])\n"
        + "    return SECOND_INTRO + '\\n\\n' + last + '\\n\\n'"
        + " + RULE_B\n"
    ),
    "no_rules": (
        FIRST
        + LINES
        + "    return SECOND_INTRO + '\\n\\n' + '\\n'.join(lines)\n"
    ),
    "the_issues_only": (
        FIRST
        + "    lines = [finding['issue'] for finding in earlier]\n"
        + "    return SECOND_INTRO + '\\n\\n' + '\\n'.join(lines)"
        + " + '\\n\\n' + RULE_B\n"
    ),
    "always_the_second_prompt": (
        LINES
        + "    return SECOND_INTRO + '\\n\\n' + '\\n'.join(lines)"
        + " + '\\n\\n' + RULE_B\n"
    ),
    "the_last_finding_first": (
        FIRST
        + "    lines = [\n"
        + "        finding_line(number, finding)\n"
        + "        for number, finding in enumerate(earlier, start=1)\n"
        + "    ][::-1]\n"
        + "    return SECOND_INTRO + '\\n\\n' + '\\n'.join(lines)"
        + " + '\\n\\n' + RULE_B\n"
    ),
    "the_findings_after_the_first_prompt": (
        FIRST
        + LINES
        + "    return FIRST_PROMPT + '\\n\\n' + '\\n'.join(lines)\n"
    ),
    "rule_a": SOLUTION.replace("RULE_B", "RULE_A"),
    "rule_c": SOLUTION.replace("RULE_B", "RULE_C"),
    "all_three_rules": SOLUTION.replace(
        "RULE_B", "RULE_A + ' ' + RULE_B + ' ' + RULE_C"
    ),
}
# The message that a student reads after the choice of a rule.
RULE_MESSAGES = {
    "rule_a": "RULE_A stops the repetition, but it loses problems",
    "rule_c": "RULE_C looks only at the old findings",
    "all_three_rules": "Choose one.",
    "no_rules": "Choose one of the three rules of the file.",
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


def test_ce06_evaluation_passes_on_the_solution():
    result = run_evaluation(FOLDER / "solution.py")
    assert result.wasSuccessful(), result.failures + result.errors
    assert result.testsRun == 7


def test_ce06_evaluation_fails_on_the_exercise_file():
    result = run_evaluation(FOLDER / "exercise.py")
    assert not result.wasSuccessful()
    assert len(result.failures) == 5
    assert not result.errors, "Every failure must carry its message."


def test_ce06_evaluation_fails_on_ten_wrong_solutions(tmp_path):
    given = (FOLDER / "exercise.py").read_text(encoding="utf-8")
    start = given.split(TODO)[0]
    assert len(WRONG_SOLUTIONS) == 10
    for name, body in WRONG_SOLUTIONS.items():
        path = tmp_path / f"{name}.py"
        path.write_text(start + body, encoding="utf-8")
        result = run_evaluation(path)
        assert not result.wasSuccessful(), name
        assert not result.errors, name


@pytest.mark.parametrize("name", sorted(RULE_MESSAGES))
def test_ce06_the_choice_of_a_rule_gets_its_message(name, tmp_path):
    given = (FOLDER / "exercise.py").read_text(encoding="utf-8")
    path = tmp_path / "exercise.py"
    path.write_text(
        given.split(TODO)[0] + WRONG_SOLUTIONS[name], encoding="utf-8"
    )
    result = run_evaluation(path)
    shown = [text for case, text in result.failures if "rule" in case.id()]
    assert len(shown) == 1
    assert RULE_MESSAGES[name] in shown[0]
    # The structure is right for one wrong rule: no other test fails.
    if name in ("rule_a", "rule_c"):
        assert len(result.failures) == 1


def test_ce06_solution_is_the_exercise_with_the_todos_done():
    given = (FOLDER / "exercise.py").read_text(encoding="utf-8")
    solution = (FOLDER / "solution.py").read_text(encoding="utf-8")
    assert solution.startswith(given.split(TODO)[0])
    assert "TODO" not in solution

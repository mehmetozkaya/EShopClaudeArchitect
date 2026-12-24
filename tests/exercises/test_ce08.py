"""Prove the coding exercise CE08 with the test command of the repository.

The evaluation file runs against the solution and against two other
right answers, which must pass. It runs against the file of the
student and against twelve wrong solutions, which must fail.
"""

import importlib.util
import sys
import unittest
from pathlib import Path

import pytest

FOLDER = (
    Path(__file__).resolve().parents[2]
    / "exercises"
    / "ce08_the_invoice_schema_check"
)
EVALUATE_MODULE = "ce08_evaluate"
TODO = "    # TODO:"
LEFT_OUT = "    wrong = {name for name in FIELDS if name not in record}\n"
MUST = '    for name in ("kind", "supplier", "amounts", "total"):\n'
EMPTY = (
    "        if record.get(name) is None:\n"
    "            wrong.add(name)\n"
)
KIND = (
    '    if "kind" not in wrong and record["kind"] not in KINDS:\n'
    '        wrong.add("kind")\n'
)
DETAIL = (
    '    if record.get("kind") == "other" and not record.get("kind_detail"):\n'
    '        wrong.add("kind_detail")\n'
)
SUM = (
    '    if "amounts" not in wrong and "total" not in wrong:\n'
    '        if round(sum(record["amounts"]), 2) != record["total"]:\n'
    '            wrong.add("total")\n'
)
END = "    return [name for name in FIELDS if name in wrong]\n"
SOLUTION = LEFT_OUT + MUST + EMPTY + KIND + DETAIL + SUM + END
RIGHT_SOLUTIONS = {
    "one_field_after_the_other": """\
    wrong = []
    for name in FIELDS:
        value = record.get(name)
        if name not in record:
            wrong.append(name)
        elif name == "kind" and value not in KINDS:
            wrong.append(name)
        elif name == "kind_detail":
            if record.get("kind") == "other" and value is None:
                wrong.append(name)
        elif name in ("supplier", "amounts", "total") and value is None:
            wrong.append(name)
        elif name == "total" and record.get("amounts") is not None:
            if abs(sum(record["amounts"]) - value) >= 0.005:
                wrong.append(name)
    return wrong
""",
    "with_cents_as_whole_numbers": SOLUTION.replace(
        'round(sum(record["amounts"]), 2) != record["total"]',
        'sum(round(one * 100) for one in record["amounts"])'
        ' != round(record["total"] * 100)',
    ),
}
WRONG_SOLUTIONS = {
    "no_none_at_all": SOLUTION.replace(
        MUST, '    for name in FIELDS:\n'
    ),
    "a_date_must_be_there": SOLUTION.replace(
        '"supplier", "amounts"', '"supplier", "due_date", "amounts"'
    ),
    "every_none_is_fine": SOLUTION.replace(
        MUST + EMPTY, ""
    ).replace(
        SUM,
        '    if record.get("amounts") and record.get("total"):\n'
        '        if round(sum(record["amounts"]), 2) != record["total"]:\n'
        '            wrong.add("total")\n',
    ),
    "left_out_is_the_same_as_none": SOLUTION.replace(
        LEFT_OUT, "    wrong = set()\n"
    ),
    "only_the_due_date_can_be_left_out": SOLUTION.replace(
        LEFT_OUT,
        '    wrong = {"due_date"} if "due_date" not in record else set()\n',
    ),
    "no_amounts_are_fine": SOLUTION.replace(
        '"supplier", "amounts", "total"', '"supplier", "total"'
    ).replace(
        '    if "amounts" not in wrong and',
        '    if record.get("amounts") and',
    ),
    "a_total_without_amounts_is_wrong": SOLUTION.replace(
        '    if "amounts" not in wrong and "total" not in wrong:\n',
        '    if record.get("amounts") is None:\n'
        '        wrong.add("total")\n'
        '    elif "total" not in wrong:\n',
    ),
    "any_word_is_a_kind": SOLUTION.replace(KIND, ""),
    "other_without_a_detail": SOLUTION.replace(DETAIL, ""),
    "other_is_not_known": SOLUTION.replace(
        "not in KINDS", "not in KINDS[:2]"
    ),
    "without_the_sum": SOLUTION.replace(SUM, ""),
    "without_rounding": SOLUTION.replace(
        'round(sum(record["amounts"]), 2)', 'sum(record["amounts"])'
    ),
}
# The message that explains the fault of a wrong solution.
MESSAGES = {
    "no_none_at_all": "an invoice needs no detail",
    "a_date_must_be_there": "to invent a date",
    "every_none_is_fine": "nobody sees such a mistake",
    "left_out_is_the_same_as_none": "That is not the same as None",
    "only_the_due_date_can_be_left_out": "look for all names",
    "no_amounts_are_fine": "Every document has amounts",
    "a_total_without_amounts_is_wrong": "There is nothing to add up",
    "any_word_is_a_kind": "the words that it knows",
    "other_without_a_detail": "nobody knows what the document is",
    "other_is_not_known": "without a new schema",
    "without_the_sum": "no schema finds this error",
    "without_rounding": "Round the sum",
}
ONE_FAULT = (
    "a_date_must_be_there",
    "only_the_due_date_can_be_left_out",
    "any_word_is_a_kind",
    "without_rounding",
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


def test_ce08_evaluation_passes_on_the_solution():
    result = run_evaluation(FOLDER / "solution.py")
    assert result.wasSuccessful(), result.failures + result.errors
    assert result.testsRun == 13


def test_ce08_evaluation_fails_on_the_exercise_file():
    result = run_evaluation(FOLDER / "exercise.py")
    assert len(result.failures) == 9
    assert not result.errors, "Every failure must carry its message."


@pytest.mark.parametrize("name", sorted(RIGHT_SOLUTIONS))
def test_ce08_another_right_answer_passes(name, tmp_path):
    result = run_body(RIGHT_SOLUTIONS[name], tmp_path)
    assert result.wasSuccessful(), result.failures + result.errors


@pytest.mark.parametrize("name", sorted(WRONG_SOLUTIONS))
def test_ce08_a_wrong_solution_fails_with_its_message(name, tmp_path):
    assert WRONG_SOLUTIONS[name] != SOLUTION
    result = run_body(WRONG_SOLUTIONS[name], tmp_path)
    assert result.failures and not result.errors
    shown = " ".join(text for _, text in result.failures)
    assert MESSAGES[name] in shown
    if name in ONE_FAULT:
        assert len(result.failures) == 1


def test_ce08_solution_is_the_exercise_with_the_todo_done():
    given = (FOLDER / "exercise.py").read_text(encoding="utf-8")
    solution = (FOLDER / "solution.py").read_text(encoding="utf-8")
    assert solution.startswith(given.split(TODO)[0])
    assert "TODO" not in solution

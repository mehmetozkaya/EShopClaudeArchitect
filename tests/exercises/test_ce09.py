"""Prove the coding exercise CE09 with the test command of the repository.

The evaluation file runs against the solution and against five other
right answers, which must pass. It runs against the file of the
student and against eleven wrong solutions, which must fail.
"""

import importlib.util
import sys
import unittest
from pathlib import Path

import pytest

FOLDER = (
    Path(__file__).resolve().parents[2]
    / "exercises"
    / "ce09_the_validation_and_retry_loop"
)
EVALUATE_MODULE = "ce09_evaluate"
START = "    record = ask_model(first_message(document))\n    # TODO:"
SOLUTION = """\
    message = first_message(document)
    for _ in range(1 + MAX_RETRIES):
        record = ask_model(message)
        errors = find_errors(record)
        if not errors:
            return "accepted", record
        if any(record[error["field"]] is None for error in errors):
            return "person", record
        message = (
            first_message(document)
            + json.dumps(record)
            + "; ".join(error["message"] for error in errors)
        )
    return "person", record
"""
NOT_HELD = (
    '        if any(record[error["field"]] is None for error in errors):\n'
)
PERSON = '            return "person", record\n'
RIGHT_SOLUTIONS = {
    "a_recursive_helper": """\
    def attempt(message, left):
        record = ask_model(message)
        errors = find_errors(record)
        if not errors:
            return "accepted", record
        if left == 0 or record["supplier_number"] is None:
            return "person", record
        text = str(record) + str(errors)
        return attempt(first_message(document) + text, left - 1)
    return attempt(first_message(document), MAX_RETRIES)
""",
    "the_other_errors_first": """\
    record = ask_model(first_message(document))
    for _ in range(MAX_RETRIES):
        errors = [
            one for one in find_errors(record)
            if one["field"] != "supplier_number"
        ]
        if not errors:
            break
        listed = [one["message"] for one in errors]
        record = ask_model(document + str(record) + str(listed))
    return ("person" if find_errors(record) else "accepted"), record
""",
    "the_errors_are_appended": SOLUTION.replace(
        "        message = (\n            first_message(document)\n",
        "        message = (\n            message\n",
    ),
    "one_text_in_json": SOLUTION.replace(
        "            first_message(document)\n"
        "            + json.dumps(record)\n"
        '            + "; ".join(error["message"] for error in errors)\n',
        "            json.dumps([first_message(document), record, errors])\n",
    ),
    "the_same_errors_two_times_end_the_loop": SOLUTION.replace(
        "    message = first_message(document)\n",
        "    message = first_message(document)\n    before = None\n",
    ).replace(
        "        message = (\n",
        "        if errors == before:\n"
        '            return "person", record\n'
        "        before = errors\n"
        "        message = (\n",
    ),
}
WRONG_SOLUTIONS = {
    "always_accepted": (
        '    return "accepted", ask_model(first_message(document))\n'
    ),
    "never_a_retry": """\
    record = ask_model(first_message(document))
    return ("person" if find_errors(record) else "accepted"), record
""",
    "a_retry_for_every_error": SOLUTION.replace(NOT_HELD + PERSON, ""),
    "the_missing_value_is_checked_once": SOLUTION.replace(
        "    for _ in range(1 + MAX_RETRIES):\n",
        "    for turn in range(1 + MAX_RETRIES):\n",
    ).replace("        if any(", "        if turn == 0 and any("),
    "without_the_document": SOLUTION.replace(
        "            first_message(document)\n            + json",
        "            json",
    ),
    "without_the_failed_record": SOLUTION.replace(
        "            + json.dumps(record)\n", ""
    ),
    "without_the_errors": SOLUTION.replace(
        '            + "; ".join(error["message"] for error in errors)\n',
        '            + "The record is not valid."\n',
    ),
    "only_the_first_errors": SOLUTION.replace(
        "        errors = find_errors(record)\n",
        "        errors = find_errors(record)\n"
        "        first = first or errors\n",
    ).replace(
        "    for _ in", "    first = []\n    for _ in"
    ).replace(
        "for error in errors)\n        )", "for error in first)\n        )"
    ),
    "no_limit": SOLUTION.replace(
        "    for _ in range(1 + MAX_RETRIES):", "    while True:"
    ),
    "one_try_less": SOLUTION.replace("range(1 + MAX_RETRIES)", "range(2)"),
    "accepted_in_the_end": SOLUTION[: SOLUTION.rindex("    return")]
    + '    return "accepted", record\n',
}
# The message that explains the fault of a wrong solution.
MESSAGES = {
    "always_accepted": "So the model can correct this error",
    "never_a_retry": "So the model can correct this error",
    "a_retry_for_every_error": "Another try cannot find it there",
    "the_missing_value_is_checked_once": "after every answer of the model",
    "without_the_document": "does not hold the document",
    "without_the_failed_record": "does not hold the record that failed",
    "without_the_errors": "does not say what is wrong",
    "only_the_first_errors": "Find the errors again",
    "no_limit": "After them a person takes over",
    "one_try_less": "Two retries are allowed",
    "accepted_in_the_end": "Never accept it",
}
ONE_FAULT = (
    "the_missing_value_is_checked_once",
    "without_the_failed_record",
    "only_the_first_errors",
    "no_limit",
    "accepted_in_the_end",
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
    """Run the evaluation with a body in the place of the given one."""
    given = (FOLDER / "exercise.py").read_text(encoding="utf-8")
    path = tmp_path / "exercise.py"
    path.write_text(given.split(START)[0] + body, encoding="utf-8")
    return run_evaluation(path)


def test_ce09_evaluation_passes_on_the_solution():
    result = run_evaluation(FOLDER / "solution.py")
    assert result.wasSuccessful(), result.failures + result.errors
    assert result.testsRun == 9


def test_ce09_evaluation_fails_on_the_exercise_file():
    result = run_evaluation(FOLDER / "exercise.py")
    assert len(result.failures) == 8
    assert not result.errors, "Every failure must carry its message."


@pytest.mark.parametrize("name", sorted(RIGHT_SOLUTIONS))
def test_ce09_another_right_answer_passes(name, tmp_path):
    result = run_body(RIGHT_SOLUTIONS[name], tmp_path)
    assert result.wasSuccessful(), result.failures + result.errors


@pytest.mark.parametrize("name", sorted(WRONG_SOLUTIONS))
def test_ce09_a_wrong_solution_fails_with_its_message(name, tmp_path):
    assert WRONG_SOLUTIONS[name] != SOLUTION
    result = run_body(WRONG_SOLUTIONS[name], tmp_path)
    assert result.failures and not result.errors
    shown = " ".join(text for _, text in result.failures)
    assert MESSAGES[name] in shown
    if name in ONE_FAULT:
        assert len(result.failures) == 1


def test_ce09_solution_is_the_exercise_with_the_todo_done():
    given = (FOLDER / "exercise.py").read_text(encoding="utf-8")
    solution = (FOLDER / "solution.py").read_text(encoding="utf-8")
    assert solution.startswith(given.split(START)[0])
    assert "TODO" not in solution

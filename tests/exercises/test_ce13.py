"""Prove the coding exercise CE13 with the test command of the repository.

The evaluation file runs against the solution and against two other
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
    / "ce13_route_by_confidence"
)
EVALUATE_MODULE = "ce13_evaluate"
TODO = "    # TODO:"
SOLUTION = """\
    if document["conflict"]:
        return list(document["fields"])
    names = []
    for name, field in document["fields"].items():
        limit = limits.get((document["kind"], name))
        lost = field["value"] is None and field["first"] is not None
        if lost or limit is None or field["confidence"] < limit:
            names.append(name)
    return names
"""
LOST = 'lost = field["value"] is None and field["first"] is not None'
CONFLICT = """\
    if document["conflict"]:
        return list(document["fields"])
"""
GET = 'limits.get((document["kind"], name))'

RIGHT_SOLUTIONS = {
    "a_list_of_reasons": """\
    def reason(name, field):
        key = (document["kind"], name)
        if document["conflict"] or key not in limits:
            return True
        if limits[key] is None or limits[key] > field["confidence"]:
            return True
        return field["first"] is not None and field["value"] is None

    fields = document["fields"]
    return [name for name in fields if reason(name, fields[name])]
""",
    "a_limit_that_nobody_reaches": """\
    names = []
    for name, field in document["fields"].items():
        limit = limits.get((document["kind"], name))
        if limit is None or document["conflict"]:
            limit = 2
        if field["value"] is None and field["first"] is not None:
            limit = 2
        if not field["confidence"] >= limit:
            names.append(name)
    return names
""",
}
WRONG_SOLUTIONS = {
    "one_limit_for_all": SOLUTION.replace(GET, "0.9"),
    "the_limits_of_the_pdf_for_all": SOLUTION.replace(
        'document["kind"], name', '"pdf", name'
    ),
    "the_average_of_the_document": """\
    scores = [one["confidence"] for one in document["fields"].values()]
    if document["conflict"] or sum(scores) / len(scores) < 0.9:
        return list(document["fields"])
    return []
""",
    "the_limit_itself_goes_too": SOLUTION.replace("] < limit", "] <= limit"),
    "zero_for_a_new_kind": SOLUTION.replace(
        "name))\n", "name), 0)\n"
    ),
    "a_new_kind_stops_the_function": SOLUTION.replace(
        GET, 'limits[(document["kind"], name)]'
    ),
    "no_limit_means_automatic": SOLUTION.replace(
        "limit is None or field", "limit is not None and field"
    ),
    "the_conflict_is_not_read": SOLUTION.replace(CONFLICT, ""),
    "a_conflict_sends_only_the_total": SOLUTION.replace(
        'return list(document["fields"])', 'return ["total"]'
    ),
    "a_sure_null_after_a_retry_passes": SOLUTION.replace(
        LOST, "lost = False"
    ),
    "every_null_goes_to_a_person": SOLUTION.replace(
        LOST, 'lost = field["value"] is None'
    ),
    "a_null_from_the_start_is_always_fine": SOLUTION.replace(
        "        if lost or",
        '        if field["value"] is None and not lost:\n'
        "            continue\n        if lost or",
    ),
    "every_retry_goes_to_a_person": SOLUTION.replace(
        LOST, 'lost = field["value"] != field["first"]'
    ),
    "one_doubtful_field_sends_all": SOLUTION.replace(
        "    return names\n",
        '    return list(document["fields"]) if names else []\n',
    ),
}
MESSAGES = {
    "one_limit_for_all": "For an order number of a PDF this is enough",
    "the_limits_of_the_pdf_for_all": "not enough for a scan",
    "the_average_of_the_document": "and only this one",
    "the_limit_itself_goes_too": "0.75 is the lowest one that is safe",
    "zero_for_a_new_kind": "Nobody has checked a photo yet",
    "a_new_kind_stops_the_function": "must not stop your function",
    "no_limit_means_automatic": "checks it at every confidence",
    "the_conflict_is_not_read": "The document contradicts itself",
    "a_conflict_sends_only_the_total": "checks all of them",
    "a_sure_null_after_a_retry_passes": "the value is lost all the same",
    "every_null_goes_to_a_person": "this None is a good answer",
    "a_null_from_the_start_is_always_fine": "like every other value",
    "every_retry_goes_to_a_person": "Nothing is lost",
    "one_doubtful_field_sends_all": "and only this one",
}
# These faults must fail one test only.
ONE_FAULT = (
    "the_limit_itself_goes_too",
    "zero_for_a_new_kind",
    "a_new_kind_stops_the_function",
    "the_conflict_is_not_read",
    "a_conflict_sends_only_the_total",
    "a_sure_null_after_a_retry_passes",
    "every_null_goes_to_a_person",
    "a_null_from_the_start_is_always_fine",
    "every_retry_goes_to_a_person",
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


def test_ce13_evaluation_passes_on_the_solution():
    result = run_evaluation(FOLDER / "solution.py")
    assert result.wasSuccessful(), result.failures + result.errors
    assert result.testsRun == 14


def test_ce13_evaluation_fails_on_the_exercise_file():
    result = run_evaluation(FOLDER / "exercise.py")
    assert len(result.failures) == 10
    assert not result.errors, "Every failure must carry its message."


@pytest.mark.parametrize("name", sorted(RIGHT_SOLUTIONS))
def test_ce13_another_right_answer_passes(name, tmp_path):
    assert RIGHT_SOLUTIONS[name] != SOLUTION
    result = run_body(RIGHT_SOLUTIONS[name], tmp_path)
    assert result.wasSuccessful(), result.failures + result.errors


@pytest.mark.parametrize("name", sorted(WRONG_SOLUTIONS))
def test_ce13_a_wrong_solution_fails_with_its_message(name, tmp_path):
    assert WRONG_SOLUTIONS[name] != SOLUTION
    result = run_body(WRONG_SOLUTIONS[name], tmp_path)
    assert result.failures and not result.errors
    shown = " ".join(text for _, text in result.failures)
    assert MESSAGES[name] in shown
    if name in ONE_FAULT:
        assert len(result.failures) == 1


def test_ce13_solution_is_the_exercise_with_the_todo_done():
    given = (FOLDER / "exercise.py").read_text(encoding="utf-8")
    solution = (FOLDER / "solution.py").read_text(encoding="utf-8")
    assert solution.startswith(given.split(TODO)[0])
    assert "TODO" not in solution

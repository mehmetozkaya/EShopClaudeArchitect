"""Prove the coding exercise CE14 with the test command of the repository.

The evaluation file runs against the solution and against two other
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
    / "ce14_merge_the_claims"
)
EVALUATE_MODULE = "ce14_evaluate"
TODO = "    # TODO:"
SOLUTION = """\
    entries = {}
    for claim in claims:
        key = (claim["supplier"], claim["topic"])
        entry = entries.setdefault(key, {"values": [], "contested": False})
        for one in entry["values"]:
            if one["value"] == claim["value"]:
                break
        else:
            one = {"value": claim["value"], "sources": []}
            entry["values"].append(one)
        source = (claim["source"], claim["date"])
        if source not in one["sources"]:
            one["sources"].append(source)
        entry["contested"] = len(entry["values"]) > 1
    return entries
"""
END = "    return entries\n"
NEW_SOURCE = """\
        if source not in one["sources"]:
            one["sources"].append(source)
"""


def picked(how):
    """The solution, and at the end only one value of every entry stays."""
    return SOLUTION.replace(END, f"""\
    for entry in entries.values():
        found = entry["values"]
        entry["values"] = [{how}]
""" + END)


RIGHT_SOLUTIONS = {
    "groups_first": """\
    groups = {}
    for claim in claims:
        group = groups.setdefault((claim["supplier"], claim["topic"]), {})
        sources = group.setdefault(claim["value"], [])
        if (claim["source"], claim["date"]) not in sources:
            sources.append((claim["source"], claim["date"]))
    return {
        key: {
            "values": [
                {"value": value, "sources": sources}
                for value, sources in group.items()
            ],
            "contested": len(group) > 1,
        }
        for key, group in groups.items()
    }
""",
    "a_source_as_a_list": SOLUTION.replace(
        '(claim["source"], claim["date"])', '[claim["source"], claim["date"]]'
    ),
}
WRONG_SOLUTIONS = {
    "the_newest_value_wins": picked(
        'max(found, key=lambda one: max(d for _, d in one["sources"]))'
    ),
    "the_first_value_wins": picked("found[0]"),
    "the_majority_wins": picked(
        'max(found, key=lambda one: len(one["sources"]))'
    ),
    "the_average": picked(
        '{"value": sum(one["value"] for one in found) / len(found), '
        '"sources": [pair for one in found for pair in one["sources"]]}'
    ),
    "a_second_source_gets_lost": SOLUTION.replace(
        'if source not in one["sources"]', 'if not one["sources"]'
    ),
    "the_date_gets_lost": SOLUTION.replace(
        '(claim["source"], claim["date"])', '(claim["source"], "")'
    ),
    "a_conflict_that_nobody_marks": SOLUTION.replace(
        'len(entry["values"]) > 1', "False"
    ),
    "two_sources_are_a_conflict": SOLUTION.replace(
        'len(entry["values"]) > 1',
        'sum(len(v["sources"]) for v in entry["values"]) > 1',
    ),
    "all_topics_of_a_supplier": SOLUTION.replace(
        'claim["topic"])', '"delivery days")'
    ),
    "the_same_source_two_times": SOLUTION.replace(
        NEW_SOURCE, '        one["sources"].append(source)\n'
    ),
    "the_values_sorted": SOLUTION.replace(END, """\
    for entry in entries.values():
        entry["values"].sort(key=lambda one: one["value"])
""" + END),
}
MESSAGES = {
    "the_newest_value_wins": "Do not pick one of them",
    "the_first_value_wins": "Do not pick one of them",
    "the_majority_wins": "The one source can be right",
    "the_average": "do not calculate a new one",
    "a_second_source_gets_lost": "none of them gets lost",
    "the_date_gets_lost": "with its source and its date",
    "a_conflict_that_nobody_marks": "The report must show it",
    "two_sources_are_a_conflict": "makes the value stronger",
    "all_topics_of_a_supplier": "are two topics",
    "the_same_source_two_times": "it stands there one time",
    "the_values_sorted": "The order is no judgment",
}
# These faults must fail one test only.
ONE_FAULT = (
    "two_sources_are_a_conflict",
    "all_topics_of_a_supplier",
    "the_same_source_two_times",
    "the_values_sorted",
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


def test_ce14_evaluation_passes_on_the_solution():
    result = run_evaluation(FOLDER / "solution.py")
    assert result.wasSuccessful(), result.failures + result.errors
    assert result.testsRun == 11


def test_ce14_evaluation_fails_on_the_exercise_file():
    result = run_evaluation(FOLDER / "exercise.py")
    assert len(result.failures) == 11
    assert not result.errors, "Every failure must carry its message."


@pytest.mark.parametrize("name", sorted(RIGHT_SOLUTIONS))
def test_ce14_another_right_answer_passes(name, tmp_path):
    assert RIGHT_SOLUTIONS[name] != SOLUTION
    result = run_body(RIGHT_SOLUTIONS[name], tmp_path)
    assert result.wasSuccessful(), result.failures + result.errors


@pytest.mark.parametrize("name", sorted(WRONG_SOLUTIONS))
def test_ce14_a_wrong_solution_fails_with_its_message(name, tmp_path):
    assert WRONG_SOLUTIONS[name] != SOLUTION
    result = run_body(WRONG_SOLUTIONS[name], tmp_path)
    assert result.failures and not result.errors
    shown = " ".join(text for _, text in result.failures)
    assert MESSAGES[name] in shown
    if name in ONE_FAULT:
        assert len(result.failures) == 1


def test_ce14_solution_is_the_exercise_with_the_todo_done():
    given = (FOLDER / "exercise.py").read_text(encoding="utf-8")
    solution = (FOLDER / "solution.py").read_text(encoding="utf-8")
    assert solution.startswith(given.split(TODO)[0])
    assert "TODO" not in solution

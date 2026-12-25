"""Prove the coding exercise CE11 with the test command of the repository.

The evaluation file runs against the solution and against three other
right answers, which must pass. It runs against the file of the
student and against thirteen wrong solutions, which must fail.
"""

import importlib.util
import sys
import unittest
from pathlib import Path

import pytest

FOLDER = (
    Path(__file__).resolve().parents[2]
    / "exercises"
    / "ce11_the_case_facts_block"
)
EVALUATE_MODULE = "ce11_evaluate"
TODO = "    # TODO:"
SOLUTION = """\
    facts = {}
    for result in results:
        number = result["order_id"]
        if result["tool"] == "lookup_order":
            order = facts.setdefault(number, {"refunds": []})
            order["status"] = result["status"]
            order["ordered"] = result["ordered"]
            order["paid"] = result["paid"]
        elif result["status"] == "Approved":
            facts[number]["refunds"].append(
                {"amount": result["amount"], "back_by": result["back_by"]}
            )
    return facts
"""
APPROVED = 'elif result["status"] == "Approved":'
KEEP = """\
            order["status"] = result["status"]
            order["ordered"] = result["ordered"]
            order["paid"] = result["paid"]
"""
REFUND = '{"amount": result["amount"], "back_by": result["back_by"]}'
RIGHT_SOLUTIONS = {
    "with_a_list_of_fields": SOLUTION.replace(
        KEEP,
        "            order.update({\n"
        "                field: result[field]\n"
        '                for field in ("status", "ordered", "paid")\n'
        "            })\n",
    ),
    "not_denied": SOLUTION.replace(
        APPROVED, 'elif result["status"] != "Denied":'
    ),
    "in_two_steps": """\
    facts = {}
    for one in results:
        if one["tool"] == "lookup_order":
            facts[one["order_id"]] = {
                "status": one["status"], "ordered": one["ordered"],
                "paid": one["paid"], "refunds": [],
            }
    for one in results:
        if one["tool"] == "process_refund" and one["status"] == "Approved":
            facts[one["order_id"]]["refunds"].append(
                {"amount": one["amount"], "back_by": one["back_by"]}
            )
    return facts
""",
}
WRONG_SOLUTIONS = {
    "every_field_of_every_result": """\
    facts = {}
    for result in results:
        facts.setdefault(result["order_id"], {"refunds": []}).update(result)
    return facts
""",
    "the_whole_lookup": SOLUTION.replace(
        KEEP, "            order.update(result)\n"
    ),
    "a_refund_changes_the_status": SOLUTION.replace(
        APPROVED,
        APPROVED + '\n            facts[number]["status"] = result["status"]',
    ),
    "whole_dollars": SOLUTION.replace(
        '= result["paid"]', '= round(result["paid"])'
    ),
    "the_first_status": SOLUTION.replace(
        'order["status"] = result["status"]',
        'order.setdefault("status", result["status"])',
    ),
    "a_lookup_starts_again": SOLUTION.replace(
        'facts.setdefault(number, {"refunds": []})',
        'facts[number] = {"refunds": []}',
    ),
    "a_denied_refund_stays": SOLUTION.replace(APPROVED, "else:"),
    "only_the_last_refund": SOLUTION.replace(
        '["refunds"].append(\n                ' + REFUND + "\n            )",
        '["refunds"] = [' + REFUND + "]",
    ),
    "one_entry_for_all_orders": SOLUTION.replace(
        'number = result["order_id"]', 'number = results[0]["order_id"]'
    ),
    "every_field_of_a_refund": SOLUTION.replace(REFUND, "result"),
    "the_refund_lowers_the_price": SOLUTION.replace(
        APPROVED,
        APPROVED + '\n            facts[number]["paid"] -= result["amount"]',
    ),
    "the_day_and_the_price_of_the_first_order": SOLUTION.replace(
        'result["ordered"]', 'results[0]["ordered"]'
    ).replace('result["paid"]', 'results[0]["paid"]'),
    "the_number_as_text": SOLUTION.replace(
        'number = result["order_id"]', 'number = str(result["order_id"])'
    ),
}
# The message that explains the fault of a wrong solution.
MESSAGES = {
    "every_field_of_every_result": "Approved is the status of the refund",
    "the_whole_lookup": "costs tokens each time",
    "a_refund_changes_the_status": "the order is still Delivered",
    "whole_dollars": "also the cents",
    "the_first_status": "The newest result counts",
    "a_lookup_starts_again": "it must stay in the facts",
    "a_denied_refund_stays": "it would read like a promise",
    "only_the_last_refund": "Keep both, one after the other",
    "one_entry_for_all_orders": "never mix",
    "every_field_of_a_refund": "two fields only",
    "the_refund_lowers_the_price": "does not change what the customer paid",
    "the_day_and_the_price_of_the_first_order": "never mix",
    "the_number_as_text": "as a number",
}
ONE_FAULT = (
    "whole_dollars",
    "the_first_status",
    "a_lookup_starts_again",
    "a_denied_refund_stays",
    "only_the_last_refund",
    "the_refund_lowers_the_price",
    "the_day_and_the_price_of_the_first_order",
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


def test_ce11_evaluation_passes_on_the_solution():
    result = run_evaluation(FOLDER / "solution.py")
    assert result.wasSuccessful(), result.failures + result.errors
    assert result.testsRun == 10


def test_ce11_evaluation_fails_on_the_exercise_file():
    result = run_evaluation(FOLDER / "exercise.py")
    assert len(result.failures) == 9
    assert not result.errors, "Every failure must carry its message."


@pytest.mark.parametrize("name", sorted(RIGHT_SOLUTIONS))
def test_ce11_another_right_answer_passes(name, tmp_path):
    assert RIGHT_SOLUTIONS[name] != SOLUTION
    result = run_body(RIGHT_SOLUTIONS[name], tmp_path)
    assert result.wasSuccessful(), result.failures + result.errors


@pytest.mark.parametrize("name", sorted(WRONG_SOLUTIONS))
def test_ce11_a_wrong_solution_fails_with_its_message(name, tmp_path):
    assert WRONG_SOLUTIONS[name] != SOLUTION
    result = run_body(WRONG_SOLUTIONS[name], tmp_path)
    assert result.failures and not result.errors
    shown = " ".join(text for _, text in result.failures)
    assert MESSAGES[name] in shown
    if name in ONE_FAULT:
        assert len(result.failures) == 1


def test_ce11_solution_is_the_exercise_with_the_todo_done():
    given = (FOLDER / "exercise.py").read_text(encoding="utf-8")
    solution = (FOLDER / "solution.py").read_text(encoding="utf-8")
    assert solution.startswith(given.split(TODO)[0])
    assert "TODO" not in solution

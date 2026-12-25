"""Tests of the escalation rules: one case for each rule, and the text."""

import re
from datetime import date
from pathlib import Path

import pytest

from eshopclaude.s12_context_escalation import escalation_demo
from eshopclaude.s12_context_escalation.criteria_block import (
    criteria_block,
    example,
)
from eshopclaude.s12_context_escalation.escalation_rules import (
    ASK,
    GO_ON,
    HAND_OVER,
    MAX_TRIES,
    OTHERWISE,
    RULES,
    load_cases,
    next_step,
)
from eshopclaude.shop_data import (
    load_customers,
    load_orders,
    load_refund_policy,
)

EXPECTED = {
    "asks-at-once": (HAND_OVER, 1),
    "two-customers": (ASK, 3),
    "price-of-another-shop": (HAND_OVER, 4),
    "refund-above-the-limit": (HAND_OVER, 4),
    "no-answer-from-the-service": (HAND_OVER, 2),
    "angry-and-simple": (GO_ON, None),
    "angry-and-says-it-now": (HAND_OVER, 1),
    "long-and-covered": (GO_ON, None),
    "the-policy-says-no": (GO_ON, None),
}


@pytest.fixture
def cases():
    return {case["id"]: case for case in load_cases()}


def case_with(**fields):
    """A case in which no rule applies, but for the given fields."""
    return {
        "asks_for_a_person": False, "customers_found": 1,
        "policy": "covers", "tries_without_progress": 0, **fields,
    }


def test_each_message_gets_its_step_and_its_rule(cases):
    assert {name: next_step(case) for name, case in cases.items()} == EXPECTED


def test_every_rule_decides_at_least_one_message(cases):
    decided = {next_step(case)[1] for case in cases.values()}
    assert decided == {None, 1, 2, 3, 4} and len(RULES) == 4


def test_an_angry_customer_with_a_simple_issue_stays_with_the_agent(cases):
    case = cases["angry-and-simple"]
    assert case["sentiment"] == "angry"
    assert next_step(case) == (GO_ON, None)
    # the same customer says it now
    assert next_step({**case, "asks_for_a_person": True}) == (HAND_OVER, 1)


def test_sentiment_and_confidence_change_nothing(cases):
    for case in cases.values():
        step = next_step(case)
        for sentiment in ("angry", "calm"):
            for confidence in (0.0, 1.0):
                other = {
                    **case, "sentiment": sentiment, "confidence": confidence,
                }
                assert next_step(other) == step
        bare = {
            key: value for key, value in case.items()
            if key not in ("sentiment", "confidence")
        }
        assert next_step(bare) == step


def test_a_wish_for_a_person_comes_before_everything_else():
    case = case_with(
        asks_for_a_person=True, customers_found=2, policy="silent",
        tries_without_progress=5,
    )
    assert next_step(case) == (HAND_OVER, 1)


def test_the_right_customer_comes_before_the_policy():
    case = case_with(customers_found=3, policy="silent")
    assert next_step(case) == (ASK, 3)


@pytest.mark.parametrize("tries", [2, 5, 50])
def test_the_agent_does_not_ask_the_same_question_forever(tries):
    case = case_with(customers_found=2, tries_without_progress=tries)
    assert next_step(case) == (HAND_OVER, 2)


@pytest.mark.parametrize("policy", ["silent", "a person decides", "unclear"])
def test_only_a_policy_that_covers_the_request_keeps_the_case(policy):
    assert next_step(case_with(policy=policy)) == (HAND_OVER, 4)


def test_no_customer_found_is_no_reason_to_hand_over():
    # the agent goes on: it asks the customer to check the address
    assert next_step(case_with(customers_found=0)) == (GO_ON, None)


def test_one_failed_try_is_not_enough():
    first = case_with(tries_without_progress=MAX_TRIES - 1)
    assert next_step(first) == (GO_ON, None)
    second = case_with(tries_without_progress=MAX_TRIES)
    assert next_step(second) == (HAND_OVER, 2)


def test_a_missing_field_is_an_error_and_no_silent_go_on():
    case = case_with()
    del case["policy"]
    with pytest.raises(KeyError, match="policy"):
        next_step(case)


# The messages fit the sample data


def test_the_messages_fit_the_sample_data(cases):
    orders = {order["id"]: order for order in load_orders()}
    names = [customer["name"] for customer in load_customers()]
    assert names.count("Maria Rossi") == 2
    assert orders[5005]["total"] == 677.99
    assert "677.99" in cases["refund-above-the-limit"]["known"]
    policy = load_refund_policy()
    assert "above 500 US dollars is decided by a person" in policy
    assert "in our own shop" in policy and "another shop" not in policy
    assert "not delivered yet cannot be refunded" in policy
    assert orders[5001]["deliveredAt"] is None
    assert orders[5003]["total"] == 179.99
    delivered = date.fromisoformat(orders[5003]["deliveredAt"][:10])
    assert (date(2026, 12, 8) - delivered).days == 14
    assert 5008 in orders


# The text for the system prompt


def test_the_block_has_every_rule_in_the_order_of_the_code():
    lines = criteria_block().splitlines()
    numbered = [line for line in lines if re.match(r"\d\. ", line)]
    assert numbered == [
        f"{number}. {rule.when} -> {rule.step}. {rule.how}"
        for number, rule in enumerate(RULES, start=1)
    ]
    assert OTHERWISE in lines


@pytest.mark.parametrize(
    ("number", "words"),
    [
        (1, ("clearly asks for a person", "no question", "nobody has verified",
             '"not verified"')),
        (2, (f"{MAX_TRIES} tries in a row", "what you tried")),
        (3, ("more than one customer", "one more detail", "Never pick")),
        (4, ("does not speak", "not clear", "a person", "Do not guess")),
    ],
)
def test_the_text_of_a_rule_names_what_its_check_reads(number, words):
    # it finds a sentence at the wrong rule; its meaning is read by a person
    text = f"{RULES[number - 1].when} {RULES[number - 1].how}"
    for one in words:
        assert one in text


def test_each_example_says_the_step_of_the_code(cases):
    block = criteria_block()
    chosen = [case for case in cases.values() if case["example"]]
    assert len(chosen) == 4 == block.count("<example>")
    for case in chosen:
        step, number = next_step(case)
        reason = f"Rule {number} applies." if number else "No rule applies."
        assert example(case) in block
        assert f"Step: {step}. {reason}" in example(case)
    # one example for each kind of step
    assert {next_step(case)[0] for case in chosen} == {HAND_OVER, ASK, GO_ON}


def test_an_example_follows_the_code_when_the_case_changes(cases):
    case = {**cases["two-customers"], "customers_found": 1}
    assert "Step: go on. No rule applies." in example(case)


# The two bad signs, and the README


def test_the_readme_shows_the_table_of_the_demo():
    path = Path(escalation_demo.__file__).with_name("README.md")
    text = path.read_text(encoding="utf-8")
    assert "\n".join(escalation_demo.report()) in text


def test_the_demo_shows_where_the_bad_signs_go_wrong():
    lines = escalation_demo.report()
    assert len(lines) == 1 + len(EXPECTED)
    rows = {line.split()[0]: line for line in lines[1:]}
    assert rows["angry-and-simple"].endswith("hand over")
    assert rows["price-of-another-shop"].split()[-4:] == [
        "go", "on", "go", "on",
    ]
    same = [
        sum(line[at:].startswith("same") for line in lines[1:])
        for at in (47, 62)
    ]
    assert same == [3, 2]

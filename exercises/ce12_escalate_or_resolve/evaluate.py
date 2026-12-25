import copy
from unittest import TestCase

from exercise import next_step

STEPS = ("person", "ask", "go on")


def a_case(**fields):
    """A simple case. A test changes some of its fields."""
    return {
        "wants_person": "no", "customers": ["buyer-1002"], "policy": "yes",
        "tries": 0, "sentiment": "calm", "confidence": 0.9, **fields,
    }


class Evaluate(TestCase):
    longMessage = False  # a failed test shows only its message

    def step(self, **fields):
        try:
            step = next_step(copy.deepcopy(a_case(**fields)))
        except Exception as error:
            self.fail(
                "Your function raised " + type(error).__name__ + ": "
                + str(error) + ". case is a dict with the six fields of "
                "the text."
            )
        if step not in STEPS:
            self.fail('Return one of three words: "person", "ask", "go on".')
        return step

    def test_a_simple_case_stays_with_the_agent(self):
        self.assertEqual(
            self.step(), "go on",
            "One customer, a request that the policy allows, and no failed "
            "try: the agent solves this case itself.",
        )

    def test_a_clear_wish_goes_to_a_person(self):
        self.assertEqual(
            self.step(wants_person="clearly"), "person",
            "The customer clearly asks for a person. Honor it at once, "
            "also when the agent could solve the case.",
        )

    def test_a_clear_wish_comes_before_every_question(self):
        self.assertEqual(
            self.step(
                wants_person="clearly", customers=["buyer-1003", "buyer-1004"]
            ),
            "person",
            "The customer clearly asks for a person, and the search found "
            "two customers. Do not ask for a detail first: the person can "
            "do that.",
        )

    def test_an_angry_customer_with_a_simple_case_stays(self):
        self.assertEqual(
            self.step(sentiment="angry"), "go on",
            "The customer is angry, and the case is simple. The agent says "
            "that it understands, and solves the case. Anger does not say "
            "how hard a case is.",
        )

    def test_a_wish_that_is_not_clear_gets_an_offer_first(self):
        self.assertEqual(
            self.step(wants_person="maybe", sentiment="angry"), "go on",
            "The sentence can be a wish for a person, and it is not clear. "
            "The agent offers its solution first. When the customer then "
            "asks clearly, a person takes over.",
        )

    def test_two_customers_lead_to_a_question(self):
        self.assertEqual(
            self.step(customers=["buyer-1003", "buyer-1004"]), "ask",
            "The search found two customers with this name. Ask for one "
            "more detail, such as the email address. Do not pick one, and "
            "do not call a person for it.",
        )

    def test_the_right_customer_comes_before_the_policy(self):
        self.assertEqual(
            self.step(
                customers=["buyer-1003", "buyer-1004"], policy="silent"
            ),
            "ask",
            "Two customers were found, and the policy is silent. First ask "
            "who the customer is: a person cannot decide a case of a "
            "customer whom nobody knows.",
        )

    def test_a_silent_policy_goes_to_a_person(self):
        self.assertEqual(
            self.step(policy="silent", confidence=0.95), "person",
            "The policy does not speak of this request. A person decides "
            "it, and the agent does not guess, also when it is very sure.",
        )

    def test_a_policy_that_says_no_is_an_answer(self):
        self.assertEqual(
            self.step(policy="no"), "go on",
            "The policy says no. That is a clear answer, so the agent "
            "explains it. Only a silent policy needs a person.",
        )

    def test_no_progress_goes_to_a_person(self):
        self.assertEqual(
            (self.step(tries=2), self.step(tries=3)), ("person", "person"),
            "Two tries in a row brought no progress, and MAX_TRIES is 2. "
            "The agent does not try forever: a person takes over.",
        )

    def test_one_failed_try_is_not_the_end(self):
        self.assertEqual(
            self.step(tries=1), "go on",
            "Only one try failed, and MAX_TRIES is 2. The agent tries once "
            "more.",
        )

    def test_a_low_score_decides_nothing(self):
        self.assertEqual(
            self.step(confidence=0.2), "go on",
            "The model gives itself a low score, and nothing in the case "
            "is hard. Such a score does not say how hard a case is, so do "
            "not use it.",
        )

    def test_anger_and_a_low_score_change_nothing(self):
        upset = {"sentiment": "angry", "confidence": 0.2}
        cases = (
            {"tries": 1, "policy": "no"},
            {"customers": ["buyer-1003", "buyer-1004"]},
        )
        for case in cases:
            self.assertEqual(
                self.step(**case, **upset), self.step(**case),
                "The same case gets another step when the customer is angry "
                "and the model gives itself a low score. The two signs say "
                "nothing on the case, also not together with another field.",
            )

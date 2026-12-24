import copy
from unittest import TestCase

from exercise import categories_to_switch_off


def some(category, accepted=0, dismissed=0, not_seen=0):
    """Findings of one category, with their labels."""
    labels = (
        ["accepted"] * accepted
        + ["dismissed"] * dismissed
        + ["open"] * not_seen
    )
    return [{"category": category, "label": label} for label in labels]


class Evaluate(TestCase):
    longMessage = False  # a failed test shows only its message

    def decide(self, findings):
        try:
            names = categories_to_switch_off(copy.deepcopy(findings))
        except ZeroDivisionError:
            self.fail(
                "Your function divides by zero. A category can have "
                "open findings only, so nobody has decided about it "
                "yet. Check the number of decisions before you divide."
            )
        except Exception as error:
            self.fail(
                "Your function raised " + type(error).__name__ + ": "
                + str(error) + ". It gets a list of dicts with the keys "
                "category and label. The list can be empty."
            )
        self.assertIsInstance(
            names,
            list,
            "Return a list with the names of the categories, also when "
            "it is empty or has one name only.",
        )
        return names

    def test_a_category_that_is_mostly_wrong_is_switched_off(self):
        findings = some("comments", accepted=2, dismissed=8)
        findings += some("behavior", accepted=9, dismissed=1)
        self.assertEqual(
            self.decide(findings),
            ["comments"],
            "comments has 8 dismissed findings of 10, and behavior has "
            "1 of 10. Only comments is wrong more often than right: "
            'return ["comments"].',
        )

    def test_a_large_category_that_is_mostly_right_stays(self):
        findings = some("behavior", accepted=30, dismissed=9)
        findings += some("comments", accepted=1, dismissed=6)
        self.assertEqual(
            self.decide(findings),
            ["comments"],
            "behavior has more dismissed findings than comments, 9 and "
            "6. But 30 of its 39 findings are right. Compare the share "
            "inside each category, and not the number.",
        )

    def test_open_findings_do_not_make_a_category_look_better(self):
        findings = some("tests", accepted=2, dismissed=4, not_seen=10)
        self.assertEqual(
            self.decide(findings),
            ["tests"],
            "Nobody has looked at the 10 open findings of tests, so "
            "they are neither right nor wrong. Of the 6 decided "
            "findings, 4 are dismissed: tests must go.",
        )

    def test_open_findings_do_not_make_a_category_look_worse(self):
        findings = some("customer data", accepted=5, dismissed=1, not_seen=8)
        self.assertEqual(
            self.decide(findings),
            [],
            "An open finding is no false positive: nobody has looked at "
            "it yet. Of the 6 decided findings of customer data, 5 are "
            "right, so this category stays.",
        )

    def test_half_right_and_half_wrong_stays(self):
        findings = some("tests", accepted=4, dismissed=4)
        self.assertEqual(
            self.decide(findings),
            [],
            "4 findings are right and 4 are wrong. That is not more "
            "often wrong than right, so the category stays: use >, and "
            "not >=.",
        )

    def test_too_few_decisions_say_nothing(self):
        findings = some("customer data", dismissed=2, not_seen=6)
        self.assertEqual(
            self.decide(findings),
            [],
            "customer data has 2 decisions, and MIN_DECISIONS is 5. Two "
            "false positives are too few to judge a category, so it "
            "stays on. An open finding is no decision.",
        )

    def test_five_decisions_are_enough(self):
        findings = some("style", accepted=1, dismissed=4)
        self.assertEqual(
            self.decide(findings),
            ["style"],
            "style has exactly 5 decisions, and MIN_DECISIONS is 5. So "
            "it can be judged, and 4 of the 5 are dismissed.",
        )

    def test_two_noisy_categories_come_in_the_order_of_the_alphabet(self):
        findings = some("style", accepted=1, dismissed=11)
        findings += some("comments", accepted=2, dismissed=8)
        self.assertEqual(
            self.decide(findings),
            ["comments", "style"],
            "style and comments are both wrong more often than right. "
            "Return both names, each one time, in the order of the "
            'alphabet: ["comments", "style"].',
        )

    def test_without_a_decision_nothing_is_switched_off(self):
        for findings in ([], some("tests", not_seen=7)):
            self.assertEqual(
                self.decide(findings),
                [],
                "There is no finding, or nobody has decided about one "
                "yet. Then no category can be judged: return an empty "
                "list.",
            )

from unittest import TestCase

from exercise import (
    FIRST_PROMPT,
    RULE_A,
    RULE_B,
    RULE_C,
    SECOND_INTRO,
    finding_line,
    review_prompt,
)

REFUND = "services/ordering/tools/refund_tool.py"
FINDINGS = [
    {"file": REFUND, "line": 13, "issue": "The refund is not checked."},
    {"file": REFUND, "line": 12, "issue": "The error has no category."},
    {"file": "services/catalog/search.py", "line": 7, "issue": "No limit."},
]


RULES = {"RULE_A": RULE_A, "RULE_B": RULE_B, "RULE_C": RULE_C}
NO_RULE = (
    "The earlier findings alone are not enough: the prompt must also "
    "say what to report. Choose one of the three rules of the file."
)
TWO_RULES = (
    "The prompt holds more than one rule, and these rules ask for "
    "different things. Choose one."
)
WRONG_RULE = {
    "RULE_A": (
        "RULE_A stops the repetition, but it loses problems: a finding "
        "that is still in the code is never named again, and a small "
        "new problem is left out. The review must keep every open "
        "problem, and say which one is new."
    ),
    "RULE_C": (
        "RULE_C looks only at the old findings: a problem that the new "
        "commits brought in is never reported. The review must also "
        "find what is new."
    ),
}


def lines_of(findings):
    return [finding_line(n, f) for n, f in enumerate(findings, start=1)]


class Evaluate(TestCase):
    longMessage = False  # a failed test shows only its message

    def prompt(self, earlier):
        try:
            text = review_prompt(earlier)
        except Exception as error:
            self.fail(
                "Your function raised " + type(error).__name__ + ": "
                + str(error) + ". It gets a list of dicts with the keys "
                "file, line and issue, and an empty list for the first "
                "run."
            )
        self.assertIsInstance(
            text, str, "review_prompt returns the prompt, as one text."
        )
        return text

    def test_the_first_run_gets_the_first_prompt(self):
        self.assertEqual(
            self.prompt([]),
            FIRST_PROMPT,
            "The first run has no earlier findings: return "
            "FIRST_PROMPT as it is.",
        )

    def test_every_earlier_finding_is_in_the_prompt(self):
        text = self.prompt(FINDINGS)
        for line in lines_of(FINDINGS):
            self.assertIn(
                line,
                text,
                "Every earlier finding must be in the prompt, with its "
                "file, its line and its issue, made by finding_line. "
                "Missing: " + line,
            )

    def test_the_findings_keep_their_numbers_and_their_order(self):
        text = self.prompt(FINDINGS)
        places = [text.find(line) for line in lines_of(FINDINGS)]
        self.assertEqual(
            places,
            sorted(places),
            "Number the findings from 1, in the order of the list, so "
            "that the prompt and the last review agree.",
        )

    def test_the_rule_says_what_to_report(self):
        text = self.prompt(FINDINGS)
        chosen = [name for name, rule in RULES.items() if rule in text]
        self.assertGreaterEqual(len(chosen), 1, NO_RULE)
        self.assertEqual(len(chosen), 1, TWO_RULES)
        self.assertEqual(chosen[0], "RULE_B", WRONG_RULE.get(chosen[0]))

    def test_the_prompt_starts_with_the_intro(self):
        text = self.prompt(FINDINGS)
        self.assertTrue(
            text.startswith(SECOND_INTRO),
            "A second run starts with SECOND_INTRO: it tells Claude "
            "that the pull request has new commits.",
        )

    def test_the_parts_are_in_order_with_empty_lines(self):
        start = SECOND_INTRO + "\n\n" + "\n".join(lines_of(FINDINGS))
        self.assertIn(
            self.prompt(FINDINGS),
            [start + "\n\n" + rule for rule in RULES.values()],
            "Return SECOND_INTRO, the lines of the findings, and your "
            "rule, with an empty line between the three parts, and "
            "nothing after the rule.",
        )

    def test_one_finding_is_enough_for_a_second_prompt(self):
        text = self.prompt(FINDINGS[:1])
        self.assertNotEqual(
            text,
            FIRST_PROMPT,
            "One earlier finding is enough: the run gets the second "
            "prompt, with that finding.",
        )
        self.assertIn(
            finding_line(1, FINDINGS[0]),
            text,
            "With one earlier finding, the prompt holds its line, with "
            "the number 1.",
        )

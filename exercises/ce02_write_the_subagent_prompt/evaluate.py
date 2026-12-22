import copy
import json
from unittest import TestCase

from exercise import FINDINGS, FINDINGS_HEAD, OBJECTIVE, build_subagent_prompt

OTHER_OBJECTIVE = "Compare the warranty of the suppliers."
CONTENT_KEYS = ["claim", "excerpt", "id", "source"]
SOURCE_KEYS = ["date", "document", "section"]


def many_findings(count):
    """A longer list of findings, each from its own document."""
    return [
        {
            "id": "N" + str(number),
            "claim": "Claim number " + str(number) + ".",
            "excerpt": "Excerpt number " + str(number) + ".",
            "document": "document_" + str(number) + ".md",
            "section": str(number) + ". Section",
            "date": "2026-11-" + str(10 + number),
        }
        for number in range(1, count + 1)
    ]


class Evaluate(TestCase):
    longMessage = False  # a failed test shows only its message

    def build(self, objective=OBJECTIVE, findings=None):
        if findings is None:
            findings = FINDINGS
        prompt = build_subagent_prompt(objective, copy.deepcopy(findings))
        self.assertIsInstance(
            prompt, str, "Return the prompt as one string."
        )
        return prompt

    def items(self, objective=OBJECTIVE, findings=None):
        prompt = self.build(objective, findings)
        self.assertIn(
            FINDINGS_HEAD,
            prompt,
            "Put the line FINDINGS_HEAD before the findings.",
        )
        block = prompt.split(FINDINGS_HEAD, 1)[1]
        try:
            items = json.loads(block)
        except ValueError:
            self.fail(
                "After the line FINDINGS_HEAD, the prompt must hold "
                "the findings as valid JSON and nothing else. "
                "Use json.dumps."
            )
        self.assertIsInstance(
            items, list, "The findings must be one JSON list."
        )
        return items

    def test_the_prompt_starts_with_the_objective(self):
        prompt = self.build()
        self.assertTrue(
            prompt.startswith(OBJECTIVE),
            "The subagent needs its task. Start the prompt with the "
            "objective.",
        )

    def test_the_objective_is_the_one_that_was_passed_in(self):
        prompt = self.build(objective=OTHER_OBJECTIVE)
        self.assertTrue(
            prompt.startswith(OTHER_OBJECTIVE),
            "Use the parameter objective, not the constant OBJECTIVE.",
        )

    def test_the_findings_come_after_the_head_as_json(self):
        self.items()

    def test_every_finding_is_in_the_prompt(self):
        ids = [item.get("id") for item in self.items()]
        self.assertEqual(
            ids,
            ["F1", "F2", "F3"],
            "The prompt must hold every finding, in the same order. "
            "A subagent does not see what the coordinator found: a "
            "finding that is not in the prompt does not exist for it.",
        )

    def test_a_long_list_of_findings_is_passed_in_full(self):
        findings = many_findings(12)
        ids = [item.get("id") for item in self.items(findings=findings)]
        self.assertEqual(
            ids,
            [finding["id"] for finding in findings],
            "Pass the complete findings, also when the list is long. "
            "Do not cut the list, and use the parameter findings.",
        )

    def test_the_claim_and_the_excerpt_are_unchanged(self):
        for item, finding in zip(self.items(), FINDINGS):
            self.assertEqual(
                item.get("claim"),
                finding["claim"],
                "Pass each claim as it is. Do not shorten it, and do "
                "not write its source into it.",
            )
            self.assertEqual(
                item.get("excerpt"),
                finding["excerpt"],
                "Pass each excerpt as it is.",
            )

    def test_each_finding_keeps_its_source(self):
        for item, finding in zip(self.items(), FINDINGS):
            self.assertEqual(
                item.get("source"),
                {
                    "document": finding["document"],
                    "section": finding["section"],
                    "date": finding["date"],
                },
                "Each finding needs its source: a dictionary "
                '"source" with "document", "section" and "date". '
                "Without it the report cannot say where a fact is from.",
            )

    def test_content_and_source_are_kept_apart(self):
        for item in self.items():
            self.assertEqual(
                sorted(item),
                CONTENT_KEYS,
                "A finding in the prompt has exactly four keys: "
                '"id", "claim", "excerpt" and "source". The document, '
                'the section and the date belong inside "source".',
            )
            self.assertEqual(
                sorted(item["source"]),
                SOURCE_KEYS,
                'The dictionary "source" has exactly three keys: '
                '"document", "section" and "date".',
            )

    def test_no_findings_gives_an_empty_list(self):
        self.assertEqual(
            self.items(findings=[]),
            [],
            "With no findings, the prompt still has the head and an "
            "empty JSON list. Then the subagent can see that nothing "
            "was found.",
        )

    def test_the_findings_of_the_caller_are_not_changed(self):
        findings = copy.deepcopy(FINDINGS)
        build_subagent_prompt(OBJECTIVE, findings)
        self.assertEqual(
            findings,
            FINDINGS,
            "Build new dictionaries for the prompt. Do not change the "
            "findings that the function gets.",
        )

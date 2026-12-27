import copy
from unittest import TestCase

from exercise import merge_claims

DAYS = "delivery days"
TERMS = ("harbor_dock_terms.md", "2026-11-10")
SURVEY = ("delivery_survey.md", "2026-12-17")
FORWARDER = ("transit_times.md", "2026-10-20")


def a_claim(value, source=TERMS, supplier="Harbor Dock", topic=DAYS):
    """One claim. source is a pair: the document and its date."""
    return {
        "supplier": supplier, "topic": topic, "value": value,
        "source": source[0], "date": source[1],
    }


class Evaluate(TestCase):
    longMessage = False  # a failed test shows only its message

    def merged(self, *claims):
        try:
            entries = merge_claims(copy.deepcopy(list(claims)))
        except Exception as error:
            self.fail(
                "Your function raised " + type(error).__name__ + ": "
                + str(error) + ". Every claim has the five fields of the text."
            )
        if not isinstance(entries, dict):
            self.fail("Return a dict. Its keys are (supplier, topic).")
        return entries

    def entry(self, *claims):
        """The entry of Harbor Dock, with a plain form of its values."""
        entry = self.merged(*claims).get(("Harbor Dock", DAYS))
        if entry is None:
            self.fail(
                'There is no entry with the key ("Harbor Dock", '
                '"delivery days"). The key has two parts: (supplier, topic).'
            )
        try:
            values = {
                one["value"]: [tuple(pair) for pair in one["sources"]]
                for one in entry["values"]
            }
            contested = entry["contested"]
        except (KeyError, TypeError, ValueError):
            self.fail(
                'An entry has "values" and "contested". Every value has '
                '"value" and "sources", and a source is a pair: (source, '
                "date)."
            )
        return values, contested

    def test_one_claim_keeps_its_source_and_its_date(self):
        values, _ = self.entry(a_claim(10))
        self.assertEqual(
            values, {10: [TERMS]},
            "One claim gives one value, with its source and its date.",
        )

    def test_one_claim_is_not_contested(self):
        _, contested = self.entry(a_claim(10))
        self.assertIs(
            contested, False, "One value alone is not contested: False.",
        )

    def test_the_same_value_from_two_sources_keeps_both(self):
        values, _ = self.entry(a_claim(10), a_claim(10, SURVEY))
        self.assertEqual(
            values, {10: [TERMS, SURVEY]},
            "Two sources say 10 days. This is one value with two sources, "
            "and none of them gets lost.",
        )

    def test_two_sources_that_agree_are_not_contested(self):
        _, contested = self.entry(a_claim(10), a_claim(10, SURVEY))
        self.assertIs(
            contested, False,
            "Two sources say the same. That makes the value stronger, and "
            "not contested.",
        )

    def test_two_values_are_both_kept(self):
        values, _ = self.entry(a_claim(10), a_claim(17, SURVEY))
        self.assertEqual(
            values, {10: [TERMS], 17: [SURVEY]},
            "One source says 10 days, and another one says 17. Keep both "
            "values, each with its own source. Do not pick one of them, and "
            "do not calculate a new one.",
        )

    def test_two_values_are_contested(self):
        _, contested = self.entry(a_claim(10), a_claim(17, SURVEY))
        self.assertIs(
            contested, True,
            "Two sources give two values. The report must show it: "
            "contested is True.",
        )

    def test_a_majority_does_not_win(self):
        values, contested = self.entry(
            a_claim(17, SURVEY), a_claim(10), a_claim(10, FORWARDER)
        )
        self.assertEqual(
            (values, contested),
            ({17: [SURVEY], 10: [TERMS, FORWARDER]}, True),
            "Two sources say 10, and one says 17. The one source can be "
            "right. Keep both values, and say that they are contested.",
        )

    def test_the_values_keep_their_order(self):
        entry = self.merged(a_claim(17, SURVEY), a_claim(10)).get(
            ("Harbor Dock", DAYS), {}
        )
        self.assertEqual(
            [one["value"] for one in entry.get("values", [])], [17, 10],
            "The values stand in the order in which they come up: 17 first "
            "here, and then 10. The order is no judgment.",
        )

    def test_another_topic_is_no_conflict(self):
        entries = self.merged(a_claim(10), a_claim(46, topic="price"))
        self.assertEqual(
            sorted(entries), [("Harbor Dock", DAYS), ("Harbor Dock", "price")],
            "10 days and 46 dollars are two topics. Each topic has an entry "
            "of its own.",
        )

    def test_another_supplier_is_no_conflict(self):
        entries = self.merged(a_claim(10), a_claim(45, supplier="Lotus Port"))
        self.assertEqual(
            sorted(entries), [("Harbor Dock", DAYS), ("Lotus Port", DAYS)],
            "Two suppliers need two different times. That is no conflict: "
            "each supplier has an entry of its own.",
        )

    def test_the_same_source_counts_one_time(self):
        values, _ = self.entry(a_claim(10), a_claim(10))
        self.assertEqual(
            values, {10: [TERMS]},
            "Both subagents read the same document. It is one source, so it "
            "stands there one time.",
        )

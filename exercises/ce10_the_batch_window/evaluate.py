import copy
from unittest import TestCase

from exercise import next_round


def result(custom_id, kind):
    """One result of the batch."""
    return {"custom_id": custom_id, "type": kind}


class Evaluate(TestCase):
    longMessage = False  # a failed test shows only its message

    def plan(self, documents, results):
        try:
            ways = next_round(copy.deepcopy(documents), copy.deepcopy(results))
        except Exception as error:
            self.fail(
                "Your function raised " + type(error).__name__ + ": "
                + str(error) + ". documents is a dict of hours, and results "
                'is a list of dicts with the keys "custom_id" and "type".'
            )
        if not (
            isinstance(ways, dict)
            and set(ways) == {"batch", "now"}
            and all(isinstance(one, list) for one in ways.values())
        ):
            self.fail(
                'Return a dict with two lists: {"batch": [...], "now": '
                "[...]}. A list can be empty."
            )
        return ways

    def test_a_document_with_a_record_does_not_go_out_again(self):
        ways = self.plan(
            {"alder-0417": 5, "lotus-1203": 5},
            [
                result("alder-0417", "succeeded"),
                result("lotus-1203", "errored"),
            ],
        )
        self.assertFalse(
            "alder-0417" in ways["batch"] + ways["now"],
            "alder-0417 succeeded, so its record is there. Send only the "
            "failed documents again: the others would cost their price a "
            "second time.",
        )

    def test_an_expired_document_goes_out_again(self):
        ways = self.plan(
            {"lotus-1203": 27}, [result("lotus-1203", "expired")]
        )
        self.assertEqual(
            ways["batch"] + ways["now"],
            ["lotus-1203"],
            "lotus-1203 expired: the 24 hours ran out before it had its "
            "turn, so nobody has read it. It must go out again.",
        )

    def test_a_document_with_an_error_goes_out_again(self):
        ways = self.plan(
            {"harbor-2260": 5}, [result("harbor-2260", "errored")]
        )
        self.assertEqual(
            ways["batch"] + ways["now"],
            ["harbor-2260"],
            "harbor-2260 has the type errored, so it has no record. It "
            "must go out again.",
        )

    def test_the_results_come_in_another_order(self):
        ways = self.plan(
            {"alder-0417": 3, "harbor-2231": 3, "lotus-1203": 3},
            [
                result("lotus-1203", "succeeded"),
                result("alder-0417", "errored"),
                result("harbor-2231", "succeeded"),
            ],
        )
        self.assertEqual(
            ways["batch"] + ways["now"],
            ["alder-0417"],
            "Only alder-0417 failed. The results can come in any order, "
            "so the first result does not belong to the first document. "
            "Find each result by its custom_id.",
        )

    def test_a_young_document_can_wait_for_the_next_batch(self):
        self.assertEqual(
            self.plan({"lotus-1203": 2}, [result("lotus-1203", "errored")]),
            {"batch": ["lotus-1203"], "now": []},
            "lotus-1203 arrived 2 hours ago, so 28 hours of the promise "
            "are left. Another batch takes 24 hours at most. It is in "
            "time, and it costs half the price.",
        )

    def test_an_old_document_cannot_wait_for_a_batch(self):
        self.assertEqual(
            self.plan({"lotus-1203": 26}, [result("lotus-1203", "expired")]),
            {"batch": [], "now": ["lotus-1203"]},
            "lotus-1203 arrived 26 hours ago, so 4 hours of the promise "
            "are left. Most batches are ready much earlier, but nobody "
            "promises it: a batch can take 24 hours. Send it now.",
        )

    def test_the_whole_window_must_fit(self):
        self.assertEqual(
            self.plan({"lotus-1203": 7}, [result("lotus-1203", "errored")]),
            {"batch": [], "now": ["lotus-1203"]},
            "lotus-1203 arrived 7 hours ago. 23 hours of the promise are "
            "left, and a batch can take 24. That is one hour too few.",
        )

    def test_exactly_24_hours_are_enough(self):
        self.assertEqual(
            self.plan({"lotus-1203": 6}, [result("lotus-1203", "errored")]),
            {"batch": ["lotus-1203"], "now": []},
            "lotus-1203 arrived 6 hours ago. Exactly 24 hours are left, "
            "and a batch takes 24 hours at most. So the next batch is "
            "still in time: use >=, and not >.",
        )

    def test_both_ways_in_the_order_of_the_documents(self):
        self.assertEqual(
            self.plan(
                {
                    "lotus-1203": 9, "alder-0417": 4,
                    "harbor-2231": 7, "harbor-2260": 3,
                },
                [
                    result("harbor-2260", "errored"),
                    result("harbor-2231", "errored"),
                    result("alder-0417", "errored"),
                    result("lotus-1203", "errored"),
                ],
            ),
            {
                "batch": ["alder-0417", "harbor-2260"],
                "now": ["lotus-1203", "harbor-2231"],
            },
            "All four documents failed. Two of them are young enough for "
            "the next batch, and two are not. Keep the order of documents "
            "in both lists, and not the order of the results.",
        )

    def test_without_a_failure_nothing_goes_out(self):
        for documents in ({}, {"alder-0417": 29}):
            results = [result(one, "succeeded") for one in documents]
            self.assertEqual(
                self.plan(documents, results),
                {"batch": [], "now": []},
                "No document failed, so nothing goes out again: both "
                "lists are empty.",
            )

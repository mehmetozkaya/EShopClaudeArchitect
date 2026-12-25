import copy
from unittest import TestCase

from exercise import case_facts


def lookup(order_id, status="Delivered", ordered="2026-11-22", paid=69.90):
    """The result of a lookup, with two fields that nobody needs."""
    return {
        "tool": "lookup_order", "order_id": order_id, "status": status,
        "ordered": ordered, "paid": paid,
        "carrier": "sample-post", "campaign": "autumn-desk",
    }


def refund(order_id, amount=34.95, back_by="2026-12-14", status="Approved"):
    """The result of a refund."""
    return {
        "tool": "process_refund", "order_id": order_id, "status": status,
        "amount": amount, "back_by": back_by,
    }


class Evaluate(TestCase):
    longMessage = False  # a failed test shows only its message

    def facts(self, results):
        try:
            facts = case_facts(copy.deepcopy(results))
        except Exception as error:
            self.fail(
                "Your function raised " + type(error).__name__ + ": "
                + str(error) + ". results is a list of dicts, and each one "
                'has the keys "tool", "order_id" and "status".'
            )
        if not isinstance(facts, dict) or not all(
            isinstance(one, dict) for one in facts.values()
        ):
            self.fail(
                "Return a dict: its keys are the order numbers, and each "
                "value is a dict with the facts of this order."
            )
        return facts

    def order(self, results, number=5011):
        facts = self.facts(results)
        if number not in facts:
            self.fail(
                f"Order {number} was looked up, and it has no entry. Its "
                "number is the key of its entry, as a number."
            )
        return facts[number]

    def refunds(self, order):
        """The refunds of an order, each one with two fields."""
        refunds = order.get("refunds")
        if isinstance(refunds, list) and any(
            isinstance(one, dict) and set(one) - {"amount", "back_by"}
            for one in refunds
        ):
            self.fail(
                "Each refund in the list refunds has two fields only, "
                "amount and back_by. The tool, the order number and the "
                "status of the refund stay out."
            )
        return refunds

    def test_an_order_keeps_its_exact_values(self):
        order = self.order([lookup(5011)])
        self.assertEqual(
            (order.get("status"), order.get("ordered"), order.get("paid")),
            ("Delivered", "2026-11-22", 69.90),
            "Order 5011 is Delivered, was ordered on 2026-11-22, and cost "
            "69.90. Keep the values as they are, also the cents and the day.",
        )

    def test_a_refund_keeps_its_amount_and_its_day(self):
        order = self.order([lookup(5011), refund(5011)])
        self.assertEqual(
            self.refunds(order),
            [{"amount": 34.95, "back_by": "2026-12-14"}],
            "The refund of 34.95 is approved, and the money is back by "
            "2026-12-14. Both values belong into the list refunds.",
        )

    def test_the_status_of_a_refund_is_not_the_status_of_the_order(self):
        order = self.order([lookup(5011), refund(5011)])
        self.assertEqual(
            order.get("status"),
            "Delivered",
            "Both results have a field status. Approved is the status of "
            "the refund, and the order is still Delivered.",
        )

    def test_what_nobody_needs_stays_out(self):
        order = self.order([lookup(5011), refund(5011)])
        self.assertEqual(
            set(order),
            {"status", "ordered", "paid", "refunds"},
            "Each order has the four fields status, ordered, paid and "
            "refunds, and no other one. The block stands in every request, "
            "so a carrier or a campaign costs tokens each time.",
        )

    def test_every_order_has_an_entry_of_its_own(self):
        facts = self.facts([
            lookup(5011, paid=120.00),
            lookup(5012, "Shipped", "2026-11-28", 249.00),
            refund(5011, 35.00), refund(5012, 30.00, "2026-12-15"),
        ])
        for order in facts.values():
            self.refunds(order)
        self.assertEqual(
            {
                number: {
                    name: order.get(name)
                    for name in ("status", "ordered", "paid", "refunds")
                }
                for number, order in facts.items()
            },
            {
                5011: {
                    "status": "Delivered", "ordered": "2026-11-22",
                    "paid": 120.00,
                    "refunds": [{"amount": 35.00, "back_by": "2026-12-14"}],
                },
                5012: {
                    "status": "Shipped", "ordered": "2026-11-28",
                    "paid": 249.00,
                    "refunds": [{"amount": 30.00, "back_by": "2026-12-15"}],
                },
            },
            "The customer has two orders, 5011 and 5012. Each one has its "
            "own status, day, price and refund, and the facts of one order "
            "never mix with those of the other one. A refund does not "
            "change what the customer paid.",
        )

    def test_the_newest_status_counts(self):
        order = self.order([
            lookup(5011, "Processing"), lookup(5011, "Shipped"),
        ])
        self.assertEqual(
            order.get("status"),
            "Shipped",
            "Order 5011 was looked up two times: first it was Processing, "
            "then Shipped. The newest result counts.",
        )

    def test_a_new_lookup_keeps_the_refund(self):
        order = self.order([
            lookup(5011), refund(5011), lookup(5011),
        ])
        self.assertEqual(
            self.refunds(order),
            [{"amount": 34.95, "back_by": "2026-12-14"}],
            "Order 5011 was looked up again after its refund. The refund "
            "is still booked, so it must stay in the facts.",
        )

    def test_two_refunds_of_one_order_both_stay(self):
        order = self.order([
            lookup(5011), refund(5011, 34.95), refund(5011, 5.00),
        ])
        self.assertEqual(
            self.refunds(order),
            [
                {"amount": 34.95, "back_by": "2026-12-14"},
                {"amount": 5.00, "back_by": "2026-12-14"},
            ],
            "Order 5011 has two approved refunds, 34.95 and 5.00. Keep "
            "both, one after the other: a sum loses the single amounts.",
        )

    def test_a_refund_that_was_denied_is_no_fact(self):
        order = self.order([
            lookup(5011), refund(5011, 900.00, None, "Denied"),
        ])
        self.assertEqual(
            self.refunds(order),
            [],
            "The refund of 900.00 was denied, so no money comes back. In "
            "the block it would read like a promise.",
        )

    def test_without_a_result_there_is_no_fact(self):
        self.assertEqual(
            self.facts([]),
            {},
            "There is no tool result, so there is no fact: return an empty "
            "dict.",
        )

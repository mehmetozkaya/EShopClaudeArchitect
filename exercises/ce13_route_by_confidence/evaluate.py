import copy
from unittest import TestCase

from exercise import LIMITS, for_a_person


def a_field(value, confidence, first="the same"):
    """One field. Without a retry, the first value is the value now."""
    return {
        "first": value if first == "the same" else first,
        "value": value, "confidence": confidence,
    }


def a_document(kind="pdf", conflict=False, **fields):
    """A document with three sure values. A test changes some of them."""
    return {"kind": kind, "conflict": conflict, "fields": {
        "order_number": a_field("PO-7714", 0.98),
        "due_date": a_field("2027-01-14", 0.98),
        "total": a_field(1327.2, 0.98),
        **fields,
    }}


class Evaluate(TestCase):
    longMessage = False  # a failed test shows only its message

    def names(self, document, limits=None, advice=""):
        table = LIMITS if limits is None else limits
        try:
            names = for_a_person(copy.deepcopy(document), dict(table))
        except Exception as error:
            self.fail(
                "Your function raised " + type(error).__name__ + ": "
                + str(error) + "." + advice
            )
        if not isinstance(names, list):
            self.fail("Return a list with the names of the fields.")
        return names

    def test_sure_values_of_a_pdf_are_automatic(self):
        self.assertEqual(
            self.names(a_document()), [],
            "All three values of this PDF are above their limits. A person "
            "checks none of them.",
        )

    def test_a_value_below_its_limit_goes_to_a_person(self):
        self.assertEqual(
            self.names(a_document(due_date=a_field("2027-01-14", 0.60))),
            ["due_date"],
            "The due date has a confidence of 0.60, and its limit is 0.90. "
            "A person checks this field, and only this one.",
        )

    def test_the_limit_itself_is_safe(self):
        self.assertEqual(
            self.names(a_document(total=a_field(82.5, 0.75))), [],
            "The confidence is 0.75, and 0.75 is the lowest one that is "
            "safe. So the value is automatic.",
        )

    def test_every_field_has_its_own_limit(self):
        self.assertEqual(
            self.names(a_document(
                order_number=a_field("PO-7714", 0.85),
                due_date=a_field("2027-01-14", 0.85),
            )),
            ["due_date"],
            "Both values have a confidence of 0.85. For an order number of "
            "a PDF this is enough, and for a due date it is not.",
        )

    def test_every_kind_of_document_has_its_own_limit(self):
        fields = {
            "due_date": a_field("2027-01-14", 0.92),
            "total": a_field(82.5, 0.80),
        }
        scan = {"kind": "scan", "conflict": False, "fields": fields}
        pdf = {**scan, "kind": "pdf"}
        self.assertEqual(
            (self.names(pdf), self.names(scan)), ([], ["due_date", "total"]),
            "The same two confidences are enough for a PDF, and they are "
            "not enough for a scan.",
        )

    def test_no_limit_means_no_confidence_is_enough(self):
        self.assertEqual(
            self.names(a_document(
                "scan", order_number=a_field("PO-7774", 1.0)
            )),
            ["order_number"],
            "The order number of a scan has no safe limit: in the labeled "
            "set, wrong values were as sure as right ones. A person checks "
            "it at every confidence.",
        )

    def test_a_new_kind_of_document_goes_to_a_person(self):
        self.assertEqual(
            self.names(a_document("photo"), advice=(
                " The table has no limit for a photo, and this must not "
                "stop your function."
            )),
            ["order_number", "due_date", "total"],
            "Nobody has checked a photo yet, so the table has no limit for "
            "it. A person checks every field.",
        )

    def test_a_conflict_sends_every_field(self):
        self.assertEqual(
            self.names(a_document(conflict=True)),
            ["order_number", "due_date", "total"],
            "The document contradicts itself. Nobody knows which of its "
            "values is wrong, so a person checks all of them, also the "
            "sure ones.",
        )

    def test_a_value_that_a_retry_lost_goes_to_a_person(self):
        self.assertEqual(
            self.names(a_document(
                order_number=a_field(None, 0.99, first="7752")
            )),
            ["order_number"],
            "The first answer had the order number 7752, and after the "
            "retry the value is None. The confidence is high, and the value "
            "is lost all the same: a person checks it.",
        )

    def test_a_sure_null_is_a_good_answer(self):
        self.assertEqual(
            self.names(a_document(due_date=a_field(None, 0.97))), [],
            "Both answers found no due date, and the model is sure. Many "
            "invoices print none, so this None is a good answer.",
        )

    def test_a_null_that_is_not_sure_goes_to_a_person(self):
        self.assertEqual(
            self.names(a_document(due_date=a_field(None, 0.55))),
            ["due_date"],
            "The model found no due date, and it is not sure: 0.55, and "
            "the limit is 0.90. A None has a confidence like every other "
            "value. Perhaps the paper prints a date.",
        )

    def test_a_retry_that_found_another_value_is_no_loss(self):
        self.assertEqual(
            self.names(a_document(
                order_number=a_field("PO-7752", 0.96, first="7752")
            )),
            [],
            "The retry gave the order number its right form. Nothing is "
            "lost, and the confidence is above the limit.",
        )

    def test_the_names_keep_the_order_of_the_document(self):
        document = {"kind": "scan", "conflict": False, "fields": {
            "total": a_field(82.5, 0.5),
            "order_number": a_field("PO-7714", 0.9),
            "due_date": a_field("2027-01-14", 0.5),
        }}
        self.assertEqual(
            self.names(document), ["total", "order_number", "due_date"],
            "Return the names in the order in which the document has them.",
        )

    def test_the_limits_come_from_the_table_that_is_given(self):
        table = {("pdf", "total"): 0.99}
        fields = {"total": a_field(82.5, 0.98)}
        document = {"kind": "pdf", "conflict": False, "fields": fields}
        self.assertEqual(
            self.names(document, table), ["total"],
            "The function gets its table as limits. Next month the team "
            "checks new documents, and the numbers in it change.",
        )

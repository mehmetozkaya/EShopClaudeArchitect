import copy
from unittest import TestCase

from exercise import wrong_fields

INVOICE = {
    "kind": "invoice",
    "kind_detail": None,
    "supplier": "Alder Peripherals",
    "due_date": "2026-12-04",
    "amounts": [8200.0, 220.0],
    "total": 8420.0,
}


class Evaluate(TestCase):
    longMessage = False  # a failed test shows only its message

    def check(self, record):
        try:
            names = wrong_fields(copy.deepcopy(record))
        except KeyError as error:
            self.fail(
                "Your function raised KeyError: " + str(error) + ". A "
                "field can be missing in the record. Look if it is there "
                "before you read it, for example with record.get(name)."
            )
        except Exception as error:
            self.fail(
                "Your function raised " + type(error).__name__ + ": "
                + str(error) + ". A value can be None. Check this before "
                "you calculate with it."
            )
        self.assertIsInstance(
            names,
            list,
            "Return a list with the names of the wrong fields, also when "
            "it is empty or has one name only.",
        )
        return names

    def test_a_right_record_has_no_wrong_field(self):
        self.assertEqual(
            self.check(INVOICE),
            [],
            "This record is right: 8200.0 and 220.0 are 8420.0, and "
            "kind_detail is None because an invoice needs no detail. "
            "Return an empty list.",
        )

    def test_a_missing_due_date_is_an_honest_answer(self):
        self.assertEqual(
            self.check({**INVOICE, "due_date": None}),
            [],
            "due_date is None: this invoice prints no such day. That is "
            "an honest answer, and no error. A program that refuses None "
            "here leaves the model only one way out: to invent a date.",
        )

    def test_a_total_must_be_there(self):
        self.assertEqual(
            self.check({**INVOICE, "total": None}),
            ["total"],
            "Every document has a total. When it is None, the reading "
            'failed, so return ["total"]. If every field may be None, '
            "nobody sees such a mistake.",
        )

    def test_a_supplier_must_be_there(self):
        self.assertEqual(
            self.check({**INVOICE, "supplier": None}),
            ["supplier"],
            "Every document names its supplier. None means here that the "
            'reading failed: return ["supplier"].',
        )

    def test_the_amounts_must_be_there(self):
        self.assertEqual(
            self.check({**INVOICE, "amounts": None}),
            ["amounts"],
            "Every document has amounts. None means here that the reading "
            'failed: return ["amounts"]. There is nothing to add up, so '
            "nobody can say that the total is wrong.",
        )

    def test_every_field_can_be_left_out(self):
        for name in INVOICE:
            record = dict(INVOICE)
            del record[name]
            self.assertEqual(
                self.check(record),
                [name],
                "The field " + name + " is not in the record at all. The "
                "model can leave out every field, so look for all names "
                'of FIELDS: return ["' + name + '"].',
            )

    def test_a_field_that_is_left_out_is_wrong(self):
        record = dict(INVOICE)
        del record["due_date"]
        self.assertEqual(
            self.check(record),
            ["due_date"],
            "The field due_date is not in the record at all. That is not "
            "the same as None: nobody can say if the document has no such "
            "day, or if the model forgot the field.",
        )

    def test_an_unknown_kind_is_wrong(self):
        self.assertEqual(
            self.check({**INVOICE, "kind": "proforma invoice"}),
            ["kind"],
            'kind is "proforma invoice", and KINDS does not have it. A '
            "program can only work with the words that it knows: return "
            '["kind"].',
        )

    def test_other_needs_its_detail(self):
        self.assertEqual(
            self.check({**INVOICE, "kind": "other"}),
            ["kind_detail"],
            'kind is "other", and kind_detail is None. Then nobody knows '
            'what the document is: return ["kind_detail"].',
        )

    def test_other_with_its_detail_is_right(self):
        record = {
            **INVOICE, "kind": "other", "kind_detail": "proforma invoice",
        }
        self.assertEqual(
            self.check(record),
            [],
            '"other" is one of the KINDS, and kind_detail says which kind '
            "it is. So a new kind of document gets through without a new "
            "schema: return an empty list.",
        )

    def test_amounts_that_do_not_fit_the_total(self):
        self.assertEqual(
            self.check({**INVOICE, "amounts": [8200.0]}),
            ["total"],
            "The amounts add up to 8200.0, and the total is 8420.0. Every "
            "field has the right form, so no schema finds this error. "
            'Your program must add up: return ["total"].',
        )

    def test_cents_are_compared_as_cents(self):
        self.assertEqual(
            self.check({**INVOICE, "amounts": [0.1, 0.2], "total": 0.3}),
            [],
            "0.1 + 0.2 is 0.30000000000000004 in Python. Round the sum to "
            "two places before you compare it: round(value, 2).",
        )

    def test_all_wrong_fields_come_together(self):
        record = {
            **INVOICE, "kind": "other", "supplier": None, "total": 9000.0,
        }
        self.assertEqual(
            self.check(record),
            ["kind_detail", "supplier", "total"],
            "Three fields are wrong here. Do not stop at the first one, "
            "and return the names in the order of FIELDS: "
            '["kind_detail", "supplier", "total"].',
        )

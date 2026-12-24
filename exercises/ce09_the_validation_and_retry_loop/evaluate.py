import copy
from unittest import TestCase

from exercise import read_invoice

DOCUMENT = (
    "HARBOR DOCK SUPPLY\n"
    "Invoice HD/2026/2260, 2 December 2026\n"
    "60 docking stations: 2,760.00. Discount: -138.00\n"
    "Total: 2,622.00 USD. Due date: 16 December 2026"
)
OUR_NUMBER = "Supplier number at your company: S-1050"
WITH_NUMBER = DOCUMENT + "\n" + OUR_NUMBER
RIGHT = {
    "supplier_number": "S-1050",
    "invoice_date": "2026-12-02",
    "due_date": "2026-12-16",
    "amounts": [2760.0, -138.0],
    "total": 2622.0,
    "goods": "docks, 60 pieces",
}
WRONG_TOTAL = {**RIGHT, "amounts": [2760.0]}
WRONG_DATE = {**RIGHT, "due_date": "2026-01-16"}
WRONG_SUM = {**RIGHT, "amounts": [2760.0, -183.0]}
NO_NUMBER = {**RIGHT, "supplier_number": None}
INVENTED = {**WRONG_TOTAL, "supplier_number": "S-0000"}


class Evaluate(TestCase):
    longMessage = False  # a failed test shows only its message

    def read(self, *records, document=WITH_NUMBER):
        """Run the function. The model answers with these records."""
        messages = []

        def ask_model(message):
            if len(messages) == len(records):
                self.fail(
                    "Your function asked the model "
                    + str(len(messages) + 1)
                    + " times. The first reading and MAX_RETRIES (2) more "
                    "are the limit. After them a person takes over."
                )
            messages.append(message)
            return copy.deepcopy(records[len(messages) - 1])

        try:
            answer = read_invoice(ask_model, document)
        except AssertionError:
            raise
        except Exception as error:
            self.fail(
                "Your function raised " + type(error).__name__ + ": "
                + str(error) + ". The message to the model is one string, "
                "and a record is a dict."
            )
        if not (isinstance(answer, tuple) and len(answer) == 2):
            self.fail(
                'Return two values: "accepted" or "person", and the last '
                'record. For example: return "accepted", record'
            )
        return answer[0], answer[1], messages

    def test_a_right_record_is_accepted_at_once(self):
        goes_to, record, messages = self.read(RIGHT, RIGHT, RIGHT)
        self.assertEqual(
            (goes_to, record, len(messages)),
            ("accepted", RIGHT, 1),
            "The first record has no error. Accept it, and do not ask the "
            "model again: every request costs money.",
        )

    def test_a_wrong_total_is_solved_by_a_retry(self):
        goes_to, record, _ = self.read(WRONG_TOTAL, RIGHT, RIGHT)
        self.assertEqual(
            (goes_to, record),
            ("accepted", RIGHT),
            "The first record left out the discount, and the invoice "
            "prints it. So the model can correct this error when it reads "
            "the invoice again. Then accept the new record.",
        )

    def test_the_retry_holds_the_document(self):
        _, _, messages = self.read(WRONG_TOTAL, RIGHT, RIGHT)
        self.assertTrue(
            len(messages) > 1
            and "Discount: -138.00" in messages[1]
            and OUR_NUMBER in messages[1],
            "The second message does not hold the document. The model "
            "remembers nothing, so it cannot read the invoice again "
            "without it.",
        )

    def test_the_retry_holds_the_failed_record(self):
        _, _, messages = self.read(WRONG_TOTAL, RIGHT, RIGHT)
        self.assertTrue(
            len(messages) > 1 and "docks, 60 pieces" in messages[1],
            "The second message does not hold the record that failed. "
            "Without it, the model does not know what it wrote the first "
            "time. json.dumps(record) turns a record into text.",
        )

    def test_the_retry_holds_the_exact_error(self):
        _, _, messages = self.read(WRONG_TOTAL, RIGHT, RIGHT)
        self.assertTrue(
            len(messages) > 1
            and "add up to 2760.0, and total is 2622.0" in messages[1],
            "The second message does not say what is wrong. Give the model "
            'the text in "message" of each error. "The record is not '
            'valid" would not tell it where to look.',
        )

    def test_a_missing_value_goes_to_a_person_without_a_retry(self):
        goes_to, record, messages = self.read(
            NO_NUMBER, RIGHT, RIGHT, document=DOCUMENT
        )
        self.assertEqual(
            (goes_to, record, len(messages)),
            ("person", NO_NUMBER, 1),
            "supplier_number is None: this invoice does not print the "
            "number. Another try cannot find it there, and the model could "
            "invent one. Send the record to a person at once.",
        )

    def test_the_second_retry_gets_the_newest_error(self):
        goes_to, record, messages = self.read(WRONG_TOTAL, WRONG_DATE, RIGHT)
        self.assertEqual(
            (goes_to, record),
            ("accepted", RIGHT),
            "Two retries are allowed, and the second one solved the last "
            "error. Accept this record.",
        )
        self.assertTrue(
            "2026-01-16 is before" in messages[2],
            "The third message must name the error of the second record: "
            "the due date. Find the errors again after every answer of "
            "the model.",
        )

    def test_after_two_retries_a_person_takes_over(self):
        goes_to, record, _ = self.read(WRONG_TOTAL, WRONG_DATE, WRONG_SUM)
        self.assertEqual(
            (goes_to, record),
            ("person", WRONG_SUM),
            "The record still has an error after two retries. Never accept "
            'it: return "person" and the last record.',
        )

    def test_a_missing_value_in_a_later_record_ends_the_loop(self):
        goes_to, record, _ = self.read(
            INVENTED, NO_NUMBER, RIGHT, document=DOCUMENT
        )
        self.assertEqual(
            (goes_to, record),
            ("person", NO_NUMBER),
            "The first record had an invented supplier number and a wrong "
            "total. The second one is honest: supplier_number is None. "
            "Check this after every answer of the model, and not only "
            "after the first one.",
        )

"""Coding exercise: the validation and retry loop.

A model reads the invoices of our suppliers and gives us records. Some
records have errors. Decide what happens with each record: it is right,
the model reads the document again, or a person takes over. Complete
the function read_invoice at the end of this file. No model is called:
the tests give you a function that answers in its place.
"""

import json

MAX_RETRIES = 2


def first_message(document):
    """The first message to the model, for one document."""
    return "Record this invoice.\n\n" + document


def find_errors(record):
    """Every error of a record: the field, and what is wrong with it.

    For example: [{"field": "total", "message": "the amounts add up to
    2760.0, and total is 2622.0"}]. The list is empty for a right record.
    """
    errors = []
    if record["supplier_number"] is None:
        errors.append({
            "field": "supplier_number",
            "message": "supplier_number is None",
        })
    if record["due_date"] < record["invoice_date"]:
        errors.append({
            "field": "due_date",
            "message": f"due_date {record['due_date']} is before "
            f"invoice_date {record['invoice_date']}",
        })
    amounts = round(sum(record["amounts"]), 2)
    if amounts != record["total"]:
        errors.append({
            "field": "total",
            "message": f"the amounts add up to {amounts}, "
            f"and total is {record['total']}",
        })
    return errors


def read_invoice(ask_model, document):
    """Read one invoice, and say where its record goes.

    ask_model(message) sends one message to the model, and returns the
    record as a dict. The model remembers nothing: it knows only what
    stands in this one message.

    Return two values: "accepted" or "person", and the last record.
    """
    record = ask_model(first_message(document))
    # TODO: decide what happens when the record has errors. When does the
    #       model get another try, what does it need for it, and when does
    #       a person take over?
    return "accepted", record

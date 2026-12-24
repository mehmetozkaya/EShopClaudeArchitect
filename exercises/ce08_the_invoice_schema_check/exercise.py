"""Coding exercise: the invoice schema check.

A model reads the documents of our suppliers and gives us one record
for each document. Before a record goes to accounting, a program checks
it: is every field there, which fields may be empty, is the kind of the
document known, and do the amounts fit the total? Complete the function
wrong_fields at the end of this file. No model is called: the tests
call your function.
"""

# Every record has these fields, in this order.
FIELDS = ("kind", "kind_detail", "supplier", "due_date", "amounts", "total")

KINDS = ("invoice", "credit_note", "other")


def wrong_fields(record):
    """The names of the fields that are wrong, in the order of FIELDS.

    record is a dict, for example:

    {"kind": "invoice", "kind_detail": None, "supplier": "Alder",
     "due_date": "2026-12-04", "amounts": [8200.0, 220.0],
     "total": 8420.0}

    None means: the document does not say it. Return an empty list when
    nothing is wrong.
    """
    # TODO: check the fields. Where is None an honest answer, and where
    #       is it an error? What must stand beside the kind "other"?
    #       And which error does no schema find?
    return []

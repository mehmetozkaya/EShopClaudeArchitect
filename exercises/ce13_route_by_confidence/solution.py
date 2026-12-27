"""Coding exercise: route by confidence.

A model has read supplier invoices, and it gave a confidence for every
value. Your function decides which values a person checks. Complete the
function for_a_person at the end of this file. No model is called: the
tests call your function.
"""

# The lowest confidence that is safe, for a kind of document and a field.
# The team compared 20 documents of each kind with the paper. None: here
# the wrong values had the same confidence as the right ones.
LIMITS = {
    ("pdf", "order_number"): 0.80,
    ("pdf", "due_date"): 0.90,
    ("pdf", "total"): 0.75,
    ("scan", "order_number"): None,
    ("scan", "due_date"): 0.95,
    ("scan", "total"): 0.85,
}


def for_a_person(document, limits):
    """The names of the fields that a person checks, as a list.

    document is a dict with three parts:

    "kind": the kind of the document, for example "pdf" or "scan".
    "conflict": True when the document contradicts itself, for example
        when its amounts do not add up to its total.
    "fields": a dict with the fields. Every field is a dict:
        "first": the value of the first answer of the model.
        "value": the value now, after a retry if there was one. None
            means that the model found no such value.
        "confidence": how sure the model is, from 0.0 to 1.0.

    For example: {"kind": "pdf", "conflict": False, "fields":
    {"total": {"first": 82.5, "value": 82.5, "confidence": 0.97}}}

    limits is a table such as LIMITS.
    Return the names in the order of document["fields"].
    """
    if document["conflict"]:
        return list(document["fields"])
    names = []
    for name, field in document["fields"].items():
        limit = limits.get((document["kind"], name))
        lost = field["value"] is None and field["first"] is not None
        if lost or limit is None or field["confidence"] < limit:
            names.append(name)
    return names

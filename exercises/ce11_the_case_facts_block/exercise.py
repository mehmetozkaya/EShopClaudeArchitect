"""Coding exercise: the case facts block.

A support agent has a long conversation with one customer about several
orders. The older messages become a summary, and a summary can lose a
number or a date. So your function keeps the exact values of the case
outside of it: it takes them from the tool results. Complete the
function case_facts at the end of this file. No model is called: the
tests call your function.
"""


def case_facts(results):
    """The exact values of the case, with one entry for each order.

    results is a list with the tool results of the conversation, the
    oldest one first. There are two kinds:

    {"tool": "lookup_order", "order_id": 5011, "status": "Delivered",
     "ordered": "2026-11-22", "paid": 69.90,
     "carrier": "sample-post", "campaign": "autumn-desk"}

    {"tool": "process_refund", "order_id": 5011, "status": "Approved",
     "amount": 34.95, "back_by": "2026-12-14"}

    The status of an order is Processing, Shipped or Delivered. The
    status of a refund is Approved or Denied.

    Return a dict. Its keys are the order numbers, and each value is a
    dict with these four fields:

    {5011: {"status": "Delivered", "ordered": "2026-11-22",
            "paid": 69.90,
            "refunds": [{"amount": 34.95, "back_by": "2026-12-14"}]}}

    An order without a refund has an empty list there. Every refund
    comes after the first lookup of its order.
    """
    # TODO: go through the results, and decide which values of each one
    #       belong to the facts of its order.
    return {}

"""Coding exercise: the batch window.

A shop sends its supplier invoices to the Message Batches API, because
a batch costs half the price. A batch has ended, and some documents
failed. Decide which documents go out again, and for which of them
another batch is still in time. Complete the function next_round at
the end of this file. No batch is sent: the tests call your function.
"""

# We promise a record at most this many hours after a document arrives.
PROMISE_HOURS = 30

# A batch can take up to this many hours. Most batches are faster, and
# nobody promises it.
PROCESSING_HOURS = 24


def next_round(documents, results):
    """Which documents go out again, and on which way.

    documents is a dict: for the custom_id of each document, how many
    hours ago it arrived. For example: {"alder-0417": 25, "lotus-1203": 26}

    results is a list with one dict for each document, for example:
    {"custom_id": "lotus-1203", "type": "expired"}
    The type is one of three words:

    succeeded: there is a record.
    errored: the request failed, and there is no record.
    expired: the 24 hours ran out before the request had its turn.

    Return a dict with two lists of custom_ids, each one in the order of
    documents: {"batch": [...], "now": [...]}. "batch" is the next batch,
    and "now" is the synchronous API, which answers at once and costs the
    full price.
    """
    types = {one["custom_id"]: one["type"] for one in results}
    ways = {"batch": [], "now": []}
    for custom_id, age in documents.items():
        if types[custom_id] == "succeeded":
            continue
        hours_left = PROMISE_HOURS - age
        way = "batch" if hours_left >= PROCESSING_HOURS else "now"
        ways[way].append(custom_id)
    return ways

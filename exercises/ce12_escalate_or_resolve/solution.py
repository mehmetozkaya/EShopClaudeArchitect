"""Coding exercise: escalate or resolve.

The support agent of a shop reads a message and fills in a case. Your
function decides what happens next: a person takes over, the agent
asks one question, or the agent goes on by itself. Complete the
function next_step at the end of this file. No model is called: the
tests call your function.
"""

# After this many tries without progress, the agent does not go on alone.
MAX_TRIES = 2


def next_step(case):
    """The next step for one case: "person", "ask" or "go on".

    case is a dict with six fields:

    "wants_person": "no", "maybe" or "clearly". "maybe" is a sentence
        such as "Is there nobody who can help me?".
    "customers": a list with the customer numbers that the search found.
    "policy": what the refund policy says to the request: "yes", "no",
        or "silent" when it does not speak of such a request.
    "tries": how many tries in a row brought no progress.
    "sentiment": "calm" or "angry".
    "confidence": how sure the model is, from 0.0 to 1.0.

    For example: {"wants_person": "no", "customers": ["buyer-1002"],
    "policy": "yes", "tries": 0, "sentiment": "calm", "confidence": 0.9}

    "person": a person of the team takes over now.
    "ask": the agent asks the customer for one more detail.
    "go on": the agent goes on and answers the customer itself.
    """
    if case["wants_person"] == "clearly":
        return "person"
    if case["tries"] >= MAX_TRIES:
        return "person"
    if len(case["customers"]) > 1:
        return "ask"
    if case["policy"] == "silent":
        return "person"
    return "go on"

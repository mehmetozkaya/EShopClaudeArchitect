"""Coding exercise: which category do we switch off?

A review job writes findings into every pull request of a shop. The
developers begin to ignore all of them, because some categories are
wrong most of the time. Find these categories, so that the team can
switch them off for a time and write a better prompt for them.
Complete the function categories_to_switch_off at the end of this
file. No model is called: the tests call your function.
"""

# With fewer decisions than this, a category says too little.
MIN_DECISIONS = 5


def count_labels(findings, category):
    """How many findings of one category have each label.

    For example: {"accepted": 2, "dismissed": 5, "open": 1}
    """
    counts = {"accepted": 0, "dismissed": 0, "open": 0}
    for finding in findings:
        if finding["category"] == category:
            counts[finding["label"]] += 1
    return counts


def categories_to_switch_off(findings):
    """The categories that are wrong more often than they are right.

    findings is a list of dicts with the keys "category" and "label".
    The label is one of three words:

    accepted: the developer agreed, and fixed the code.
    dismissed: the finding was a false positive.
    open: nobody has looked at the finding yet.

    Return a list with the names of the categories, in the order of
    the alphabet. It is empty when no category must go.
    """
    names = sorted({finding["category"] for finding in findings})
    noisy = []
    for name in names:
        counts = count_labels(findings, name)
        decided = counts["accepted"] + counts["dismissed"]
        if decided < MIN_DECISIONS:
            continue
        if counts["dismissed"] / decided > 0.5:
            noisy.append(name)
    return noisy

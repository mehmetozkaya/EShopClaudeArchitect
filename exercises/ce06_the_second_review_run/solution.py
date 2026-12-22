"""Coding exercise: the second review run.

A pipeline job asks Claude Code to review a pull request. After new
commits the job runs again. Without the findings of the last run in
its prompt, the review reports every open problem a second time, as
if it were new, and the developers start to ignore it. Choose one of
the three rules, and complete the function review_prompt at the end
of this file. No model is called: the tests call your function.
"""

FIRST_PROMPT = (
    "Review this pull request. Report each problem that the change "
    "brings in as one finding, with its file, its line and the issue."
)
SECOND_INTRO = (
    "Review this pull request again: it has new commits. The last "
    "review reported these findings:"
)
# Three rules for the end of the prompt. Only one of them does what the
# developers need: no old finding looks new, and no open problem is lost.
RULE_A = (
    "Never repeat a comment of the list: the developers have read it. "
    "Report only a problem that is not in the list, and that is "
    "important enough to stop the merge of this pull request."
)
RULE_B = (
    "Report only a problem that is in the code now: a finding of the "
    "list that is still there gets the status still open, and a "
    "problem that is not in the list gets the status new. Do not "
    "report a finding that the new commits fixed."
)
RULE_C = (
    "Check each finding of the list again, one after the other. "
    "Report for each one whether the new commits fixed it or not, "
    "with one short reason, so that the developers see what is left."
)


def finding_line(number, finding):
    """One earlier finding as one line, for example:

    1. services/ordering/tools/refund_tool.py, line 13: No check.
    """
    return (
        str(number) + ". " + finding["file"] + ", line "
        + str(finding["line"]) + ": " + finding["issue"]
    )


def review_prompt(earlier):
    """The prompt of one run of the review.

    earlier is the list of the findings of the last run, in their
    order. Each finding is a dict with the keys "file", "line" and
    "issue". The list is empty for the first run.
    """
    if not earlier:
        return FIRST_PROMPT
    lines = [
        finding_line(number, finding)
        for number, finding in enumerate(earlier, start=1)
    ]
    return SECOND_INTRO + "\n\n" + "\n".join(lines) + "\n\n" + RULE_B

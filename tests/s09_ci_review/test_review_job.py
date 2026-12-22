"""The helper of the review job: its command, prompts and findings."""

import json

import pytest

from eshopclaude.s09_ci_review.job import (
    CHANGED_FILE,
    findings_problems,
    job,
    schema,
)

FINDING = {
    "file": CHANGED_FILE,
    "line": 13,
    "severity": "important",
    "issue": "The refund is not checked against the payment.",
    "suggested_fix": "Return an error above the paid amount.",
    "status": "new",
}
OTHER = {**FINDING, "line": 12, "issue": "The error has no category."}
STILL = {**OTHER, "status": "still open"}
DIFF = (
    f"diff --git a/{CHANGED_FILE} b/{CHANGED_FILE}\n"
    "new file mode 100644\n"
    "--- /dev/null\n"
    f"+++ b/{CHANGED_FILE}\n"
    "@@ -0,0 +1,14 @@\n" + "".join(f"+line {n}\n" for n in range(1, 15))
)
BOT = {"login": "the review job", "type": "Bot"}
PERSON = {"login": "a developer", "type": "User"}


def as_github(payload, review_id):
    """A posted review, as the pull request gives it back."""
    review = {"id": review_id, "user": BOT, "body": payload["body"]}
    comments = [
        {"pull_request_review_id": review_id, "user": BOT, **comment}
        for comment in payload["comments"]
    ]
    return review, comments


def test_the_command_is_headless_with_the_flags_of_the_guide():
    words = job.review_command("PROMPT", "SCHEMA")
    assert words[:3] == ["claude", "-p", "PROMPT"]
    pairs = dict(zip(words[3::1], words[4::1]))
    assert pairs["--output-format"] == "json"
    assert pairs["--json-schema"] == "SCHEMA"
    assert pairs["--max-turns"] == "10"
    assert pairs["--max-budget-usd"] == "2.00"
    assert pairs["--append-system-prompt-file"] == "REVIEW.md"


def test_the_command_allows_only_tools_that_read():
    words = job.review_command("P", "S")
    tools = words[words.index("--tools") + 1].split(",")
    assert tools == ["Read", "Grep", "Glob"]
    assert "--strict-mcp-config" in words
    assert "--bare" not in words, "the job needs the CLAUDE.md of the team"


def test_the_first_prompt_has_no_earlier_findings():
    assert job.review_prompt([]) == job.FIRST_PROMPT


def test_the_second_prompt_holds_every_earlier_finding_in_order():
    text = job.review_prompt([FINDING, OTHER])
    first = job.finding_line(1, FINDING)
    second = job.finding_line(2, OTHER)
    assert first in text and second in text
    assert text.index(first) < text.index(second)
    assert "line 13" in first and FINDING["issue"] in first


def test_the_second_prompt_says_what_to_report():
    text = job.review_prompt([FINDING])
    assert "still open" in text
    assert "gets the status new" in text
    assert "Do not report a finding that the new commits fixed" in text


def test_a_complete_finding_follows_the_schema():
    assert findings_problems([FINDING, OTHER]) == []


@pytest.mark.parametrize(
    "change, expected",
    [
        ({"status": None}, ".findings[0] has no status"),
        ({"line": "13"}, ".findings[0].line is not a whole number"),
        ({"line": True}, ".findings[0].line is not a whole number"),
        ({"severity": "high"}, ".findings[0].severity is not one of"),
        ({"status": "fixed"}, ".findings[0].status is not one of"),
        ({"author": "x"}, ".findings[0] has a field author too many"),
    ],
)
def test_the_schema_check_names_each_fault(change, expected):
    finding = {**FINDING, **change}
    finding = {k: v for k, v in finding.items() if v is not None}
    found = findings_problems([finding])
    assert any(expected in one for one in found), found


def test_the_schema_file_requires_every_field_it_names():
    item = schema()["properties"]["findings"]["items"]
    assert sorted(item["required"]) == sorted(item["properties"])
    assert item["additionalProperties"] is False
    assert schema()["required"] == ["findings"]


def test_findings_come_from_structured_output():
    result = {"is_error": False, "structured_output": {"findings": [FINDING]}}
    assert job.findings_of(result) == [FINDING]


@pytest.mark.parametrize(
    "result, text",
    [
        ({"is_error": True, "subtype": "error_max_turns"}, "error_max_turns"),
        ({"is_error": False, "result": "ok"}, "without structured output"),
    ],
)
def test_a_failed_run_has_no_findings(result, text):
    with pytest.raises(ValueError, match=text):
        job.findings_of(result)


def test_a_new_finding_on_a_line_of_the_diff_is_an_inline_comment():
    payload = job.review_payload([FINDING, OTHER], DIFF)
    assert payload["event"] == "COMMENT"
    assert [c["line"] for c in payload["comments"]] == [13, 12]
    comment = payload["comments"][0]
    assert comment["path"] == CHANGED_FILE
    assert comment["side"] == "RIGHT"
    assert FINDING["issue"] in comment["body"]
    assert f"<!-- {job.MARKER}" in comment["body"]
    assert f"<!-- {job.REVIEW_MARKER} -->" in payload["body"]


def test_a_still_open_finding_or_a_line_outside_the_diff_is_in_the_body():
    far = {**FINDING, "line": 40}
    payload = job.review_payload([STILL, far], DIFF)
    assert payload["comments"] == []
    assert STILL["issue"] in payload["body"]
    assert "line 40" in payload["body"]
    assert payload["body"].count(f"<!-- {job.MARKER}") == 2


def test_the_lines_of_the_new_version_that_a_diff_shows():
    diff = (
        "diff --git a/a.py b/a.py\n--- a/a.py\n+++ b/a.py\n"
        "@@ -3,4 +3,5 @@ def f():\n x = 1\n-y = 2\n+y = 3\n+z = 4\n w = 5\n"
        "\\ No newline at end of file\n"
        "@@ -20 +21 @@\n-old\n+new\n"
        "diff --git a/gone.py b/gone.py\n--- a/gone.py\n+++ /dev/null\n"
        "@@ -1 +0,0 @@\n-x\n"
    )
    assert job.diff_lines(diff) == {"a.py": {3, 4, 5, 6, 21}}


def test_the_last_review_of_the_job_gives_back_its_findings():
    old, old_comments = as_github(job.review_payload([OTHER], DIFF), 5)
    last, comments = as_github(job.review_payload([FINDING, STILL], DIFF), 9)
    found = job.earlier_findings([old, last], old_comments + comments)
    assert found == [STILL, FINDING]


def test_a_person_or_a_broken_marker_adds_no_finding():
    review, comments = as_github(job.review_payload([FINDING], DIFF), 3)
    planted = {**OTHER, "issue": "Planted by a person."}
    broken = {**OTHER, "severity": "high"}
    comments += [
        {"pull_request_review_id": 3, "user": PERSON,
         "body": job.marked(planted)},
        {"pull_request_review_id": 3, "user": BOT,
         "body": f"<!-- {job.MARKER} {{not json -->"},
        {"pull_request_review_id": 3, "user": BOT,
         "body": job.marked(broken)},
    ]
    assert job.earlier_findings([review], comments) == [FINDING]
    by_a_person = {**review, "id": 4, "user": PERSON}
    assert job.earlier_findings([by_a_person], comments) == []
    assert job.earlier_findings([], []) == []


def test_the_commands_of_the_pipeline(tmp_path, capsys):
    review = tmp_path / "review.json"
    review.write_text(
        json.dumps({"is_error": False, "structured_output": {
            "findings": [FINDING]}}),
        encoding="utf-8",
    )
    diff = tmp_path / "pr.diff"
    diff.write_text(DIFF, encoding="utf-8")
    assert job.main(["payload", str(review), str(diff)]) == 0
    payload = json.loads(capsys.readouterr().out)
    posted, comments = as_github(payload, 1)
    reviews = tmp_path / "reviews.json"
    reviews.write_text(json.dumps([posted]), encoding="utf-8")
    from_github = tmp_path / "comments.json"
    from_github.write_text(json.dumps(comments), encoding="utf-8")
    assert job.main(["earlier", str(reviews), str(from_github)]) == 0
    earlier = tmp_path / "earlier.json"
    earlier.write_text(capsys.readouterr().out, encoding="utf-8")
    assert json.loads(earlier.read_text(encoding="utf-8")) == [FINDING]
    assert job.main(["prompt", str(earlier)]) == 0
    assert job.finding_line(1, FINDING) in capsys.readouterr().out
    assert job.main(["prompt", str(tmp_path / "none.json")]) == 0
    assert capsys.readouterr().out.strip() == job.FIRST_PROMPT
    assert job.main(["comments", str(review)]) == 2

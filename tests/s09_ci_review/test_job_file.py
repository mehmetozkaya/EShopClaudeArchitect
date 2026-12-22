"""The pipeline file of the team, its review rules and the pull request."""

import json
import py_compile

from eshopclaude.s09_ci_review.job import (
    PULL_REQUEST,
    TEAM_FOLDER,
    WORKFLOW,
    job,
)


def workflow() -> str:
    return WORKFLOW.read_text(encoding="utf-8")


def test_the_job_runs_on_every_push_to_a_pull_request():
    text = workflow()
    assert "pull_request:" in text
    assert "types: [opened, synchronize, reopened]" in text
    assert "pull-requests: write" in text
    assert "fetch-depth: 0" in text


def test_the_run_step_holds_every_flag_of_the_command():
    text = workflow()
    words = job.review_command("<prompt>", "<schema>")[3:]
    for word in words:
        if word == "<schema>":
            continue
        shown = f'"{word}"' if "," in word else word
        assert shown in text, word
    assert '--json-schema "$(cat ci/review-finding.schema.json)"' in text
    assert '-p "$(cat prompt.txt)"' in text


def test_the_files_of_the_job_are_where_the_job_reads_them():
    assert (TEAM_FOLDER / job.SCHEMA_FILE).is_file()
    assert (TEAM_FOLDER / job.REVIEW_FILE).is_file()
    json.loads((TEAM_FOLDER / job.SCHEMA_FILE).read_text(encoding="utf-8"))
    for command in (
        "earlier reviews.json comments.json",
        "prompt earlier.json > prompt.txt",
        "payload review.json pr.diff",
    ):
        assert f"python3 ci/review_job.py {command}" in workflow()


def test_every_step_stops_on_the_first_failure():
    text = workflow()
    # shell: bash runs bash with -eo pipefail; with no shell, bash -e
    assert "defaults:\n      run:\n        shell: bash" in text
    assert 'test -s pr.diff || { echo "The diff is empty' in text
    assert "< pr.diff > review.json" in text
    assert "| claude" not in text


def test_the_rules_of_the_review_come_from_the_base_branch():
    text = workflow()
    assert "for path in CLAUDE.md REVIEW.md .claude ci; do" in text
    assert 'git checkout "origin/${{ github.base_ref }}" -- "$path"' in text
    assert text.index("-- \"$path\"") < text.index("python3 ci/review_job")


def test_the_key_comes_from_a_secret_of_the_repository():
    text = workflow()
    assert "ANTHROPIC_API_KEY: ${{ secrets.ANTHROPIC_API_KEY }}" in text
    assert "sk-ant" not in text


def test_review_md_is_for_the_review_only():
    text = (TEAM_FOLDER / "REVIEW.md").read_text(encoding="utf-8")
    for part in ("## What important means here", "## Always check",
                 "## Do not report"):
        assert part in text
    assert "More than three nits" in text


def test_the_two_commits_of_the_pull_request():
    first = (PULL_REQUEST / "commit_1" / "refund_tool.py").read_text(
        encoding="utf-8"
    )
    second = (PULL_REQUEST / "commit_2" / "refund_tool.py").read_text(
        encoding="utf-8"
    )
    for path in PULL_REQUEST.glob("*/refund_tool.py"):
        py_compile.compile(str(path), doraise=True)
    # commit 1: no check against the payment, a plain error
    assert 'order["paid"]' not in first
    assert '{"error": "refund failed"}' in first
    # commit 2: the check comes, the plain error stays, an email is logged
    assert 'order["paid"]' in second
    assert second.count('{"error": "refund failed"}') == 2
    assert "customerEmail" in second and "customerEmail" not in first

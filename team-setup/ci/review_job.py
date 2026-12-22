"""The helper of the review job: its prompts, its command, its findings.

The pipeline runs Claude Code once for each push to a pull request:
claude -p with the flags of review_command(). Claude Code returns the
findings as data that follow ci/review-finding.schema.json. The job
posts them as one review: a new finding on a line of the diff becomes
an inline comment, and every other finding is a line of the body of
the review. Each finding keeps its data in a hidden marker. So the next
run reads the findings of the last review back from the pull request,
and its prompt holds them.

Commands of the pipeline (standard library only):
  python3 ci/review_job.py earlier reviews.json comments.json > earlier.json
  python3 ci/review_job.py prompt earlier.json > prompt.txt
  python3 ci/review_job.py payload review.json pr.diff > review-payload.json
"""

import json
import re
import sys
from pathlib import Path
from typing import Any

SCHEMA_FILE = "ci/review-finding.schema.json"
REVIEW_FILE = "REVIEW.md"
TOOLS = "Read,Grep,Glob"
MAX_TURNS = "10"
MAX_BUDGET_USD = "2.00"
REVIEW_MARKER = "claude-review:"  # in the body of every review of the job
MARKER = "claude-review-finding:"  # before the data of one finding
SCHEMA_TOOL = "StructuredOutput"  # the tool of --json-schema
SCHEMA_PATH = Path(__file__).resolve().parent / Path(SCHEMA_FILE).name
HUNK = re.compile(r"^@@ -\d+(?:,\d+)? \+(\d+)(?:,\d+)? @@")

FIRST_PROMPT = (
    "Review this pull request. Its diff is on standard input. "
    "Report each problem that the change brings in as one finding: "
    "the file, the line in the new version of the file, the severity, "
    "the issue and a suggested fix. Every finding has the status new."
)
SECOND_PROMPT = (
    "Review this pull request again: it has new commits. Its diff is "
    "on standard input. The last review reported these findings:\n\n"
    "{earlier}\n\n"
    "Report only a problem that is in the code now. A finding of the "
    "list that is still in the code gets the status still open, with "
    "its line in the new version. A problem that is not in the list "
    "gets the status new. Do not report a finding that the new "
    "commits fixed."
)


def review_command(prompt: str, schema: str) -> list[str]:
    """The command of the job: one headless run of Claude Code."""
    return [
        "claude", "-p", prompt,
        "--output-format", "json",
        "--json-schema", schema,
        "--append-system-prompt-file", REVIEW_FILE,
        "--tools", TOOLS,
        "--strict-mcp-config",
        "--max-turns", MAX_TURNS,
        "--max-budget-usd", MAX_BUDGET_USD,
    ]


def finding_line(number: int, finding: dict[str, Any]) -> str:
    """One earlier finding, as one line of the second prompt."""
    return (
        f"{number}. {finding['file']}, line {finding['line']}, "
        f"{finding['severity']}: {finding['issue']}"
    )


def review_prompt(earlier: list[dict[str, Any]]) -> str:
    """The prompt of a run: the first one, or one with earlier findings."""
    if not earlier:
        return FIRST_PROMPT
    lines = [finding_line(n, f) for n, f in enumerate(earlier, start=1)]
    return SECOND_PROMPT.format(earlier="\n".join(lines))


def problems(value: Any, schema: dict[str, Any], at: str = "") -> list[str]:
    """What breaks the schema: types, required fields, enums, extras."""
    where = at or "the output"
    kind = schema.get("type")
    if kind == "object":
        if not isinstance(value, dict):
            return [f"{where} is not an object"]
        found = []
        properties = schema.get("properties", {})
        for name in schema.get("required", []):
            if name not in value:
                found.append(f"{where} has no {name}")
        if schema.get("additionalProperties") is False:
            for name in value:
                if name not in properties:
                    found.append(f"{where} has a field {name} too many")
        for name, inner in properties.items():
            if name in value:
                found += problems(value[name], inner, f"{at}.{name}")
        return found
    if kind == "array":
        if not isinstance(value, list):
            return [f"{where} is not a list"]
        found = []
        for number, item in enumerate(value):
            found += problems(item, schema.get("items", {}), f"{at}[{number}]")
        return found
    if kind == "integer" and not (
        isinstance(value, int) and not isinstance(value, bool)
    ):
        return [f"{where} is not a whole number"]
    if kind == "string" and not isinstance(value, str):
        return [f"{where} is not a text"]
    if "enum" in schema and value not in schema["enum"]:
        return [f"{where} is not one of {schema['enum']}"]
    return []


def findings_of(result: dict[str, Any]) -> list[dict[str, Any]]:
    """The findings of a run, from the JSON that claude -p printed."""
    if result.get("is_error"):
        raise ValueError(f"the run failed: {result.get('subtype')}")
    if "structured_output" not in result:
        raise ValueError("the run ended without structured output")
    return list(result["structured_output"]["findings"])


def finding_problems(finding: Any) -> list[str]:
    """What breaks the schema of one finding."""
    schema = json.loads(SCHEMA_PATH.read_text(encoding="utf-8"))
    return problems(finding, schema["properties"]["findings"]["items"])


def marked(finding: dict[str, Any]) -> str:
    """The hidden marker that keeps a finding as data."""
    return f"<!-- {MARKER} {json.dumps(finding, ensure_ascii=True)} -->"


def comment_body(finding: dict[str, Any]) -> str:
    """The text of one inline comment, with its finding as data."""
    return (
        f"**{finding['severity']}** ({finding['status']}): "
        f"{finding['issue']}\n\nSuggested fix: {finding['suggested_fix']}"
        f"\n\n{marked(finding)}"
    )


def body_line(finding: dict[str, Any]) -> str:
    """One finding as a line of the body of the review."""
    return (
        f"- **{finding['severity']}** ({finding['status']}): "
        f"{finding['file']}, line {finding['line']}: {finding['issue']} "
        f"{marked(finding)}"
    )


def diff_lines(diff: str) -> dict[str, set[int]]:
    """The lines of the new version of each file that the diff shows."""
    shown: dict[str, set[int]] = {}
    path = None
    number = 0
    for row in diff.splitlines():
        if row.startswith("diff --git"):
            path, number = None, 0
        elif row.startswith("+++ "):
            name = row[4:].strip()
            path = name[2:] if name.startswith("b/") else None
        elif row.startswith("@@"):
            hunk = HUNK.match(row)
            number = int(hunk.group(1)) if hunk else 0
        elif path and number and (row[:1] in ("+", " ") or row == ""):
            shown.setdefault(path, set()).add(number)
            number += 1
    return shown


def review_payload(
    findings: list[dict[str, Any]], diff: str
) -> dict[str, Any]:
    """The body of the request that posts one review.

    A new finding on a line of the diff is an inline comment. A finding
    that is still open has its comment from an earlier review, and a
    finding on a line outside the diff cannot have one: both are lines
    of the body.
    """
    shown = diff_lines(diff)
    inline = [
        one for one in findings
        if one["status"] == "new" and one["line"] in shown.get(one["file"], ())
    ]
    listed = [one for one in findings if one not in inline]
    body = [
        f"Claude review: {len(findings)} finding(s), "
        f"{len(inline)} new on the lines of the diff.",
        *(body_line(one) for one in listed),
        f"<!-- {REVIEW_MARKER} -->",
    ]
    return {
        "event": "COMMENT",
        "body": "\n".join(body),
        "comments": [
            {
                "path": one["file"],
                "line": one["line"],
                "side": "RIGHT",
                "body": comment_body(one),
            }
            for one in inline
        ],
    }


def findings_in(text: str) -> list[dict[str, Any]]:
    """The findings in the markers of a text; a broken marker is skipped."""
    found = []
    for part in text.split(f"<!-- {MARKER}")[1:]:
        try:
            finding = json.loads(part.split("-->")[0])
        except ValueError:
            continue
        if not finding_problems(finding):
            found.append(finding)
    return found


def by_the_job(item: dict[str, Any]) -> bool:
    """A review or a comment that a bot wrote, not a person."""
    return (item.get("user") or {}).get("type") == "Bot"


def earlier_findings(
    reviews: list[dict[str, Any]], comments: list[dict[str, Any]]
) -> list[dict[str, Any]]:
    """The findings of the last review of the job, read back from it."""
    ours = [
        one for one in reviews
        if by_the_job(one)
        and f"<!-- {REVIEW_MARKER}" in (one.get("body") or "")
    ]
    if not ours:
        return []
    last = max(ours, key=lambda one: one["id"])
    texts = [last.get("body") or ""] + [
        one.get("body") or ""
        for one in comments
        if by_the_job(one) and one.get("pull_request_review_id") == last["id"]
    ]
    found: list[dict[str, Any]] = []
    for text in texts:
        found += [one for one in findings_in(text) if one not in found]
    return found


def read_json(path: str) -> Any:
    """A JSON file of the job; a missing file is an empty list."""
    if not Path(path).exists():
        return []
    return json.loads(Path(path).read_text(encoding="utf-8"))


def main(argv: list[str]) -> int:
    """earlier REVIEWS COMMENTS, prompt [EARLIER], payload REVIEW DIFF."""
    if len(argv) >= 3 and argv[0] == "earlier":
        found = earlier_findings(read_json(argv[1]), read_json(argv[2]))
        print(json.dumps(found, indent=2))
        return 0
    if argv and argv[0] == "prompt":
        earlier = read_json(argv[1]) if len(argv) > 1 else []
        print(review_prompt(earlier))
        return 0
    if len(argv) >= 3 and argv[0] == "payload":
        findings = findings_of(read_json(argv[1]))
        diff = Path(argv[2]).read_text(encoding="utf-8")
        print(json.dumps(review_payload(findings, diff), indent=2))
        return 0
    print(__doc__)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

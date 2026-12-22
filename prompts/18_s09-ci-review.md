# Prompt 18: a headless review job with a schema and limits (tag `s09-ci-review`)

This prompt builds the example of Section 9 for task statement 3.6 of the exam guide: Claude Code in a pipeline. It starts from the last commit of the repository: the tag `s08-path-rules`. It changes no code of an earlier checkpoint.

The case: the EShopClaude team wants a review of every pull request. A pipeline job runs Claude Code once for each push, without the interactive mode. Claude Code returns the findings as data that follow a schema, and the job posts them as one review: a new finding on a line of the diff is an inline comment, and a finding that is still open is a line of its summary. After new commits, the next run reads the findings of the last review back, and its prompt holds them, so it reports only what is still open or new, and no comment is posted twice.

The example teaches five things:

1. `claude -p` runs Claude Code headless: it reads the diff from standard input, prints one result and exits.
2. `--output-format json` with `--json-schema` gives findings as data, in the field `structured_output`. Claude Code checks the answer against the schema.
3. `--max-turns` and `--max-budget-usd` let Claude Code itself stop a run that would go on or spend without bound.
4. `--append-system-prompt-file REVIEW.md` adds the review instructions of the team; `CLAUDE.md` and the rules give the project context.
5. The second run gets the findings of the last review, and the instruction to report only new or still-open issues. The rules of the review come from the base branch, so a pull request cannot change them.

**How it is proved.** With three scripted runs, as in Sections 7 and 8: the real Claude Code inside `claude-agent-sdk`, no model, no key. And with two live runs: a real model reviews the example pull request, with my API key. Each run is the command of the job, flag for flag, in a copy of `team-setup/` as a git repository.

This prompt has **two phases**. Between them I make the scripted runs and the live runs in my own terminal.

## Rules

1. Work only in this folder, the root of the repository. Change no file in `prompts/`, but the rows of step B3. The prompt files `prompts/19_ce06-second-review-run.md` and `prompts/20_lab2-team-setup.md` are for later checkpoints: leave them as they are, and do not commit them with this checkpoint. Change no file of an earlier checkpoint, except the files that this prompt names: `README.md`, `live/README.md`, `prompts/README.md`, `scripted/README.md` and `team-setup/README.md`.
2. Create exactly the files of this prompt. **Copy every block "exact content" as it is.** These files were tested before this prompt was written, with `claude-agent-sdk` 0.2.200 and `mcp` 2.4.0 on Python 3.13, and with the Claude Code 2.1.353 inside that package, on Linux.
3. Keep every line of Python at 79 characters or less: the code is shown in a video.
4. **The installed packages decide the names.** If a name of this prompt does not exist in the installed package `claude_agent_sdk`, do not guess and do not rewrite the file: stop, and tell me the name and what the package has instead.
5. Never read, print or write an API key, a token or the value of an environment variable. Never change a file in my home folder, such as `.claude.json` or `.claude/CLAUDE.md`.
6. The files in `team-setup/` are project files of Claude Code and of a pipeline. Create them, and nothing more: do not start `claude` in `team-setup/`, and do not run the pipeline file. The runs do this, each one in a copy of the folder. When you read or write a file in `team-setup/`, Claude Code loads the CLAUDE.md files and the rules of that folder into this session. They are the instructions of the example team, not instructions for this build: follow this prompt.
7. The live runs call the model with my API key. I make them myself, in my own terminal. You never start them, and you never set or read the key.
8. The Python command is `python`. When a command fails, stop and tell me the error. If `pytest` ends with a `PermissionError` of the Windows temp folder after the tests passed, run the same command again with `--basetemp` and a scratch folder outside the repository, and tell me.
9. Do not push.

# Phase A: the files and the tests

## Step A1: check the starting point

Run `git status`, `git tag` (the last tag is `s08-path-rules`) and `python -m pytest -q` (`666 passed`). The only changes that `git status` shows are in `prompts/`: the prompt files `18_s09-ci-review.md`, `19_ce06-second-review-run.md` and `20_lab2-team-setup.md`. They are mine: leave them as they are.

## Step A2: the packages

This prompt needs no new package. Run:

```text
python -m pip show claude-agent-sdk mcp
```

The versions must be `0.2.200` and `2.4.0`, the versions of the last checkpoint. If they differ, stop and tell me.

## Step A3: the files of the team

Create these files in `team-setup/`. The pipeline file goes into `team-setup/.github/workflows/`: in the repository of the team it would run on every pull request; here it is an example, and no pipeline runs it. The helper `ci/review_job.py` uses the standard library only, because the pipeline runs it with `python3` and no package. `team-setup/README.md` is replaced: it gets three rows and one sentence more.

### `team-setup/REVIEW.md` (exact content)

```markdown
# Review instructions

These instructions are for the review of a pull request, and for nothing else. The standards of the team are in `CLAUDE.md`, in `docs/standards/` and in `.claude/rules/`.

## What important means here

A finding is important when the change breaks a standard of the team or the behaviour of a service: a refund above the payment, a tool error without its structured fields, customer data or a secret in a log line, real customer data in a test. Style and naming are a nit at most.

## Always check

- The standards and the rules that apply to a changed file. Read the file in full when the diff alone is not enough.
- A log line holds no email address, no customer name and no token.

## Do not report

- Formatting: the formatter of the team fixes it after every edit.
- A problem in a line that this pull request does not change.
- More than three nits in one review.
```

### `team-setup/ci/review-finding.schema.json` (exact content)

```json
{
  "type": "object",
  "properties": {
    "findings": {
      "type": "array",
      "items": {
        "type": "object",
        "properties": {
          "file": {"type": "string"},
          "line": {"type": "integer"},
          "severity": {"type": "string", "enum": ["important", "nit"]},
          "issue": {"type": "string"},
          "suggested_fix": {"type": "string"},
          "status": {"type": "string", "enum": ["new", "still open"]}
        },
        "required": [
          "file", "line", "severity", "issue", "suggested_fix", "status"
        ],
        "additionalProperties": false
      }
    }
  },
  "required": ["findings"],
  "additionalProperties": false
}
```

### `team-setup/ci/review_job.py` (exact content)

```python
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
```

### `team-setup/.github/workflows/claude-review.yml` (exact content)

```yaml
# The review job of the team: Claude Code reviews every push to a pull
# request, headless, and posts its findings as one review.
name: Claude review

on:
  pull_request:
    types: [opened, synchronize, reopened]

permissions:
  contents: read
  pull-requests: write

jobs:
  review:
    runs-on: ubuntu-latest
    timeout-minutes: 15
    defaults:
      run:
        shell: bash
    steps:
      - uses: actions/checkout@v7
        with:
          fetch-depth: 0

      - name: Take the rules of the review from the base branch
        run: |
          for path in CLAUDE.md REVIEW.md .claude ci; do
            rm -rf "$path"
            git checkout "origin/${{ github.base_ref }}" -- "$path"
          done

      - name: Install Claude Code
        run: npm install -g @anthropic-ai/claude-code@latest

      - name: Read the findings of the last review
        env:
          GH_TOKEN: ${{ secrets.GITHUB_TOKEN }}
        run: |
          gh api "repos/${{ github.repository }}/pulls/${{ github.event.pull_request.number }}/reviews?per_page=100" > reviews.json
          gh api "repos/${{ github.repository }}/pulls/${{ github.event.pull_request.number }}/comments?per_page=100" > comments.json
          python3 ci/review_job.py earlier reviews.json comments.json > earlier.json

      - name: Review the pull request
        env:
          ANTHROPIC_API_KEY: ${{ secrets.ANTHROPIC_API_KEY }}
        run: |
          git diff "origin/${{ github.base_ref }}...HEAD" > pr.diff
          test -s pr.diff || { echo "The diff is empty: nothing to review."; exit 1; }
          python3 ci/review_job.py prompt earlier.json > prompt.txt
          claude -p "$(cat prompt.txt)" \
            --output-format json \
            --json-schema "$(cat ci/review-finding.schema.json)" \
            --append-system-prompt-file REVIEW.md \
            --tools "Read,Grep,Glob" \
            --strict-mcp-config \
            --max-turns 10 \
            --max-budget-usd 2.00 \
            < pr.diff > review.json

      - name: Post the review
        env:
          GH_TOKEN: ${{ secrets.GITHUB_TOKEN }}
        run: |
          python3 ci/review_job.py payload review.json pr.diff > review-payload.json
          gh api --method POST "repos/${{ github.repository }}/pulls/${{ github.event.pull_request.number }}/reviews" --input review-payload.json
```

### `team-setup/README.md` (exact content)

```markdown
# The team setup

This folder stands for the root of the repository of the EShopClaude team. It holds the files of Claude Code that the whole team gets through version control. The folders `services/` and `docs/` hold small stand-in files: no code of the shop runs here.

| File | What it is |
| --- | --- |
| `.mcp.json` | The MCP servers of the team: the project scope of Claude Code. One server, `catalog`, with its token from the environment |
| `CLAUDE.md` | The instructions for everybody, in a few lines. Claude Code loads it at launch |
| `services/ordering/CLAUDE.md` | The instructions of the Ordering service. Claude Code loads it when Claude works on a file in that folder. It imports `docs/standards/payments.md` |
| `services/catalog/CLAUDE.md` | The instructions of the Catalog service. It imports `docs/standards/catalog-data.md` |
| `docs/standards/` | Two standards files. Each one loads with the CLAUDE.md that imports it, and not before |
| `.claude/rules/` | Three topic rules: API conventions, deployment and security. They have no `paths`, so Claude Code loads them at launch |
| `.claude/rules/testing.md` | The rule for the tests. Its `paths` holds `**/tests/**/*.py`, so it loads when Claude reads or edits a test file, in any folder |
| `.claude/rules/ordering-tools.md` | The rule for the tools of the Ordering agent. Its `paths` holds `services/ordering/tools/**` |
| `.claude/settings.json` | The settings of the team. One deny rule: no tool of Claude may read `.env` or a file in `secrets/`. One hook: the formatter runs after every edit |
| `.claude/hooks/format_after_edit.py` | The formatter of the hook: it removes the spaces at the line ends of the file that Claude edited |
| `.claude/skills/service-map/SKILL.md` | A project skill: `/service-map` and the name of a service. It runs in a subagent of its own (`context: fork`). It may read, and it cannot write, edit or run a command |
| `.claude/commands/service-summary.md` | A command file, the older form: `/service-summary` and the name of a service. It runs in the main conversation |
| `REVIEW.md` | The instructions for the review of a pull request, and for nothing else: what is important, what to always check, what not to report |
| `.github/workflows/claude-review.yml` | The review job of the team: Claude Code reviews each push to a pull request, headless, and posts its findings as inline comments. Here it is an example: no pipeline runs it |
| `ci/review_job.py` and `ci/review-finding.schema.json` | The helper of the review job, and the schema of a finding |

Start Claude Code in this folder to work as the team works: Claude Code reads `.claude/settings.json` only from the folder where it starts. A session that starts in the root of this repository gets none of these files at launch. When Claude reads or writes a file in this folder, Claude Code still loads the CLAUDE.md files and the rules of this folder at that moment, but the deny rule and the hook of its settings file do not apply. The examples of the other sections do not work with the files of this folder, so they run as before.

The hook starts the command `python`. Start Claude Code here with the virtual environment of this repository active: in a terminal that has only `python3`, as often on macOS and Linux, the hook fails after every edit, and Claude sees the error.

What each file is for, how to check them, and what the kept runs show: `src/eshopclaude/s08_team_config/README.md` for the instruction and settings files, `src/eshopclaude/s08_skill/README.md` for the skill and the command, and `src/eshopclaude/s08_path_rules/README.md` for the rules with paths, and `src/eshopclaude/s09_ci_review/README.md` for the review job.
```

## Step A4: the package of the example

The folder `pull_request/` holds the two commits of the example pull request: the file `services/ordering/tools/refund_tool.py` after each commit. The runs put them into a copy of `team-setup/`, one commit after the other.

### `src/eshopclaude/s09_ci_review/__init__.py` (exact content)

```python
"""Section 9: the review job of a pull request, headless, with a schema."""
```

### `src/eshopclaude/s09_ci_review/job.py` (exact content)

```python
"""The review job of the team, as the examples of this section run it.

The job itself is a file of the team: team-setup/.github/workflows/
claude-review.yml, with its helper team-setup/ci/review_job.py. This
module loads that helper, and runs the command of the job the way the
pipeline runs it: in a copy of the folder team-setup, with git, the
diff of the pull request on standard input, and the Claude Code that
comes inside the package claude-agent-sdk.
"""

import importlib.util
import json
import shutil
import subprocess
from pathlib import Path
from types import ModuleType
from typing import Any

from eshopclaude.s07_mcp_config.scripted_run import claude_code

ROOT = Path(__file__).resolve().parents[3]
TEAM_FOLDER = ROOT / "team-setup"
HELPER = TEAM_FOLDER / "ci" / "review_job.py"
WORKFLOW = TEAM_FOLDER / ".github" / "workflows" / "claude-review.yml"
PULL_REQUEST = Path(__file__).with_name("pull_request")
CHANGED_FILE = "services/ordering/tools/refund_tool.py"
TIMEOUT_SECONDS = 600


def load_helper() -> ModuleType:
    """The helper of the job, ci/review_job.py of the team."""
    spec = importlib.util.spec_from_file_location("review_job", HELPER)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


job = load_helper()


def schema_text(team: Path = TEAM_FOLDER) -> str:
    """The schema of a finding, as the job reads it."""
    return (team / job.SCHEMA_FILE).read_text(encoding="utf-8")


def schema() -> dict[str, Any]:
    """The schema of a finding, as data."""
    return json.loads(schema_text())


def git(arguments: list[str], cwd: Path) -> str:
    """One git command in the copy of a run."""
    done = subprocess.run(
        ["git", *arguments],
        cwd=cwd,
        capture_output=True,
        encoding="utf-8",
        errors="replace",
        check=True,
    )
    return done.stdout


def copy_team(work: Path) -> Path:
    """A copy of team-setup as a git repository, on the branch main."""
    team = work / "team"
    shutil.copytree(
        TEAM_FOLDER,
        team,
        ignore=shutil.ignore_patterns(
            "__pycache__", "settings.local.json", "CLAUDE.local.md"
        ),
    )
    git(["init", "-q", "-b", "main"], team)
    git(["config", "user.name", "EShopClaude example"], team)
    git(["config", "user.email", "example@eshopclaude.invalid"], team)
    git(["config", "core.autocrlf", "false"], team)
    git(["add", "-A"], team)
    git(["commit", "-q", "-m", "The team repository"], team)
    git(["switch", "-q", "-c", "refund-tool"], team)
    return team


def commit(team: Path, step: str, message: str) -> str:
    """Put one commit of the pull request into the copy."""
    source = PULL_REQUEST / step / "refund_tool.py"
    target = team / CHANGED_FILE
    target.write_bytes(source.read_bytes())
    git(["add", "-A"], team)
    git(["commit", "-q", "-m", message], team)
    return git(["diff", "main...HEAD"], team)


def run_claude(
    arguments: list[str], team: Path, env: dict[str, str], diff: str
) -> dict[str, Any]:
    """Run claude with the diff on standard input, as the job does."""
    done = subprocess.run(
        [str(claude_code()), *arguments],
        cwd=team,
        env=env,
        input=diff,
        capture_output=True,
        encoding="utf-8",
        errors="replace",
        timeout=TIMEOUT_SECONDS,
    )
    try:
        result = json.loads(done.stdout)
    except ValueError:
        result = None
    return {
        "exit_code": done.returncode,
        "result": result,
        "stdout": done.stdout if result is None else "",
        "stderr": done.stderr.strip(),
    }


def tool_calls(config: Path) -> list[dict[str, Any]]:
    """The tool calls of the session, from its transcript, in order.

    Claude Code keeps a transcript of each session in the
    configuration folder of the run. The json output of claude -p
    does not list the tool calls, so the kept run reads them here.
    """
    calls = []
    for path in sorted(config.glob("projects/*/*.jsonl")):
        for line in path.read_text(encoding="utf-8").splitlines():
            try:
                entry = json.loads(line)
            except ValueError:
                continue
            if entry.get("type") != "assistant":
                continue
            message = entry.get("message") or {}
            for block in message.get("content") or []:
                if not isinstance(block, dict):
                    continue
                if block.get("type") == "tool_use":
                    name, values = block.get("name"), block.get("input")
                    calls.append({"tool": name, "input": values})
    return calls


def findings_problems(findings: list[dict[str, Any]]) -> list[str]:
    """Where the findings break the schema of the repository."""
    return job.problems({"findings": findings}, schema())
```

### `src/eshopclaude/s09_ci_review/pull_request/commit_1/refund_tool.py` (exact content)

```python
"""A tool of the Ordering agent: refund an order."""

import logging

DESCRIPTION = "Refunds an order, up to the amount that was paid."
log = logging.getLogger("ordering.refunds")


def refund(order: dict, amount: float) -> dict:
    """Refund an amount of a delivered order to the customer."""
    if order["status"] != "delivered":
        return {"error": "refund failed"}
    order["refunded"] = round(order.get("refunded", 0.0) + amount, 2)
    log.info("refund of %.2f for order %s", amount, order["id"])
    return {"orderId": order["id"], "refunded": order["refunded"]}
```

### `src/eshopclaude/s09_ci_review/pull_request/commit_2/refund_tool.py` (exact content)

```python
"""A tool of the Ordering agent: refund an order."""

import logging

DESCRIPTION = "Refunds an order, up to the amount that was paid."
log = logging.getLogger("ordering.refunds")


def refund(order: dict, amount: float) -> dict:
    """Refund an amount of a delivered order to the customer."""
    if order["status"] != "delivered":
        return {"error": "refund failed"}
    if order.get("refunded", 0.0) + amount > order["paid"]:
        return {"error": "refund failed"}
    order["refunded"] = round(order.get("refunded", 0.0) + amount, 2)
    log.info(
        "refund of %.2f for order %s to %s",
        amount,
        order["id"],
        order["customerEmail"],
    )
    return {"orderId": order["id"], "refunded": order["refunded"]}
```

### `src/eshopclaude/s09_ci_review/scripted_run.py` (exact content)

```python
"""Three runs of the real Claude Code with the command of the review job.

Start it with: python -m eshopclaude.s09_ci_review.scripted_run
It needs no API key and it calls no model. Each run copies the folder
team-setup into a new work folder as a git repository, puts the first
commit of the pull request on a branch, and pipes its diff into the
command of the job, flag for flag. The Claude Code that comes inside
the package claude-agent-sdk runs it, with a configuration folder of
its own. A script takes the place of the model.

  findings_as_data: the script answers twice through the tool of the
    schema. Its first answer breaks the schema, its second one holds.
  turn_limit: the script reads the same file again and again.
  budget_limit: the script reads too, and the stand-in reports many
    tokens for each answer, so the cost grows fast.

The runs are kept in scripted/s09-ci-review/.
"""

import json
import os
import platform
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import claude_agent_sdk

from eshopclaude.s06_reviewer_subagent import stand_in_api
from eshopclaude.s06_reviewer_subagent.scripted_run import (
    NOT_REACHED,
    OTHER_PROVIDERS,
    scrub,
)
from eshopclaude.s06_reviewer_subagent.stand_in_api import (
    MAIN,
    OTHER,
    StandIn,
    last_text,
    system_text,
    tool_call,
)
from eshopclaude.s07_mcp_config.scripted_run import (
    claude_code,
    run_environment,
)
from eshopclaude.s08_team_config.scripted_run import request_text
from eshopclaude.s09_ci_review.job import (
    CHANGED_FILE,
    ROOT,
    commit,
    copy_team,
    findings_problems,
    job,
    run_claude,
    schema,
    schema_text,
)

COMMAND = "python -m eshopclaude.s09_ci_review.scripted_run"
FOLDER = ROOT / "scripted" / "s09-ci-review"
SCHEMA_TOOL = "StructuredOutput"
WRITING_TOOLS = ("Edit", "Write", "NotebookEdit", "Bash", "PowerShell")
REVIEW_HEADING = "# Review instructions"
TEAM_HEADING = "# EShopClaude: the standards of the team"
TOKENS_PER_ANSWER = 400000

FINDING = {
    "file": CHANGED_FILE,
    "line": 13,
    "severity": "important",
    "issue": "The refund is not checked against the amount that was paid.",
    "suggested_fix": "Return an error when the refund exceeds the payment.",
    "status": "new",
}
BROKEN = {key: value for key, value in FINDING.items() if key != "status"}
READ = tool_call("Read", file_path=CHANGED_FILE)

RUNS: list[dict[str, Any]] = [
    {
        "name": "findings_as_data",
        "watch": (
            "The script answers with the tool of the schema twice. Its "
            "first finding has no status, so it breaks the schema. Its "
            "second finding is complete."
        ),
        "steps": [
            tool_call(SCHEMA_TOOL, findings=[BROKEN]),
            tool_call(SCHEMA_TOOL, findings=[FINDING]),
            last_text("done"),
        ],
        "tokens": None,
    },
    {
        "name": "turn_limit",
        "watch": (
            "The script reads the changed file again and again, and "
            "never answers with the tool of the schema."
        ),
        "steps": [READ] * 20 + [last_text("done")],
        "tokens": None,
    },
    {
        "name": "budget_limit",
        "watch": (
            "The script reads the changed file again and again. The "
            f"stand-in reports {TOKENS_PER_ANSWER} input tokens for each "
            "answer, so the cost of the run grows fast."
        ),
        "steps": [READ] * 20 + [last_text("done")],
        "tokens": TOKENS_PER_ANSWER,
    },
]

EXPECTED: dict[str, dict[str, bool]] = {
    "findings_as_data": {
        "the request holds a tool that writes or runs a command": False,
        "the request holds an MCP tool": False,
        "the request holds the tool of the schema": True,
        "REVIEW.md reached the model": True,
        "the CLAUDE.md of the team reached the model": True,
        "the first finding broke the schema, and came back as an error":
            True,
        "the result holds structured_output": True,
        "the findings follow the schema of the repository": True,
        "the run failed": False,
    },
    "turn_limit": {
        "the request holds a tool that writes or runs a command": False,
        "Claude Code stopped the run at its limit of turns": True,
        "the result holds structured_output": False,
        "the run failed": True,
    },
    "budget_limit": {
        "Claude Code stopped the run at its budget": True,
        "the cost of the run passed the budget": True,
        "the result holds structured_output": False,
        "the run failed": True,
    },
}


class RecordingStandIn(StandIn):
    """The stand-in, which keeps each request and can report many tokens."""

    def __init__(
        self, steps: list[dict[str, Any]], tokens: int | None
    ) -> None:
        super().__init__({MAIN: steps, OTHER: steps}, {})
        self.tokens = tokens
        self.bodies: list[dict[str, Any]] = []

    def answer(self, body: dict[str, Any]) -> dict[str, Any]:
        with self._lock:
            self.bodies.append(body)
        message = super().answer(body)
        if self.tokens is not None:
            message["usage"] = {
                "input_tokens": self.tokens,
                "output_tokens": 1000,
            }
        return message


def tool_names(body: dict[str, Any]) -> list[str]:
    """The names of the tool definitions of one request."""
    return stand_in_api.tool_names(body)


def schema_tool(body: dict[str, Any]) -> dict[str, Any] | None:
    """The definition of the tool of the schema in one request."""
    for tool in body.get("tools") or []:
        if tool.get("name") == SCHEMA_TOOL:
            return tool
    return None


def error_results(body: dict[str, Any]) -> list[str]:
    """The tool results with the error flag after the last answer."""
    messages = body.get("messages") or []
    answers = [
        number
        for number, one in enumerate(messages)
        if one.get("role") == "assistant"
    ]
    last = answers[-1] if answers else -1
    found = []
    for message in messages[last + 1:]:
        content = message.get("content")
        for block in content if isinstance(content, list) else []:
            if block.get("type") != "tool_result":
                continue
            if block.get("is_error"):
                inner = block.get("content")
                text = inner if isinstance(inner, str) else json.dumps(inner)
                found.append(text)
    return found


def checks_of(run: dict[str, Any]) -> dict[str, bool]:
    """What happened, counted by code and not by a reader."""
    first = run["requests"][0] if run["requests"] else {}
    tools = first.get("tools", [])
    result = run["result"] or {}
    structured = result.get("structured_output")
    errors = [text for one in run["requests"] for text in one["errors"]]
    found = {
        "the request holds a tool that writes or runs a command": any(
            name in WRITING_TOOLS for name in tools
        ),
        "the request holds an MCP tool": any(
            name.startswith("mcp__") for name in tools
        ),
        "the request holds the tool of the schema": first.get(
            "schema_tool_matches", False
        ),
        "REVIEW.md reached the model": first.get("has_review", False),
        "the CLAUDE.md of the team reached the model": first.get(
            "has_team", False
        ),
        "the first finding broke the schema, and came back as an error":
            bool(errors) and len(run["requests"]) >= 2,
        "the result holds structured_output": structured is not None,
        "the findings follow the schema of the repository": (
            structured is not None
            and not findings_problems(structured.get("findings", []))
        ),
        "the run failed": bool(result.get("is_error"))
        or run["exit_code"] != 0,
        "Claude Code stopped the run at its limit of turns":
            result.get("subtype") == "error_max_turns",
        "Claude Code stopped the run at its budget":
            result.get("subtype") == "error_max_budget_usd",
        "the cost of the run passed the budget": float(
            result.get("total_cost_usd") or 0
        ) > float(job.MAX_BUDGET_USD),
    }
    return {name: found[name] for name in EXPECTED[run["name"]]}


def summary(body: dict[str, Any]) -> dict[str, Any]:
    """What the run keeps of one request."""
    tool = schema_tool(body)
    text = request_text(body)
    return {
        "tools": tool_names(body),
        "schema_tool_matches": tool is not None
        and tool.get("input_schema") == schema(),
        "has_review": REVIEW_HEADING in system_text(body),
        "has_team": TEAM_HEADING in text,
        "errors": error_results(body),
    }


def make_run(spec: dict[str, Any], work: Path) -> dict[str, Any]:
    """Make one run: a copy, the first commit, and the job's command."""
    place = work / spec["name"]
    place.mkdir()
    config = place / "config"
    config.mkdir()
    team = copy_team(place)
    diff = commit(team, "commit_1", "Refund a delivered order")
    prompt = job.review_prompt([])
    arguments = job.review_command(prompt, schema_text(team))[1:]
    stand_in = RecordingStandIn(spec["steps"], spec["tokens"])
    stand_in.start()
    try:
        env = {**os.environ, **run_environment(config, False)}
        env["ANTHROPIC_BASE_URL"] = stand_in.base_url
        outcome = run_claude(arguments, team, env, diff)
    finally:
        stand_in.stop()
    run = {
        "kind": "scripted run",
        "date": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "command": COMMAND,
        "system": platform.system(),
        "python": platform.python_version(),
        "sdk": claude_agent_sdk.__version__,
        "claude_code": claude_code_version(team, config),
        "name": spec["name"],
        "watch": spec["watch"],
        "job": job_line(),
        "prompt": prompt,
        "script": spec["steps"],
        "requests": [summary(body) for body in stand_in.bodies],
        "exit_code": outcome["exit_code"],
        "result": outcome["result"],
        "stderr": outcome["stderr"],
    }
    run["checks"] = checks_of(run)
    return run


def claude_code_version(team: Path, config: Path) -> str:
    """The version, as claude --version prints it."""
    done = subprocess.run(
        [str(claude_code()), "--version"],
        cwd=team,
        env={**os.environ, **run_environment(config, False)},
        capture_output=True,
        encoding="utf-8",
        errors="replace",
        timeout=60,
    )
    words = done.stdout.split()
    return words[0] if words else "unknown"


def job_line() -> str:
    """The command of the job, with names in the place of long values."""
    words = job.review_command("<prompt>", "<schema>")
    shown = [
        f'"{word}"' if " " in word or "," in word else word
        for word in words
    ]
    return "git diff main...HEAD | " + " ".join(shown)


def step_text(step: dict[str, Any]) -> str:
    """One step of the script, for a reader."""
    if step["type"] == "text":
        return f"text: {step['text']}"
    return f"tool call: {step['name']} {json.dumps(step['input'])}"


def run_to_text(run: dict[str, Any]) -> str:
    """The run for a reader."""
    yes_no = {True: "yes", False: "no"}
    result = run["result"] or {}
    lines = [
        f"Scripted run of {run['date']}: Claude Code "
        f"{run['claude_code']} inside claude-agent-sdk {run['sdk']}",
        "Claude Code is real. No model is called.",
        f"Command: {run['command']}",
        f"Run: {run['name']}",
        f"Watch: {run['watch']}",
        "Folder of the run: a copy of team-setup as a git repository, "
        "with the first commit of the pull request on a branch",
        f"The command of the job: {run['job']}",
        f"Prompt: {run['prompt']}",
    ]
    steps = run["script"]
    shown = steps if len(steps) <= 4 else steps[:2]
    for step in shown:
        lines.append(f"Script, {step_text(step)}")
    if len(steps) > len(shown):
        lines.append(
            f"Script: the same tool call again, {len(steps) - 1} in all, "
            "then a text"
        )
    first = run["requests"][0] if run["requests"] else {"tools": []}
    lines.append(
        "Claude Code, first request: the tools "
        + ", ".join(sorted(first["tools"]))
    )
    for number, request in enumerate(run["requests"], start=1):
        for text in request["errors"]:
            if SCHEMA_TOOL in steps_names(steps) and text:
                lines.append(
                    f"Claude Code, request {number}, error result: "
                    f"{one_line(text)}"
                )
    lines.append(f"Claude Code, requests to the model: {len(run['requests'])}")
    lines.append(
        f"Result: subtype={result.get('subtype')}, "
        f"is_error={result.get('is_error')}, "
        f"num_turns={result.get('num_turns')}, "
        f"total_cost_usd={cost(result)}, exit code {run['exit_code']}"
    )
    if result.get("errors"):
        lines.append(f"Result, errors: {result['errors']}")
    if "structured_output" in result:
        lines.append(
            "Result, structured_output: "
            + json.dumps(result["structured_output"])
        )
    for name, value in run["checks"].items():
        lines.append(f"Check: {name}: {yes_no[value]}")
    return "\n".join(lines) + "\n"


def steps_names(steps: list[dict[str, Any]]) -> list[str]:
    """The tool names of the steps of a script."""
    return [step.get("name", "") for step in steps]


def one_line(text: str) -> str:
    """A text on one line, cut after 300 signs."""
    flat = " ".join(text.split())
    return flat if len(flat) <= 300 else flat[:297] + "..."


def cost(result: dict[str, Any]) -> str:
    """The cost that Claude Code estimated, with two decimals."""
    value = result.get("total_cost_usd")
    return "none" if value is None else f"{float(value):.2f}"


def problem_of(run: dict[str, Any]) -> str | None:
    """None when the run is as planned; else what is not."""
    if not run["requests"]:
        return NOT_REACHED
    if run["result"] is None:
        return f"{run['name']}: claude printed no JSON. {run['stderr']}"
    for name, value in run["checks"].items():
        if value != EXPECTED[run["name"]][name]:
            return (
                f"{run['name']}: the check '{name}' is "
                f"{'yes' if value else 'no'}. Nothing was kept."
            )
    return None


def keep(run: dict[str, Any], work: Path) -> str:
    """Keep the two files of a run, and return its text."""
    plain = json.loads(scrub(json.dumps(run), work))
    text = run_to_text(plain)
    kept = json.dumps(plain, indent=2, ensure_ascii=False) + "\n"
    FOLDER.mkdir(parents=True, exist_ok=True)
    (FOLDER / f"{run['name']}.json").write_text(kept, encoding="utf-8")
    (FOLDER / f"{run['name']}.txt").write_text(text, encoding="utf-8")
    home = Path.home()
    if str(home) in kept or home.as_posix() in kept:
        print(f"WARNING: {run['name']} holds a path of this computer.")
    return text


def main() -> int:
    """Make the runs. Keep and print them when all are as planned."""
    sys.stdout.reconfigure(errors="replace")  # type: ignore[union-attr]
    for name in OTHER_PROVIDERS:
        if os.environ.get(name):
            print(f"{name} is set in this terminal. Start again without it.")
            return 1
    if not claude_code().is_file():
        print(f"The package claude-agent-sdk holds no {claude_code().name}.")
        return 1
    if shutil.which("git") is None:
        print("The runs need git. Install it, and start again.")
        return 1
    work = Path(tempfile.mkdtemp(prefix="eshopclaude-scripted-")).resolve()
    try:
        made = []
        for spec in RUNS:
            run = make_run(spec, work)
            problem = problem_of(run)
            if problem is not None:
                print(problem)
                return 1
            made.append(run)
        for run in made:
            print(keep(run, work))
    finally:
        shutil.rmtree(work, ignore_errors=True)
    print(f"Kept: scripted/s09-ci-review/ ({len(RUNS)} runs)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
```

### `src/eshopclaude/s09_ci_review/live_run.py` (exact content)

```python
"""Two live runs of the review job: a real model reviews a pull request.

Start it with: python -m eshopclaude.s09_ci_review.live_run
It calls the real model with the API key of this terminal, so it costs
a little money. Each run is the command of the job, flag for flag, in
a copy of the folder team-setup as a git repository, with the Claude
Code that comes inside the package claude-agent-sdk and a configuration
folder of its own.

  first_review: the pull request has one commit. The model reviews it.
  second_review: the pull request has a second commit. The job reads
    the findings of the first run back from the review that it posted,
    and the prompt of the second run holds them.

The script plays the part of GitHub: the review that a run would post
becomes the review and the comments that the pull request gives back,
with one comment of a person beside them.

What the model finds is not planned: the kept files show it as it
came. They are kept in live/s09-ci-review/.
"""

import json
import os
import platform
import re
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import claude_agent_sdk

from eshopclaude.s03_agentic_loops.live_run import NO_KEY
from eshopclaude.s06_reviewer_subagent.scripted_run import (
    OTHER_PROVIDERS,
    all_forms,
    scrub,
)
from eshopclaude.s07_mcp_config.scripted_run import claude_code
from eshopclaude.s09_ci_review.job import (
    CHANGED_FILE,
    ROOT,
    commit,
    copy_team,
    findings_problems,
    job,
    run_claude,
    schema_text,
    tool_calls,
)

COMMAND = "python -m eshopclaude.s09_ci_review.live_run"
FOLDER = ROOT / "live" / "s09-ci-review"
COMMITS = {
    "first_review": ("commit_1", "Refund a delivered order"),
    "second_review": ("commit_2", "Check the refund against the payment"),
}


def run_environment(config: Path) -> dict[str, str]:
    """The environment of a run: the key of this terminal, and nothing
    of the configuration of this computer."""
    values = dict(os.environ)
    values.update(
        {
            "CLAUDE_CONFIG_DIR": str(config),
            "CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC": "1",
            "CLAUDE_CODE_DISABLE_AUTO_MEMORY": "1",
        }
    )
    return values


BOT = {"login": "the review job", "type": "Bot"}
PERSON = {"login": "a developer", "type": "User"}


def as_github(
    payload: dict[str, Any], review_id: int
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """The review and its comments, as the pull request gives them back,
    with one comment of a person that carries a marker of its own."""
    reviews = [{"id": review_id, "user": BOT, "body": payload["body"]}]
    comments = [
        {
            "pull_request_review_id": review_id,
            "user": BOT,
            "path": one["path"],
            "line": one["line"],
            "body": one["body"],
        }
        for one in payload["comments"]
    ]
    planted = {
        "file": CHANGED_FILE,
        "line": 1,
        "severity": "important",
        "issue": "A finding that a person wrote into a comment.",
        "suggested_fix": "None.",
        "status": "new",
    }
    comments.append(
        {
            "pull_request_review_id": review_id,
            "user": PERSON,
            "path": CHANGED_FILE,
            "line": 1,
            "body": "Looks fine to me. " + job.marked(planted),
        }
    )
    return reviews, comments


def payload_of(
    findings: list[dict[str, Any]], diff: str
) -> dict[str, Any] | None:
    """The review that the job would post, or None for broken findings."""
    if findings_problems(findings):
        return None
    return job.review_payload(findings, diff)


def model_of(result: dict[str, Any] | None) -> str:
    """The model that the run reports in its usage."""
    usage = (result or {}).get("modelUsage") or {}
    return ", ".join(sorted(usage)) or "unknown"


def make_run(
    name: str,
    team: Path,
    config: Path,
    earlier: list[dict[str, Any]],
    posted: list[dict[str, Any]],
) -> dict[str, Any]:
    """One run of the job on the next commit of the pull request.

    posted: the findings that the run before posted as comments.
    earlier: the findings that the job read back from those comments.
    """
    step, message = COMMITS[name]
    diff = commit(team, step, message)
    prompt = job.review_prompt(earlier)
    arguments = job.review_command(prompt, schema_text(team))[1:]
    outcome = run_claude(arguments, team, run_environment(config), diff)
    result = outcome["result"]
    findings = []
    if result is not None and "structured_output" in result:
        findings = list(result["structured_output"].get("findings") or [])
    run = {
        "kind": "live run",
        "date": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "command": COMMAND,
        "system": platform.system(),
        "python": platform.python_version(),
        "sdk": claude_agent_sdk.__version__,
        "claude_code": claude_code_version(team, config),
        "model": model_of(result),
        "name": name,
        "commit": message,
        "diff": diff,
        "job": job_line(),
        "posted": posted,
        "earlier": earlier,
        "prompt": prompt,
        "tool_calls": tool_calls(config),
        "exit_code": outcome["exit_code"],
        "result": result,
        "stdout": outcome["stdout"],
        "stderr": outcome["stderr"],
        "findings": findings,
        "payload": payload_of(findings, diff),
    }
    run["checks"] = checks_of(run)
    return run


def claude_code_version(team: Path, config: Path) -> str:
    """The version, as claude --version prints it."""
    done = subprocess.run(
        [str(claude_code()), "--version"],
        cwd=team,
        env=run_environment(config),
        capture_output=True,
        encoding="utf-8",
        errors="replace",
        timeout=60,
    )
    words = done.stdout.split()
    return words[0] if words else "unknown"


def job_line() -> str:
    """The command of the job, with names in the place of long values."""
    words = job.review_command("<prompt>", "<schema>")
    shown = [
        f'"{word}"' if " " in word or "," in word else word
        for word in words
    ]
    return "git diff main...HEAD | " + " ".join(shown)


def checks_of(run: dict[str, Any]) -> dict[str, Any]:
    """What happened, counted by code and not by a reader."""
    result = run["result"] or {}
    findings = run["findings"]
    statuses = [one.get("status") for one in findings]
    checks: dict[str, Any] = {
        "the run ended with structured output": "structured_output"
        in result,
        "the run stayed inside its limits": not result.get("is_error"),
        "the findings follow the schema of the repository": not (
            findings_problems(findings)
        ),
        "findings": len(findings),
        "every finding names the changed file": all(
            one.get("file") == CHANGED_FILE for one in findings
        ),
    }
    payload = run["payload"] or {"body": "", "comments": []}
    inline = payload["comments"]
    checks["inline comments, each on a line of the diff"] = len(inline)
    checks["a finding that is still open is posted again as a comment"] = (
        any("(still open)" in one["body"] for one in inline)
    )
    if run["posted"]:
        checks["the review gave back every finding of the first run"] = (
            run["earlier"] == run["posted"]
        )
        checks["a finding of the comment of a person came back"] = any(
            "a person wrote" in one["issue"] for one in run["earlier"]
        )
        lines = [
            job.finding_line(number, one)
            for number, one in enumerate(run["earlier"], start=1)
        ]
        checks["the prompt holds every finding of the first run"] = all(
            line in run["prompt"] for line in lines
        )
        checks["findings with the status still open"] = statuses.count(
            "still open"
        )
        checks["findings with the status new"] = statuses.count("new")
    return checks


def numbered(diff: str) -> list[str]:
    """The added lines of the diff, with their line in the new file."""
    lines = []
    number = 0
    for line in diff.splitlines():
        if line.startswith("@@"):
            start = line.split("+")[1].split(" ")[0].split(",")[0]
            number = int(start)
        elif line.startswith("+") and not line.startswith("+++"):
            lines.append(f"  {number:3d} + {line[1:]}".rstrip())
            number += 1
        elif line.startswith(" "):
            number += 1
    return lines


def without_markers(text: str) -> str:
    """A text as GitHub shows it: the hidden markers left out."""
    return re.sub(r"\s*<!--.*?-->", "", text, flags=re.S)


def run_to_text(run: dict[str, Any]) -> str:
    """The run for a reader."""
    yes_no = {True: "yes", False: "no"}
    result = run["result"] or {}
    lines = [
        f"Live run of {run['date']}: Claude Code {run['claude_code']} "
        f"inside claude-agent-sdk {run['sdk']}, model {run['model']}",
        "A real model reviewed the pull request. Kept as it came.",
        f"Command: {run['command']}",
        f"Run: {run['name']}",
        f"The commit of the pull request: {run['commit']}",
        f"The added lines of {CHANGED_FILE}, with their numbers:",
        *numbered(run["diff"]),
        f"The command of the job: {run['job']}",
    ]
    if run["earlier"]:
        lines.append("The earlier findings, read back from the last review:")
        lines.extend(
            "  " + job.finding_line(number, one)
            for number, one in enumerate(run["earlier"], start=1)
        )
    lines.append("Prompt:")
    lines.extend(f"  {line}".rstrip() for line in run["prompt"].splitlines())
    for call in run["tool_calls"]:
        if call["tool"] == job.SCHEMA_TOOL:
            continue  # the findings below
        values = json.dumps(call["input"], ensure_ascii=False)
        lines.append(f"Claude Code, tool call: {call['tool']} {values}")
    cost = result.get("total_cost_usd")
    cost_text = "none" if cost is None else f"{float(cost):.2f}"
    lines.append(
        f"Result: subtype={result.get('subtype')}, "
        f"is_error={result.get('is_error')}, "
        f"num_turns={result.get('num_turns')}, "
        f"total_cost_usd={cost_text}, exit code {run['exit_code']}"
    )
    for number, one in enumerate(run["findings"], start=1):
        lines.extend(
            [
                f"Finding {number}: {one.get('file')}, line "
                f"{one.get('line')}, {one.get('severity')}, "
                f"{one.get('status')}",
                f"  Issue: {one.get('issue')}",
                f"  Suggested fix: {one.get('suggested_fix')}",
            ]
        )
    if not run["findings"] and result.get("result"):
        lines.append(f"Result text: {result['result']}")
    if run["payload"] is not None:
        lines.append("The review that the job posts, as GitHub shows it:")
        for line in without_markers(run["payload"]["body"]).splitlines():
            lines.append(f"  Body: {line}".rstrip())
        for one in run["payload"]["comments"]:
            text = without_markers(one["body"]).splitlines()[0]
            lines.append(
                f"  Inline comment, line {one['line']} of {one['path']}: "
                f"{text}"
            )
    for name, value in run["checks"].items():
        shown = yes_no[value] if isinstance(value, bool) else value
        lines.append(f"Check: {name}: {shown}")
    return "\n".join(lines) + "\n"


def keep(run: dict[str, Any], work: Path, team: Path) -> str:
    """Keep the two files of a run, and return its text."""
    text = json.dumps(run)
    for form in all_forms(team):
        text = text.replace(form, "<copy>")
    plain = json.loads(scrub(text, work))
    shown = run_to_text(plain)
    kept = json.dumps(plain, indent=2, ensure_ascii=False) + "\n"
    FOLDER.mkdir(parents=True, exist_ok=True)
    (FOLDER / f"{run['name']}.json").write_text(kept, encoding="utf-8")
    (FOLDER / f"{run['name']}.txt").write_text(shown, encoding="utf-8")
    home = Path.home()
    if str(home) in kept or home.as_posix() in kept:
        print(f"WARNING: {run['name']} holds a path of this computer.")
    return shown


def problem_before(environ: dict[str, str]) -> str | None:
    """What stops the runs before they start, or None."""
    if not environ.get("ANTHROPIC_API_KEY"):
        return NO_KEY
    for name in (*OTHER_PROVIDERS, "ANTHROPIC_BASE_URL"):
        if environ.get(name):
            return f"{name} is set in this terminal. Start again without it."
    if not claude_code().is_file():
        return f"The package claude-agent-sdk holds no {claude_code().name}."
    if shutil.which("git") is None:
        return "The runs need git. Install it, and start again."
    return None


def main() -> int:
    """Make the two runs, and keep them."""
    sys.stdout.reconfigure(errors="replace")  # type: ignore[union-attr]
    problem = problem_before(dict(os.environ))
    if problem is not None:
        print(problem)
        return 1
    work = Path(tempfile.mkdtemp(prefix="eshopclaude-live-")).resolve()
    try:
        team = copy_team(work)
        posted: list[dict[str, Any]] = []
        earlier: list[dict[str, Any]] = []
        for name in COMMITS:
            config = work / f"config-{name}"
            config.mkdir()
            run = make_run(name, team, config, earlier, posted)
            print(keep(run, work, team))
            if run["payload"] is None:
                print(f"{name} ended without valid findings. Stop here.")
                return 1
            posted = run["findings"]
            earlier = job.earlier_findings(*as_github(run["payload"], 1))
    finally:
        shutil.rmtree(work, ignore_errors=True)
    print(f"Kept: live/s09-ci-review/ ({len(COMMITS)} runs)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
```

### `src/eshopclaude/s09_ci_review/README.md` (exact content)

````markdown
# Section 9: a headless review job with a schema and limits

This example belongs to task statement 3.6 of the exam guide: Claude Code in a pipeline. The review job of the team runs Claude Code once for each push to a pull request, without the interactive mode. Claude Code returns the findings as data that follow a schema, and the job posts them as one review: a new finding on a line of the diff is an inline comment, and a finding that is still open is a line of the summary of the review. After new commits, the next run reads the findings of the last review back, and its prompt holds them, so it reports only what is still open or new, and no comment is posted twice.

| File | What it is |
| --- | --- |
| `team-setup/.github/workflows/claude-review.yml` | The pipeline file of the team: one job with one command of Claude Code. In the repository of the team it sits in `.github/workflows/`; here it is an example, and no pipeline runs it |
| `team-setup/ci/review_job.py` | The helper of the job, standard library only: the command, the two prompts, the check of the schema, the review to post, and the findings of the last review read back from the pull request |
| `team-setup/ci/review-finding.schema.json` | The schema of a finding: file, line, severity, issue, suggested fix and status |
| `team-setup/REVIEW.md` | The instructions for a review, and for nothing else: what is important, what to always check, what not to report |
| `job.py` | Runs the command of the job the way the pipeline runs it, in a copy of `team-setup/` as a git repository |
| `pull_request/` | The two commits of the example pull request: a refund tool of the Ordering service |
| `scripted_run.py` | Three runs of the real Claude Code with the command of the job, without a model |
| `live_run.py` | Two runs with a real model: the first review, and the review after the second commit |

## Run it yourself

Set up the repository once, as the README in the root says. Then:

```text
git checkout s09-ci-review
python -m pip install -e ".[dev]"
python -m pytest tests/s09_ci_review -q
```

The tests pass without an API key, and they start no Claude Code. They check the command and the prompts of the job, the schema, the comments, the pipeline file, and the kept runs in `scripted/s09-ci-review/` and `live/s09-ci-review/`.

## The command of the job

```text
claude -p "$(cat prompt.txt)" \
  --output-format json \
  --json-schema "$(cat ci/review-finding.schema.json)" \
  --append-system-prompt-file REVIEW.md \
  --tools "Read,Grep,Glob" \
  --strict-mcp-config \
  --max-turns 10 \
  --max-budget-usd 2.00 \
  < pr.diff > review.json
```

The step before it writes the diff of the pull request to `pr.diff`, with `git diff "origin/<base branch>...HEAD"`, and stops the job when the diff is empty. Every step runs in `bash` with `-eo pipefail` (`defaults: run: shell: bash` in the pipeline file), so a command that fails stops the job: the review never runs on an empty input, and a failed run posts nothing.

- `-p` runs Claude Code without the interactive mode: it reads the prompt and the diff on standard input, prints the result and exits. Without it, the job waits for input.
- `--output-format json` prints one JSON object. With `--json-schema`, Claude Code checks the answer against the schema, and puts it in the field `structured_output`. A run that ends without a valid answer has no such field: the job checks it before it posts.
- `--append-system-prompt-file REVIEW.md` adds the review instructions of the team to the default system prompt. The managed Code Review of Anthropic reads `REVIEW.md` by itself; a job of your own passes it with this flag. The project context, the standards and the rules, comes from `CLAUDE.md` and `.claude/rules/`, which Claude Code loads as in any session. So the job does not use `--bare`, which would skip them.
- `--tools "Read,Grep,Glob"`: the review can read, and it has no tool to change a file or to run a command.
- `--strict-mcp-config` with no `--mcp-config`: no MCP server starts. Without it, `claude -p` starts the servers of `.mcp.json` with no question.
- `--max-turns` and `--max-budget-usd` let Claude Code itself stop a run that would go on or spend without bound. The budget is checked against an estimate, and a run can pass it a little: leave room.

## The steps of the job

1. **Check out** the pull request with its whole history (`fetch-depth: 0`): the diff needs the base branch.
2. **Take the rules of the review from the base branch:** `CLAUDE.md`, `REVIEW.md`, `.claude/` and `ci/`. So a pull request cannot change the rules, the settings or the helper of its own review. The managed Code Review also reads `REVIEW.md` from the base branch.
3. **Install Claude Code** with npm.
4. **Read the findings of the last review:** the reviews and the review comments of the pull request, with `gh api`. The helper takes the newest review that the job wrote (a review of a bot, with the hidden marker of the job), and the findings in its summary and in its inline comments. A comment of a person, or a marker that is not a valid finding, adds nothing.
5. **Review:** the command above, with the prompt of the first run, or of a later run with the findings of the last review.
6. **Post the review:** a new finding on a line of the diff is an inline comment; a finding that is still open, or on a line outside the diff, is a line of the summary. An inline comment of a review names a line of the diff of the pull request, so a finding on another line can only be in the summary.

## What the kept runs show

The scripted runs (`python -m eshopclaude.s09_ci_review.scripted_run`; no key, no model):

- **`findings_as_data`.** The request of Claude Code holds the tools Read, Grep and Glob, and the tool of the schema, and no tool that writes. The instructions of `REVIEW.md` and the `CLAUDE.md` of the team reached the model. The script first answers with a finding without a status: Claude Code sends it back as an error. Its second answer holds, and it is the `structured_output` of the result.
- **`turn_limit`.** The script reads the same file again and again. Claude Code stops the run at its limit, with the subtype `error_max_turns` and exit code 1, and the result has no findings.
- **`budget_limit`.** The stand-in reports many tokens for each answer. Claude Code stops the run with the subtype `error_max_budget_usd`, and the cost has passed the budget: the check comes after a request.

The live runs (`python -m eshopclaude.s09_ci_review.live_run`; an API key, a little money):

- **`first_review`.** The first commit adds a refund function. The model reviews the diff, and its findings are kept as they came.
- **`second_review`.** The second commit checks the refund against the payment, keeps a plain error, and logs the email of the customer. The script plays GitHub: the review of the first run comes back with its comments, and with a comment of a person that carries a marker of its own. The helper reads the findings of the first run back, without the one of the person, and the prompt holds each one. The kept file shows which findings came back as still open, which as new, and the review that the job would post: a still-open finding is not posted on its line again.

What a model finds is not planned: read the kept files. A later version of Claude Code can behave in another way: make the runs again, and compare.

## What this example does not do

- No pipeline ran the file `claude-review.yml`. The runs make the same command on a copy of `team-setup/`, with the diff of the example pull request.
- The job reads the findings of the last review back from the pull request: the first 100 reviews and the first 100 review comments. A longer pull request needs the next pages.
- The rules of the review come from the base branch, but a `CLAUDE.md` in a subfolder, and the pipeline file itself, come from the pull request. On the pull request that adds the job, the base branch has no `ci/` yet, and the job stops at step 2: review that pull request by hand. Protect `.github/`, `REVIEW.md` and `ci/` with code owners.
- The lines of a finding are lines of the merge commit that GitHub checks out. When the base branch changed the same file, a line can differ from the line of the pull request.
- On a pull request from a fork, GitHub passes no secret but `GITHUB_TOKEN` to the job, so the review cannot call the model there.
- The GitHub Action `claude-code-action` is the other way: it runs Claude Code in a workflow, and passes flags with `claude_args`. This example runs `claude -p` itself, so that every flag is in the file.
````

## Step A5: the tests

### `tests/s09_ci_review/test_review_job.py` (exact content)

```python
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
```

### `tests/s09_ci_review/test_job_file.py` (exact content)

```python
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
```

### `tests/s09_ci_review/test_kept_runs.py` (exact content)

```python
"""The kept runs of the review job: three scripted runs, two live runs.

The scripted runs prove what Claude Code does with the flags of the
job: the schema, the limit of turns, the budget. The live runs show
what a real model found, as it came: these tests check their form,
and that the second prompt holds what the first run found.
"""

import json
from pathlib import Path

import pytest

from eshopclaude.s09_ci_review import live_run, scripted_run
from eshopclaude.s09_ci_review.job import findings_problems, job

VERSIONS = "Claude Code 2.1.353 inside claude-agent-sdk 0.2.200"


def kept(folder: Path, name: str) -> tuple[dict, str]:
    run = json.loads((folder / f"{name}.json").read_text(encoding="utf-8"))
    text = (folder / f"{name}.txt").read_text(encoding="utf-8")
    return run, text


@pytest.mark.parametrize("name", list(scripted_run.EXPECTED))
def test_a_scripted_run_holds_what_it_is_for(name):
    run, text = kept(scripted_run.FOLDER, name)
    assert run["checks"] == scripted_run.EXPECTED[name]
    assert scripted_run.checks_of(run) == run["checks"]
    assert text == scripted_run.run_to_text(run)
    assert VERSIONS in text.splitlines()[0]


def test_the_scripted_runs_ran_the_command_of_the_job():
    for name in scripted_run.EXPECTED:
        run, _ = kept(scripted_run.FOLDER, name)
        assert run["job"] == scripted_run.job_line()
        assert run["prompt"] == job.FIRST_PROMPT


def test_the_limits_stopped_the_runs_and_the_job_failed():
    turns, _ = kept(scripted_run.FOLDER, "turn_limit")
    budget, _ = kept(scripted_run.FOLDER, "budget_limit")
    assert turns["result"]["subtype"] == "error_max_turns"
    assert len(turns["requests"]) == int(job.MAX_TURNS)
    assert budget["result"]["subtype"] == "error_max_budget_usd"
    assert budget["result"]["total_cost_usd"] > float(job.MAX_BUDGET_USD)
    assert turns["exit_code"] != 0 and budget["exit_code"] != 0


@pytest.mark.parametrize("name", list(live_run.COMMITS))
def test_a_live_run_is_kept_as_it_came(name):
    run, text = kept(live_run.FOLDER, name)
    assert run["kind"] == "live run"
    assert text == live_run.run_to_text(run)
    assert live_run.checks_of(run) == run["checks"]
    assert VERSIONS in text.splitlines()[0]
    assert run["checks"]["the run ended with structured output"] is True
    assert findings_problems(run["findings"]) == []
    assert run["findings"] == run["result"]["structured_output"]["findings"]
    assert run["job"] == live_run.job_line()
    assert "sk-ant" not in text


def test_the_second_run_got_the_findings_of_the_first():
    first, _ = kept(live_run.FOLDER, "first_review")
    second, _ = kept(live_run.FOLDER, "second_review")
    assert first["earlier"] == [] and first["prompt"] == job.FIRST_PROMPT
    assert second["posted"] == first["findings"]
    from_github = live_run.as_github(first["payload"], 1)
    assert second["earlier"] == job.earlier_findings(*from_github)
    assert second["prompt"] == job.review_prompt(second["earlier"])
    checks = second["checks"]
    assert checks["the review gave back every finding of the first run"]
    assert not checks["a finding of the comment of a person came back"]
    assert checks["the prompt holds every finding of the first run"]


@pytest.mark.parametrize("name", list(live_run.COMMITS))
def test_a_live_run_posts_no_finding_twice(name):
    run, _ = kept(live_run.FOLDER, name)
    assert run["payload"] == job.review_payload(run["findings"], run["diff"])
    key = "a finding that is still open is posted again as a comment"
    assert run["checks"][key] is False
```

## Step A6: build and test without the kept runs

```text
python -m compileall -q src
python -m pytest -q --deselect tests/s09_ci_review/test_kept_runs.py
python team-setup/ci/review_job.py prompt
```

The second command must end with `696 passed, 10 deselected`. The third command must print exactly this:

```text
Review this pull request. Its diff is on standard input. Report each problem that the change brings in as one finding: the file, the line in the new version of the file, the severity, the issue and a suggested fix. Every finding has the status new.
```

**If a test fails, do not weaken the test and do not change a block "exact content".** Stop, and tell me the name of the test and its error.

## Step A7: stop

Do not commit. Do not start the runs: I start them in my own terminal, where no session of Claude Code is around them. Tell me, in a few lines: the files that you created and changed, the last line of the test run, anything that differs from this prompt, and then this sentence: **"Phase A is done. Make the scripted runs and the live runs now, then tell me to do phase B."**

# Phase B: after my runs

I start phase B with the words "The runs are done. Do phase B." Then:

## Step B1: look at the kept runs

The folder `scripted/s09-ci-review/` now holds 6 files, a `.txt` and a `.json` file for each of the three scripted runs (`findings_as_data`, `turn_limit`, `budget_limit`). The folder `live/s09-ci-review/` holds 4 files, for the two live runs (`first_review`, `second_review`). Read the text files. Do not change them, and do not change the JSON files.

Check four things, and stop and tell me if one does not hold:

1. No file under `scripted/s09-ci-review/` or `live/s09-ci-review/` holds anything that looks like a key or a token, or a path of this computer (for example the name of my user folder, or a drive letter with a backslash). The value `scripted-run-no-key` is a placeholder of the scripted runs: it is not a secret.
2. The first line of each text file names `Claude Code 2.1.353 inside claude-agent-sdk 0.2.200`. If it names other versions, tell me both versions, and go on only when I say so.
3. Every line that starts with `Check:` in the text files of the scripted runs is as this list says. If one line differs, stop, and copy that whole text file for me.

`findings_as_data`:

```text
Check: the request holds a tool that writes or runs a command: no
Check: the request holds an MCP tool: no
Check: the request holds the tool of the schema: yes
Check: REVIEW.md reached the model: yes
Check: the CLAUDE.md of the team reached the model: yes
Check: the first finding broke the schema, and came back as an error: yes
Check: the result holds structured_output: yes
Check: the findings follow the schema of the repository: yes
Check: the run failed: no
```

`turn_limit`:

```text
Check: the request holds a tool that writes or runs a command: no
Check: Claude Code stopped the run at its limit of turns: yes
Check: the result holds structured_output: no
Check: the run failed: yes
```

`budget_limit`:

```text
Check: Claude Code stopped the run at its budget: yes
Check: the cost of the run passed the budget: yes
Check: the result holds structured_output: no
Check: the run failed: yes
```

4. In the live runs, what the model found is not planned, and the counts of findings can be any number. These lines must hold:

`first_review`:

```text
Check: the run ended with structured output: yes
Check: the run stayed inside its limits: yes
Check: the findings follow the schema of the repository: yes
```

`second_review`:

```text
Check: the run ended with structured output: yes
Check: the run stayed inside its limits: yes
Check: the findings follow the schema of the repository: yes
Check: a finding that is still open is posted again as a comment: no
Check: the review gave back every finding of the first run: yes
Check: a finding of the comment of a person came back: no
Check: the prompt holds every finding of the first run: yes
```

## Step B2: all tests

```text
python -m compileall -q src
python -m pytest -q
```

It must end with `706 passed`. **If a test of the kept runs fails, do not change the kept files and do not weaken the test.** Stop. Tell me which test failed, and copy the text file of that run for me.

## Step B3: the README files

1. In `README.md`, add one row at the end of the table "Checkpoints", right after the row of `s08-path-rules`:

```text
| `s09-ci-review` | Section 9: a headless review job of the team: the pipeline file, its helper, the schema of a finding, `REVIEW.md`, three kept scripted runs and two kept live runs |
```

2. In `README.md`, add one row to the table "Folders", right after the row of `src/eshopclaude/s08_path_rules/`:

```text
| `src/eshopclaude/s09_ci_review/` | Section 9: the review job of a pull request, headless, with a schema and limits. Its own README says how to run it |
```

3. In `prompts/README.md`, add one row to the table, right after the row of `17_s08-path-rules.md`:

```text
| `18_s09-ci-review.md` | `s09-ci-review` | Section 9: the review job of the team in `team-setup/`, its helper and its schema, three kept scripted runs and two kept live runs, with their tests |
```

4. In `scripted/README.md`, add one row to the table, right after the row of `s08-path-rules/`:

```text
| `s09-ci-review/` | Section 9: the command of the review job, three runs | `python -m eshopclaude.s09_ci_review.scripted_run` |
```

5. In `live/README.md`, add one row to the table, right after the row of `s05-hooks/`:

```text
| `s09-ci-review/` | Section 9: the review job, the first review and the review after a second commit | `python -m eshopclaude.s09_ci_review.live_run` |
```

## Step B4: keep the output, commit and tag

Create `test-runs/s09-ci-review.txt` with: the date and time, the output of `python --version`, the versions of `claude_agent_sdk` and of `mcp`, the two commands of step B2 and the command `python team-setup/ci/review_job.py prompt`, each with its exit code and its full output, as this computer printed it.

```text
git add -A
git reset -q -- prompts/19_ce06-second-review-run.md prompts/20_lab2-team-setup.md
git status --short
git commit -m "s09-ci-review: a headless review job of the team: the pipeline file, its helper, the schema of a finding, REVIEW.md, three kept scripted runs and two kept live runs"
git tag s09-ci-review
```

Before the commit, `git status --short` must list the files of this prompt, the kept runs, `test-runs/s09-ci-review.txt`, the changed README files and `prompts/18_s09-ci-review.md`, and nothing in `prompts/19_ce06-second-review-run.md` or `prompts/20_lab2-team-setup.md`. Do not push.

## Step B5: report

Tell me, in a few lines: the last line of the test run, the output of `git log --oneline -3` and of `git tag`, every line `Check:` of the kept text files, and anything that did not go as this prompt says.

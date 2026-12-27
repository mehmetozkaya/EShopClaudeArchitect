"""Follow the claims through a run: out of the source, into the report.

A claim passes three places: the report of its subagent, the prompt of
report-writer, and the final report. Code looks for it at each one.
Everything here reads a run as plain data, so it reads a kept file too.

Print the checks of the kept runs. It needs no key:
  python -m eshopclaude.lab4_research_pipeline.follow
"""

import json
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from eshopclaude.lab4_research_pipeline.report_format import (
    CLAIM_SHAPE,
    RESEARCHERS,
    SUPPLIERS,
    TOPICS,
    json_objects,
)
from eshopclaude.s06_tool_design.tool_errors import error_fields
from eshopclaude.s13_reliability.claims import Claim, read_claims, value_text
from eshopclaude.s13_reliability.merge import (
    CHANGED,
    CONTESTED,
    ESTABLISHED,
    ONE_SOURCE,
    lost_claims,
    merge,
)

LAB = Path(__file__).resolve().parents[3] / "labs" / "lab4"
RECORDED = LAB / "recorded"
SUBAGENT_TOOLS = ("Agent", "Task")  # today's name, and the old one
WRITER = "report-writer"
GAPS = "gaps"
PARTS = (ESTABLISHED, CONTESTED, CHANGED, ONE_SOURCE, GAPS)


@dataclass
class SubagentRun:
    """One subagent of a run: what it got, when, and what came back."""

    kind: str
    prompt: str
    response: str | None  # two calls of one response have the same id
    start: float  # seconds after the start of the run
    end: float | None = None
    report: str = ""


# What stands in a run


def blocks(message: dict[str, Any], kind: str) -> list[dict[str, Any]]:
    """The blocks of one kind in a message of the coordinator."""
    content = message.get("content")
    if message.get("parent_tool_use_id") or not isinstance(content, list):
        return []
    return [one for one in content if one.get("type") == kind]


def content_text(content: Any) -> str:
    """The content of a tool result as one text."""
    if isinstance(content, list):
        return "\n".join(one.get("text", "") for one in content)
    return content or ""


def report_text(message: dict[str, Any], block: dict[str, Any]) -> str:
    """The report alone, without the words that Claude Code puts around."""
    result = message.get("tool_use_result")
    inside = result.get("content") if isinstance(result, dict) else None
    return content_text(inside or block["content"])


def subagent_runs(run: dict[str, Any]) -> list[SubagentRun]:
    """Every subagent that the coordinator started, in order."""
    started: dict[str, SubagentRun] = {}
    for message in run["messages"]:
        for block in blocks(message, "ToolUseBlock"):
            if block["name"] in SUBAGENT_TOOLS:
                started[block["id"]] = SubagentRun(
                    kind=block["input"].get("subagent_type") or "?",
                    prompt=block["input"].get("prompt", ""),
                    response=message.get("message_id"),
                    start=message["at"],
                )
        for block in blocks(message, "ToolResultBlock"):
            if one := started.get(block["tool_use_id"]):
                one.end = message["at"]
                one.report = report_text(message, block)
    return list(started.values())


def researchers(run: dict[str, Any]) -> list[SubagentRun]:
    """The subagents that searched and read."""
    return [one for one in subagent_runs(run) if one.kind in RESEARCHERS]


def final_report(run: dict[str, Any]) -> str:
    """What the reader gets: the last message of the coordinator."""
    return (run["messages"][-1].get("result") if run["messages"] else "") or ""


def claims_in(text: str) -> list[Claim]:
    """The complete claims in a text, each one time, in any nesting."""
    records, waiting = [], list(json_objects(text))
    while waiting:
        one = waiting.pop(0)
        if CLAIM_SHAPE.is_valid(one) and one["unit"] == TOPICS[one["topic"]]:
            records.append(one)
        elif isinstance(one, (dict, list)):
            inside = one.values() if isinstance(one, dict) else one
            waiting = [*inside, *waiting]
    return list(dict.fromkeys(read_claims(records)[0]))


def claims_of(run: dict[str, Any]) -> list[Claim]:
    """Every claim that a subagent reported."""
    return claims_in("\n".join(one.report for one in researchers(run)))


def failures_of(run: dict[str, Any]) -> list[dict[str, str]]:
    """Every failure that a subagent reported to the coordinator."""
    return [
        failure
        for one in researchers(run)
        for data in json_objects(one.report)
        if isinstance(data.get("failures"), list)
        for failure in data["failures"]
        if isinstance(failure, dict)
    ]


def silent_sources(run: dict[str, Any]) -> list[str]:
    """The sources that had not answered when their reader gave up.

    The last try counts: a source that answered later is not silent, and
    a source is silent too when nobody made the second try.
    """
    silent: dict[str, bool] = {}
    for message in run["messages"]:
        content = message.get("content")
        for block in content if isinstance(content, list) else []:
            if block.get("type") != "ToolResultBlock":
                continue
            text = content_text(block["content"])
            if error := error_fields(text):
                silent[error.get("source", "?")] = True
            for data in json_objects(text):
                if data.get("found"):
                    silent[data.get("document", "?")] = False
    return [name for name, is_silent in silent.items() if is_silent]


def own_tool_calls(run: dict[str, Any]) -> list[str]:
    """The tools of its subagents that the coordinator called itself."""
    return [
        block["name"]
        for message in run["messages"]
        for block in blocks(message, "ToolUseBlock")
        if block["name"] not in SUBAGENT_TOOLS
    ]


# Step 2: the time


@dataclass
class Times:
    """How long the research took, and how long each subagent worked."""

    together: float  # from the first start to the last report
    alone: float  # the working times of all subagents, added
    one_response: bool


def times(started: list[SubagentRun]) -> Times:
    """Measure the research part of a run, from its finished subagents."""
    first = min(one.start for one in started)
    return Times(
        together=max(one.end for one in started) - first,
        alone=sum(one.end - one.start for one in started),
        one_response=len(started) > 1
        and len({one.response for one in started}) == 1,
    )


# Steps 3 to 5: the claims


def names(claims: list[Claim]) -> list[str]:
    """Each claim in one line, with its source."""
    return [
        f"{one.supplier}, {one.topic}: {value_text(one.value, one.unit)} "
        f"({one.source.document}, {one.source.date})"
        for one in claims
    ]


def writer_prompt(run: dict[str, Any]) -> str:
    """What the last report-writer got: it knows nothing else."""
    prompts = [one.prompt for one in subagent_runs(run) if one.kind == WRITER]
    return prompts[-1] if prompts else ""


def parts_of(report: str) -> dict[str, str]:
    """The text under each head of a report."""
    parts: dict[str, str] = {}
    head = None
    for line in report.splitlines():
        name = line.strip(" #*:").lower()
        if name in PARTS:
            head = name
            parts[head] = ""
        elif head:
            parts[head] += line + "\n"
    return parts


def wrong_places(claims: list[Claim], report: str) -> list[Claim]:
    """The claims that do not stand in the part where they belong.

    The merge of Section 13 says which part that is. So a contested
    value is right only when it stands, with its source, under the
    head for contested values, and so does the other value.
    """
    parts = parts_of(report)
    return [
        claim
        for entry in merge(claims)
        for claim in lost_claims(entry.claims, parts.get(entry.status(), ""))
    ]


def gaps(claims: list[Claim]) -> list[tuple[str, str]]:
    """Each supplier and topic of the question without any claim."""
    known = {(one.supplier, one.topic) for one in claims}
    asked = [(supplier, topic) for supplier in SUPPLIERS for topic in TOPICS]
    return [one for one in asked if one not in known]


def gaps_not_named(claims: list[Claim], report: str) -> list[str]:
    """The gaps that the report does not show to its reader."""
    lines = parts_of(report).get(GAPS, "").lower().splitlines()
    return [
        f"{supplier}, {topic}"
        for supplier, topic in gaps(claims)
        if not any(supplier.lower() in one and topic in one for one in lines)
    ]


def claim_checks(run: dict[str, Any]) -> dict[str, list[str]]:
    """What code finds in a run of steps 3 to 5, each with its label."""
    claims, failures = claims_of(run), failures_of(run)
    report, silent = final_report(run), silent_sources(run)
    in_prompt = claims_in(writer_prompt(run))
    back, passed = [], []
    for one in run["gate_log"]:
        found = [f"{one['subagent']}: {text}" for text in one["problems"]]
        (back if one["sent_back"] else passed).extend(found)
    return {
        "tools that the coordinator called itself": own_tool_calls(run),
        "claims with their source": names(claims),
        "problems that the gate sent back": back,
        "problems that passed the gate": passed,
        "sources that did not answer": silent,
        "failures that the coordinator heard of": [
            "; ".join(f"{name}: {text}" for name, text in one.items())
            for one in failures
        ],
        "silent sources that no failure names": [
            one for one in silent if one not in str(failures)
        ],
        "claims that the prompt of report-writer lacks": names(
            [one for one in claims if one not in in_prompt]
        ),
        "claims that the final report lacks": names(
            lost_claims(claims, report)
        ),
        "claims in the wrong part of the report": names(
            wrong_places(claims, report)
        ),
        "gaps, with no claim at all": [", ".join(one) for one in gaps(claims)],
        "gaps that the report does not name": gaps_not_named(claims, report),
    }


# For a reader


def time_lines(run: dict[str, Any]) -> list[str]:
    """The research of a run as one line for each subagent."""
    started = [one for one in researchers(run) if one.end is not None]
    if not started:
        return ["  no subagent came back with a report"]
    first = started[0].start
    lines = [
        f"  {one.kind:<18}{one.start - first:6.1f} s to "
        f"{one.end - first:6.1f} s"
        for one in started
    ]
    measured = times(started)
    how = "yes" if measured.one_response else "no"
    return lines + [
        f"  started in one response: {how}",
        f"  both reports are there after {measured.together:.1f} s",
        f"  the two working times together: {measured.alone:.1f} s",
        "  tools that the coordinator called itself: "
        f"{len(own_tool_calls(run))}",
    ]


def check_lines(checks: dict[str, list[str]]) -> list[str]:
    """Each check with its number, and under it what it found."""
    return [
        line
        for label, found in checks.items()
        for line in [f"  {label}: {len(found)}", *(f"    {x}" for x in found)]
    ]


def run_lines(run: dict[str, Any]) -> list[str]:
    """What code found in one run."""
    if run["step"] < 3:
        return time_lines(run)
    return check_lines(claim_checks(run))


def main() -> int:
    """Print the checks of every kept run."""
    kept = sorted(RECORDED.glob("*.json"))
    if not kept:
        print("There is no kept run in labs/lab4/recorded/.")
        return 1
    for path in kept:
        run = json.loads(path.read_text(encoding="utf-8"))
        print(f"Step {run['step']}, {path.stem}, model {run['model']}")
        print("\n".join(run_lines(run)))
        print()
    return 0


if __name__ == "__main__":
    sys.exit(main())

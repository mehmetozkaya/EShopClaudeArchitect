"""Two live runs: a real model reviews one change with two prompts.

Start it with: python -m eshopclaude.s10_prompt_precision.live_run
It needs an API key and the package anthropic, the Client SDK. It
calls the real model two times, so it costs a little money. Each run
is one request to the Messages API, without tools.

  first_prompt: three lines of general advice.
  second_prompt: what to report, what to skip, a definition of each
    severity with an example, and two examples of a decision.

What the model finds is not planned: the kept files show it as it
came. They are in live/s10-review-prompt/.
"""

import json
import os
import platform
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

from eshopclaude.s03_agentic_loops.live_loop import NO_KEY, NO_PACKAGE
from eshopclaude.s10_prompt_precision.review import (
    CHANGE,
    PROMPT_FILES,
    SEVERITIES,
    findings_of,
    review_request,
    says_no_findings,
    severity_of,
)

COMMAND = "python -m eshopclaude.s10_prompt_precision.live_run"
FOLDER = Path(__file__).resolve().parents[3] / "live" / "s10-review-prompt"
NAMES = tuple(PROMPT_FILES)


class RunFailed(Exception):
    """The answer of a run is not complete, so nothing is kept."""


def answer_of(response: Any) -> str:
    """The text of a response. A block of thinking has no text for us."""
    texts = [one.text for one in response.content if one.type == "text"]
    return "\n".join(texts).strip()


def make_run(
    create_message: Callable[..., Any], name: str, sdk: str, date: str
) -> dict[str, Any]:
    """Send one review request, and keep what came back."""
    request = review_request(name)
    response = create_message(**request)
    answer = answer_of(response)
    if response.stop_reason != "end_turn" or not answer:
        raise RunFailed(
            f"{name}: the stop reason is {response.stop_reason}, and the "
            f"answer has {len(answer)} characters."
        )
    return {
        "kind": "live run",
        "date": date,
        "command": COMMAND,
        "python": platform.python_version(),
        "sdk": sdk,
        "name": name,
        "prompt_file": PROMPT_FILES[name],
        "request": request,
        "model": response.model,
        "stop_reason": response.stop_reason,
        "input_tokens": response.usage.input_tokens,
        "output_tokens": response.usage.output_tokens,
        "answer": answer,
    }


def is_in_the_change(finding: dict[str, Any]) -> bool:
    """The place of a finding is a line of one of the two files."""
    path = CHANGE / finding["file"]
    if not path.is_file():
        return False
    count = len(path.read_text(encoding="utf-8").splitlines())
    return 1 <= finding["line"] <= count


def checks_of(answer: str) -> list[str]:
    """What a program can count. It cannot say if a finding is right."""
    findings = findings_of(answer)
    if not findings:
        said = says_no_findings(answer)
        return [
            "Check: the answer says that there is no finding" if said else
            "Check: the script reads no finding in this answer. Read it "
            "yourself: its form is new"
        ]
    places = [f"{one['file']}:{one['line']}" for one in findings]
    wrong = sum(not is_in_the_change(one) for one in findings)
    named = sum(severity_of(one) in SEVERITIES for one in findings)
    fixes = sum("fix" in one["fields"] for one in findings)
    return [
        f"Check: findings: {len(findings)}",
        *(f"Check: finding {n}: {p}" for n, p in enumerate(places, start=1)),
        f"Check: findings that name no line of the change: {wrong}",
        f"Check: findings with the severity important or nit: {named}",
        f"Check: findings with a fix in a field of its own: {fixes}",
    ]


def run_to_text(run: dict[str, Any]) -> str:
    """The run for a reader."""
    lines = [
        f"Live run of {run['date']}, model {run['model']}, "
        f"anthropic {run['sdk']}",
        "A real model reviewed the change. Kept as it came.",
        f"Command: {run['command']}",
        f"Run: {run['name']}, system prompt: {run['prompt_file']}",
        "Answer:",
        *(f"  {line}".rstrip() for line in run["answer"].splitlines()),
        f"Result: stop_reason={run['stop_reason']}, "
        f"input_tokens={run['input_tokens']}, "
        f"output_tokens={run['output_tokens']}",
    ]
    return "\n".join(lines) + "\n"


def keep(run: dict[str, Any], folder: Path = FOLDER) -> str:
    """Write the two files of a run, and return its text."""
    text = run_to_text(run)
    folder.mkdir(parents=True, exist_ok=True)
    (folder / f"{run['name']}.json").write_text(
        json.dumps(run, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    (folder / f"{run['name']}.txt").write_text(text, encoding="utf-8")
    return text


def main() -> int:
    """Make the two runs, and keep both or none."""
    # a terminal that cannot show a sign of the answer prints "?"
    sys.stdout.reconfigure(errors="replace")  # type: ignore[union-attr]
    if not os.environ.get("ANTHROPIC_API_KEY"):
        print(NO_KEY)
        return 1
    try:
        import anthropic
    except ImportError:
        print(NO_PACKAGE)
        return 1
    client = anthropic.Anthropic()  # reads ANTHROPIC_API_KEY
    runs = []
    try:
        for name in NAMES:
            date = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
            print(f"{name}: the model reads the change ...", flush=True)
            runs.append(
                make_run(
                    client.messages.create, name, anthropic.__version__, date
                )
            )
    except (anthropic.APIError, RunFailed) as error:
        print(f"A run failed, and nothing was kept. {error}")
        return 1
    for run in runs:
        print()
        print(keep(run))
        print("\n".join(checks_of(run["answer"])))
    print(f"Kept: live/s10-review-prompt/ ({len(runs)} runs)")
    return 0


if __name__ == "__main__":
    sys.exit(main())

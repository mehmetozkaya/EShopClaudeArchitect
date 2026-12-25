"""Live runs: the same question, without the case facts and with them.

Start the two runs in this order:
  python -m eshopclaude.s12_context_escalation.live_run without_facts
  python -m eshopclaude.s12_context_escalation.live_run with_facts
They need an API key and the package anthropic, the Client SDK, and
they cost a little money. The variable ANTHROPIC_MODEL sets another
model.

The first run counts some tokens, which is free. Then it sends four
requests: a model writes the summary of the older messages in three
rounds, and then it answers the question. The second run takes the
kept summary of the first one, and sends one request. So the two last
requests differ in one thing only: the block with the case facts.

The kept files are in live/s12-case-facts/.
"""

import json
import os
import platform
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

from eshopclaude.s03_agentic_loops.live_loop import NO_KEY, NO_PACKAGE
from eshopclaude.s12_context_escalation.compare_runs import (
    FOLDER,
    RUNS,
    asked_facts,
    load_run,
    other_amounts,
    stands_in,
)
from eshopclaude.s12_context_escalation.context_builder import (
    ROUND,
    build_request,
    split_history,
    summary_request,
)
from eshopclaude.s12_context_escalation.long_case import QUESTION, replay
from eshopclaude.settings import MODEL

COMMAND = "python -m eshopclaude.s12_context_escalation.live_run"
Create = Callable[..., Any]


class RunFailed(Exception):
    """An answer is not complete, so nothing of the run is kept."""


def ask(create_message: Create, request: dict[str, Any]) -> dict[str, Any]:
    """Send one request, and keep the text of its answer."""
    response = create_message(**request)
    text = "\n".join(
        one.text for one in response.content if one.type == "text"
    ).strip()
    if response.stop_reason != "end_turn" or not text:
        raise RunFailed(f"The stop reason is {response.stop_reason}.")
    return {
        "model": response.model,
        "text": text,
        "input_tokens": response.usage.input_tokens,
        "output_tokens": response.usage.output_tokens,
    }


def write_summaries(
    create_message: Create, older: list[dict[str, Any]]
) -> list[dict[str, Any]]:
    """Put the older messages into one summary, round after round."""
    rounds: list[dict[str, Any]] = []
    for start in range(0, len(older), ROUND):
        part = older[start:start + ROUND]
        print(f"Summary, round {len(rounds) + 1} ...", flush=True)
        so_far = rounds[-1]["text"] if rounds else ""
        answer = ask(create_message, summary_request(so_far, part))
        rounds.append({
            "messages": f"{start + 1} to {start + len(part)}",
            "words": len(answer["text"].split()),
            **answer,
        })
    return rounds


def make_run(
    create_message: Create,
    name: str,
    summaries: list[dict[str, Any]] | None,
    sdk: str,
    date: str,
) -> dict[str, Any]:
    """Answer the question once. Without summaries, write them first."""
    case = replay()
    older, latest = split_history(case.messages)
    if summaries is None:
        summaries = write_summaries(create_message, older)
    facts = case.facts if name == "with_facts" else None
    request = build_request(facts, summaries[-1]["text"], latest, QUESTION)
    print("The question of the customer ...", flush=True)
    answer = ask(create_message, request)
    return {
        "kind": "live run",
        "date": date,
        "command": f"{COMMAND} {name}",
        "python": platform.python_version(),
        "sdk": sdk,
        "asked_model": MODEL,
        "model": answer["model"],
        "summaries": summaries,
        "context": request["messages"][0]["content"][0]["text"],
        "latest_messages": len(latest),
        "question": QUESTION,
        "answer": answer["text"],
        "input_tokens": answer["input_tokens"],
        "output_tokens": answer["output_tokens"],
    }


def count_sizes(count_tokens: Create) -> dict[str, int]:
    """The size of the parts in tokens. Counting tokens is free."""
    sizes = {}
    for name, trimmed in (("full", False), ("trimmed", True)):
        case = replay(trimmed)
        result = next(
            message for message in case.messages
            if not isinstance(message["content"], str)
            and '"lines"' in str(message["content"][0].get("content"))
        )
        order = result["content"][0]["content"]
        for part, text in (
            (f"order_{name}", order),
            (f"history_{name}", json.dumps(case.messages)),
        ):
            counted = count_tokens(
                model=MODEL, messages=[{"role": "user", "content": text}]
            )
            sizes[part] = counted.input_tokens
    return sizes


def run_to_text(run: dict[str, Any]) -> str:
    """The run for a reader."""
    lines = [
        f"Live run of {run['date']}, model {run['model']}, "
        f"anthropic {run['sdk']}",
        "A real model answered the last question of a long case. "
        "Kept as it came.",
        f"Command: {run['command']}",
    ]
    if run["command"].endswith("with_facts"):
        lines.append("The summary is the kept one of the run without_facts.")
    if "sizes" in run:
        sizes = ", ".join(f"{one}={n}" for one, n in run["sizes"].items())
        lines.append(f"Sizes in tokens: {sizes}")
    for number, one in enumerate(run["summaries"], start=1):
        lines += [
            "", f"--- Summary, round {number}: messages {one['messages']}, "
            f"{one['words']} words", one["text"],
        ]
    lines += [
        "", "--- What stands before the latest messages", run["context"],
        "", f"--- Then the latest {run['latest_messages']} messages, "
        "and the question", run["question"],
        "", f"--- The answer: input_tokens={run['input_tokens']}, "
        f"output_tokens={run['output_tokens']}", run["answer"],
    ]
    return "\n".join(lines) + "\n"


def keep(run: dict[str, Any], name: str, folder: Path) -> str:
    """Write the two files of a run, and return its text."""
    text = run_to_text(run)
    folder.mkdir(parents=True, exist_ok=True)
    (folder / f"{name}.json").write_text(
        json.dumps(run, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    (folder / f"{name}.txt").write_text(text, encoding="utf-8")
    return text


def check_of(run: dict[str, Any]) -> list[str]:
    """What the code can count. It is counted anew, and not kept."""
    asked = asked_facts()
    missing = [
        name for name, value in asked.items()
        if not stands_in(value, run["answer"])
    ]
    others = other_amounts(run["answer"])
    return [
        f"Check: {len(asked) - len(missing)} of {len(asked)} exact values "
        "stand in the answer",
        f"Check: missing: {', '.join(missing) or 'none'}",
        "Check: amounts that the case does not have: "
        f"{', '.join(others) or 'none'}",
    ]


def kept_summaries(folder: Path) -> list[dict[str, Any]]:
    """The summaries of the first run, written by the same model."""
    try:
        first = load_run("without_facts", folder)
    except FileNotFoundError:
        raise RunFailed("Make the run without_facts first.") from None
    if first["asked_model"] != MODEL:
        raise RunFailed(
            f"The run without_facts asked {first['asked_model']}, and this "
            f"one asks {MODEL}. Use the same model for both."
        )
    return first["summaries"]


def main(arguments: list[str]) -> int:
    """Make one run, and keep it when every answer is complete."""
    # a terminal that cannot show a sign of the answer prints "?"
    sys.stdout.reconfigure(errors="replace")  # type: ignore[union-attr]
    if len(arguments) != 1 or arguments[0] not in RUNS:
        print(f"Name one run: {' or '.join(RUNS)}")
        return 2
    name = arguments[0]
    if not os.environ.get("ANTHROPIC_API_KEY"):
        print(NO_KEY)
        return 1
    try:
        import anthropic
    except ImportError:
        print(NO_PACKAGE)
        return 1
    client = anthropic.Anthropic()  # reads ANTHROPIC_API_KEY
    date = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    print(f"Run: {name}, model: {MODEL}")
    try:
        if name == "with_facts":
            summaries, sizes = kept_summaries(FOLDER), {}
        else:
            # free, and first: a wrong key fails before a request costs money
            sizes = count_sizes(client.messages.count_tokens)
            summaries = None
        run = make_run(
            client.messages.create, name, summaries,
            anthropic.__version__, date,
        )
    except (anthropic.APIError, RunFailed) as error:
        print(f"The run failed, and nothing was kept. {error}")
        return 1
    if sizes:
        run["sizes"] = sizes
    print()
    print(keep(run, name, FOLDER))
    print("\n".join(check_of(run)))
    print(f"Kept: live/s12-case-facts/{name}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

"""One live run: a real model reads the 90 documents, in one batch.

  python -m eshopclaude.s13_reliability.live_run plan
  python -m eshopclaude.s13_reliability.live_run

plan needs no key, and it sends nothing. The run needs an API key and
the package anthropic, and it costs money. Most batches end within an
hour, and the limit is 24 hours. Stop the waiting with Ctrl+C when you
want: the same command goes on with the same batch.

The kept files are in live/s13-confidence-routing/.
"""

import json
import os
import platform
import sys
from pathlib import Path
from typing import Any

from eshopclaude.lab3_invoice_pipeline.batch import (
    PRICE_IN,
    PRICE_OUT,
    price,
)
from eshopclaude.lab3_invoice_pipeline.live_run import (
    now,
    refused,
    wait_for,
)
from eshopclaude.s03_agentic_loops.live_loop import NO_KEY, NO_PACKAGE
from eshopclaude.s11_structured_output.batch_plan import match
from eshopclaude.s13_reliability.confidence_tool import (
    MAX_TOKENS,
    reading_request,
    record_errors,
)
from eshopclaude.s13_reliability.documents import FIELDS, all_documents
from eshopclaude.settings import DEFAULT_MODEL, MODEL

COMMAND = "python -m eshopclaude.s13_reliability.live_run"
FOLDER = Path(__file__).resolve().parents[3] / "live" / (
    "s13-confidence-routing"
)
SENT = "batch_sent.json"  # not in git: the batch that is on its way
# A guess for one document, from the runs of lab 3.
TOKENS_IN, TOKENS_OUT = 2700, 700


class RunFailed(Exception):
    """The run cannot start or go on. The message says why."""


def requests() -> list[dict[str, Any]]:
    """One request for each document. Its name is the custom_id."""
    return [
        {"custom_id": name, "params": reading_request(document.text)}
        for name, document in all_documents().items()
    ]


def plan_lines() -> list[str]:
    """What the batch will cost, before anything is sent."""
    count = len(all_documents())
    usual = price(count * TOKENS_IN, count * TOKENS_OUT, batch=True)
    most = price(count * TOKENS_IN, count * MAX_TOKENS, batch=True)
    return [
        f"The batch: {count} requests, one for each document",
        f"The price: about {usual:.2f} US dollars. If every answer has its "
        "full length:",
        f"  {most:.2f} US dollars",
        f"  (half of {PRICE_IN:.2f} and {PRICE_OUT:.2f} US dollars for a "
        f"million tokens, {DEFAULT_MODEL})",
        "The time: most batches end within 1 hour, and the limit is 24 hours.",
    ]


def send(client: Any, folder: Path) -> str:
    """Send the batch one time, and write down its ID at once."""
    # no second try by itself: it could send, and bill, the batch twice
    once = client.with_options(max_retries=0)
    batch = once.messages.batches.create(requests=requests())
    folder.mkdir(parents=True, exist_ok=True)
    (folder / SENT).write_text(
        json.dumps({"id": batch.id}) + "\n", encoding="utf-8"
    )
    print(f"The batch is on its way: {batch.processing_status}.")
    return batch.id


def answer_of(result: dict[str, Any]) -> dict[str, Any]:
    """One result of the batch for the kept file, without its IDs."""
    if result["type"] != "succeeded":
        error = result.get("error", {}).get("error", {})
        errors = [f"{error.get('type', result['type'])}: no answer"]
        return {"stop_reason": None, "record": None, "errors": errors}
    message = result["message"]
    calls = [
        one["input"] for one in message["content"] if one["type"] == "tool_use"
    ]
    record = None
    errors = [f"no record: the stop reason is {message['stop_reason']}"]
    if message["stop_reason"] == "tool_use" and len(calls) == 1:
        record = calls[0]
        errors = record_errors(record)
    return {
        "model": message["model"],
        "stop_reason": message["stop_reason"],
        "input_tokens": message["usage"]["input_tokens"],
        "output_tokens": message["usage"]["output_tokens"],
        "record": record,
        "errors": errors,
    }


def run_to_text(run: dict[str, Any]) -> str:
    """The run for a reader: one line for each document."""
    documents = all_documents()
    lines = [
        f"Live run of {run['date']}, model {run['model']}, "
        f"anthropic {run['sdk']}",
        f"Command: {run['command']}",
        f"Requests: {len(run['documents'])} in one batch, tokens: "
        f"{run['input_tokens']:,} in, {run['output_tokens']:,} out",
        f"Price: {run['price']:.2f} US dollars, at half of the list price "
        "of that day",
        "",
        "Every value has its confidence behind it. !! marks a value that "
        "is not the one",
        "on the paper: we know the paper, and the model did not.",
        f"The order of the values: {', '.join(FIELDS)}",
        "",
    ]
    for name, one in run["documents"].items():
        if not one["record"] or one["errors"]:
            lines.append(f"{name}: {'; '.join(one['errors'])}")
            continue
        texts = []
        for field in FIELDS:
            got = one["record"][field]
            mark = "" if got["value"] == documents[name].paper[field] else "!!"
            texts.append(f"{mark}{got['value']} {got['confidence']:.2f}")
        lines.append(f"{name}: {' | '.join(texts)}")
        if one["record"]["conflict_detected"]:
            lines.append(f"  conflict: {one['record']['conflict_note']}")
    return "\n".join(lines) + "\n"


def make_run(client: Any, sdk: str, folder: Path) -> str:
    """Send the batch or go on with it, and keep what came back."""
    sent = folder / SENT
    if sent.exists():
        batch_id = json.loads(sent.read_text(encoding="utf-8"))["id"]
        print("A batch is on its way already. This run goes on with it.")
    else:
        print("\n".join(plan_lines()))
        if input("Send it? Type yes: ").strip().lower() != "yes":
            raise RunFailed("Nothing was sent.")
        batch_id = send(client, folder)
    wait_for(client, batch_id)
    results = [
        one.to_dict() for one in client.messages.batches.results(batch_id)
    ]
    # a batch gives its results in any order: the custom_id finds them
    found = match([{"custom_id": name} for name in all_documents()], results)
    answers = {name: answer_of(result) for name, result in found.items()}
    models = {one["model"] for one in answers.values() if "model" in one}
    tokens_in = sum(one.get("input_tokens", 0) for one in answers.values())
    tokens_out = sum(one.get("output_tokens", 0) for one in answers.values())
    run = {
        "kind": "live run",
        "date": now(),
        "command": COMMAND,
        "python": platform.python_version(),
        "sdk": sdk,
        "asked_model": MODEL,
        "model": ", ".join(sorted(models)),
        "input_tokens": tokens_in,
        "output_tokens": tokens_out,
        "price": round(price(tokens_in, tokens_out, batch=True), 4),
        "documents": answers,
    }
    text = run_to_text(run)
    kept = json.dumps(run, indent=1, ensure_ascii=False) + "\n"
    (folder / "readings.json").write_text(kept, encoding="utf-8")
    (folder / "readings.txt").write_text(text, encoding="utf-8")
    sent.unlink()
    return text


def main(arguments: list[str]) -> int:
    """Print the plan, or make the run."""
    # a terminal that cannot show a sign of the answer prints "?"
    sys.stdout.reconfigure(errors="replace")  # type: ignore[union-attr]
    if arguments == ["plan"]:
        print("\n".join(plan_lines()))
        print("Nothing was sent.")
        return 0
    if arguments:
        print("The only word that this command knows is: plan")
        return 2
    if not os.environ.get("ANTHROPIC_API_KEY"):
        print(NO_KEY)
        return 1
    try:
        import anthropic
    except ImportError:
        print(NO_PACKAGE)
        return 1
    client = anthropic.Anthropic()  # reads ANTHROPIC_API_KEY
    print(f"Model: {MODEL}")
    try:
        text = make_run(client, anthropic.__version__, FOLDER)
    except RunFailed as error:
        print(error)
        return 1
    except (anthropic.APIError, KeyboardInterrupt) as error:
        print(f"The run stopped. {error}")
        if (FOLDER / SENT).exists():
            print("The batch is safe. The same command goes on with it.")
        elif refused(error):
            print("Nothing was sent.")
        else:
            print(
                "It is not sure if the batch was sent. Look for it in the "
                "Claude Console\nbefore you start again: it can be there."
            )
        return 1
    print()
    print(text)
    print("Kept: live/s13-confidence-routing/readings.json, readings.txt")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

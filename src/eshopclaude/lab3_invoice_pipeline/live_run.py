"""The live runs of lab 3: a real model reads the documents.

  python -m eshopclaude.lab3_invoice_pipeline.live_run step1
  python -m eshopclaude.lab3_invoice_pipeline.live_run step2
  python -m eshopclaude.lab3_invoice_pipeline.live_run step3
  python -m eshopclaude.lab3_invoice_pipeline.live_run plan
  python -m eshopclaude.lab3_invoice_pipeline.live_run step4

The steps need an API key and the package anthropic, and they cost
money. plan needs no key: it says what the batch of step 4 will cost.
Step 4 can wait for hours. Stop it with Ctrl+C when you want: the same
command goes on with the same batch.

The kept files are in labs/lab3/recorded/.
"""

import json
import os
import platform
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace
from typing import Any, Callable

from eshopclaude.lab3_invoice_pipeline import report
from eshopclaude.lab3_invoice_pipeline.batch import (
    PRICE_IN,
    PRICE_OUT,
    batch_requests,
    finish,
    price,
)
from eshopclaude.lab3_invoice_pipeline.compare import LAB, sample
from eshopclaude.lab3_invoice_pipeline.lab_tool import SETTING, lab_request
from eshopclaude.lab3_invoice_pipeline.mailbox import mailbox
from eshopclaude.lab3_invoice_pipeline.pipeline import (
    answer_with,
    attempt_of,
    read_text,
)
from eshopclaude.s03_agentic_loops.live_loop import NO_KEY, NO_PACKAGE
from eshopclaude.s11_structured_output.batch_plan import match
from eshopclaude.s11_structured_output.checked_tool import checked_request
from eshopclaude.s11_structured_output.extraction import (
    SETTINGS,
    first_message,
)
from eshopclaude.s11_structured_output.retry_loop import Outcome
from eshopclaude.settings import DEFAULT_MODEL, MODEL

COMMAND = "python -m eshopclaude.lab3_invoice_pipeline.live_run"
SENT = LAB / "batch_sent.json"  # not in git: the batch that is on its way
NO_CURRENCY = "alder-0466"
SECONDS = 60  # between two questions for the state of the batch
Run = dict[str, Any]


class RunFailed(Exception):
    """A step cannot start or go on. The message says why."""


class Recorder:
    """The call of the API. It keeps every response for the files."""

    def __init__(self, create: Callable[..., Any]) -> None:
        """Keep the real call."""
        self.create = create
        self.responses: list[Any] = []

    def __call__(self, **request: Any) -> Any:
        """Send one request, and keep its response."""
        response = self.create(**request)
        self.responses.append(response)
        return response


def now() -> str:
    """The time in the form of the API."""
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def frame(step: str, sdk: str) -> Run:
    """What every kept file says about its run."""
    return {
        "kind": "live run",
        "date": now(),
        "command": f"{COMMAND} {step}",
        "python": platform.python_version(),
        "sdk": sdk,
        "tool_choice": SETTINGS[SETTING]["tool_choice"]["type"],
        "strict": SETTINGS[SETTING]["strict"],
        "asked_model": MODEL,
    }


def facts_of(response: Any) -> Run:
    """What a response says besides its record."""
    return {
        "model": response.model,
        "stop_reason": response.stop_reason,
        "blocks": [block.type for block in response.content],
        "input_tokens": response.usage.input_tokens,
        "output_tokens": response.usage.output_tokens,
    }


def answers_of(
    outcome: Outcome, responses: list[Any], source: str = ""
) -> list[Run]:
    """Every answer of a loop. source names the step of the first one."""
    given = len(outcome.attempts) - len(responses)
    facts: list[Run] = [{} for _ in range(given)]
    facts += [facts_of(one) for one in responses]
    return [
        {
            "from": source if number < given else "new",
            "errors": attempt.errors,
            **facts[number],
            "record": attempt.record,
        }
        for number, attempt in enumerate(outcome.attempts)
    ]


def one_answer(response: Any) -> Run:
    """The first answer for a document, with the errors of its record."""
    outcome = Outcome("", "", [attempt_of(response)])
    return answers_of(outcome, [response])[0]


# Steps 1 to 3


def step1(create: Callable[..., Any], sdk: str, folder: Path) -> str:
    """One request for each document, and one with the old schema."""
    run = frame("step1", sdk)
    documents = {}
    for name, text in sample().items():
        print(f"{name}: the model reads the document ...", flush=True)
        response = create(**lab_request(first_message(text)))
        documents[name] = {"answers": [one_answer(response)]}
    print(f"{NO_CURRENCY}: once more, with the schema of Section 11 ...")
    message = first_message(sample()[NO_CURRENCY])
    old = one_answer(create(**checked_request(message, SETTING)))
    run["documents"] = documents
    run["first_schema"] = {"document": NO_CURRENCY, "answers": [old]}
    return report.keep("step1_schema", run, folder)


def through_the_loop(
    create: Callable[..., Any], examples: bool, first: Run
) -> Run:
    """Every document through the loop, with a first answer or without."""
    documents = {}
    for name, text in sample().items():
        print(f"{name}: in the loop ...", flush=True)
        recorder = Recorder(create)
        record = first[name]["answers"][0]["record"] if first else None
        answer = answer_with(record) if record else None
        outcome = read_text(recorder, text, examples, answer)
        documents[name] = {
            "goes_to": outcome.goes_to,
            "reason": outcome.reason,
            "answers": answers_of(outcome, recorder.responses, "step 1"),
        }
    return documents


def step2(create: Callable[..., Any], sdk: str, folder: Path) -> str:
    """The records of step 1 in the loop. Only the retries are new."""
    first = kept("step1_schema", folder, "step1")["documents"]
    run = frame("step2", sdk)
    run["documents"] = through_the_loop(create, False, first)
    return report.keep("step2_retry", run, folder)


def step3(create: Callable[..., Any], sdk: str, folder: Path) -> str:
    """The same documents again, with two examples in the prompt."""
    kept("step2_retry", folder, "step2")
    run = frame("step3", sdk)
    run["documents"] = through_the_loop(create, True, {})
    return report.keep("step3_examples", run, folder)


def kept(name: str, folder: Path, step: str) -> Run:
    """A kept run that another step needs."""
    try:
        return report.load(name, folder)
    except FileNotFoundError as error:
        raise RunFailed(f"Make the run {step} first.") from error


# Step 4


def plan_lines(folder: Path) -> list[str]:
    """What the batch will cost, from the tokens of the sample."""
    run = kept("step3_examples", folder, "step3")
    first = [one["answers"][0] for one in run["documents"].values()]
    tokens_in = [one["input_tokens"] for one in first]
    tokens_out = [one["output_tokens"] for one in first]
    billed = len(mailbox()) - 1
    usual = price(
        billed * sum(tokens_in) / len(first),
        billed * sum(tokens_out) / len(first), batch=True,
    )
    most = price(billed * max(tokens_in), billed * max(tokens_out), batch=True)
    return [
        f"The batch: {billed + 1} requests. One file is too long on purpose,",
        "  so the API refuses it, and it is not billed.",
        f"The sample of step 3: {sum(tokens_in) // len(first):,} tokens in "
        f"and {sum(tokens_out) // len(first):,} out for one document",
        f"The price: about {usual:.2f} US dollars. If every answer is as long "
        "as the",
        f"  longest one of the sample: {most:.2f} US dollars. The second "
        "round costs",
        "  some cents more.",
        f"  (half of {PRICE_IN:.2f} and {PRICE_OUT:.2f} US dollars for a "
        f"million tokens, {DEFAULT_MODEL})",
        "The time: most batches end within 1 hour, and the limit is 24 hours.",
    ]


def send(client: Any, documents: dict[str, str]) -> str:
    """Send the batch one time, and write down its ID at once."""
    requests = batch_requests(documents)
    # no second try by itself: it could send, and bill, the batch twice
    once = client.with_options(max_retries=0)
    batch = once.messages.batches.create(requests=requests)
    SENT.write_text(json.dumps({"id": batch.id}) + "\n", encoding="utf-8")
    print(f"The batch is on its way: {len(requests)} requests.")
    return batch.id


def wait_for(client: Any, batch_id: str) -> Any:
    """Ask for the state of the batch until it has ended."""
    asked = 0
    while True:
        batch = client.messages.batches.retrieve(batch_id)
        if batch.processing_status == "ended":
            return batch
        if asked % 5 == 0:
            print(
                f"  {batch.processing_status}, waiting for {asked} minutes. "
                "Ctrl+C stops the waiting, and not the batch.", flush=True,
            )
        asked += 1
        time.sleep(SECONDS)


def result_to_dict(result: Run) -> Run:
    """One result of the batch for the kept file, without its IDs."""
    if result["type"] == "errored":
        error = result["error"]["error"]
        found = {"type": error["type"], "message": error["message"]}
        return {"type": "errored", "error": found, "answers": []}
    if result["type"] != "succeeded":
        return {"type": result["type"], "answers": []}
    message = result["message"]
    response = SimpleNamespace(
        model=message["model"],
        stop_reason=message["stop_reason"],
        content=[
            SimpleNamespace(type=block["type"], input=block.get("input"))
            for block in message["content"]
        ],
        usage=SimpleNamespace(
            input_tokens=message["usage"]["input_tokens"],
            output_tokens=message["usage"]["output_tokens"],
        ),
    )
    return {"type": "succeeded", "answers": [one_answer(response)]}


def step4(client: Any, sdk: str, folder: Path) -> str:
    """Send the batch, wait for it, and send only what failed again."""
    documents = {name: one.text for name, one in mailbox().items()}
    if SENT.exists():
        batch_id = json.loads(SENT.read_text(encoding="utf-8"))["id"]
        print("A batch is on its way already. This run goes on with it.")
    else:
        print("\n".join(plan_lines(folder)))
        if input("Send it? Type yes: ").strip().lower() != "yes":
            raise RunFailed("Nothing was sent.")
        batch_id = send(client, documents)
    batch = wait_for(client, batch_id)
    results = [
        one.to_dict() for one in client.messages.batches.results(batch_id)
    ]
    found = match([{"custom_id": name} for name in documents], results)
    run = frame("step4", sdk)
    run["created_at"] = as_text(batch.created_at)
    run["ended_at"] = as_text(batch.ended_at)
    run["documents"] = {
        name: result_to_dict(result) for name, result in found.items()
    }
    print(report.keep("step4_batch", run, folder))
    text = second_round(client.messages.create, sdk, folder, found, documents)
    SENT.unlink()
    return text


def as_text(moment: Any) -> str:
    """A time of the API as text, with its seconds."""
    if isinstance(moment, datetime):
        moment = moment.astimezone(timezone.utc).isoformat()
    return moment[:19] + "Z"


def second_round(
    create: Callable[..., Any],
    sdk: str,
    folder: Path,
    found: dict[str, Run],
    documents: dict[str, str],
) -> str:
    """Every result to its end. Only a failed one needs a new request."""
    run = frame("step4", sdk)
    run["started_at"] = now()
    ends = {}
    for name, result in found.items():
        recorder = Recorder(create)
        outcome, changed = finish(recorder, result, documents[name])
        if recorder.responses:
            print(f"{name}: sent again", flush=True)
        ends[name] = {
            "goes_to": outcome.goes_to,
            "reason": outcome.reason,
            "changed": changed,
            "answers": answers_of(outcome, recorder.responses, "the batch"),
        }
    run["finished_at"] = now()
    run["documents"] = ends
    return report.keep("step4_second_round", run, folder)


# The command


def refused(error: BaseException) -> bool:
    """True when the API surely did not take the request: a 4xx."""
    return 400 <= getattr(error, "status_code", 0) < 500


def main(arguments: list[str]) -> int:
    """Make one step, and keep it when it is complete."""
    # a terminal that cannot show a sign of the answer prints "?"
    sys.stdout.reconfigure(errors="replace")  # type: ignore[union-attr]
    steps = {"step1": step1, "step2": step2, "step3": step3, "step4": step4}
    if len(arguments) != 1 or arguments[0] not in (*steps, "plan"):
        print(f"Name one of these: {', '.join(steps)}, plan")
        return 2
    step = arguments[0]
    folder = report.RECORDED
    if step == "plan":
        try:
            print("\n".join(plan_lines(folder)))
        except RunFailed as error:
            print(error)
            return 1
        print("Nothing was sent.")
        return 0
    if not os.environ.get("ANTHROPIC_API_KEY"):
        print(NO_KEY)
        return 1
    try:
        import anthropic
    except ImportError:
        print(NO_PACKAGE)
        return 1
    client = anthropic.Anthropic()  # reads ANTHROPIC_API_KEY
    print(f"{step}, model: {MODEL}")
    call = client if step == "step4" else client.messages.create
    try:
        text = steps[step](call, anthropic.__version__, folder)
    except RunFailed as error:
        print(error)
        return 1
    except (anthropic.APIError, KeyboardInterrupt) as error:
        print(f"The run stopped. {error}")
        if step == "step4" and SENT.exists():
            print("The batch is safe. The same command goes on with it.")
        elif step == "step4" and not refused(error):
            print(
                "It is not sure if the batch was sent. Look for it in the "
                "Claude Console\nbefore you start again: it can be there."
            )
        else:
            print("Nothing was kept.")
        return 1
    print()
    print(text)
    print(f"Kept: labs/lab3/recorded/{', '.join(report.STEPS[step])}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

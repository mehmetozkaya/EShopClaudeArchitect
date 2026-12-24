"""One batch of six documents, from its plan to the next batch.

Start it with: python -m eshopclaude.s11_structured_output.batch_demo
No batch is sent. prepared_batch_results.jsonl holds results in the
shape of the API, and we wrote them ourselves. The plan, the match and
the choice of the next step are real, and no key is needed.
"""

import json
from typing import Any

from eshopclaude.s11_structured_output.batch_plan import (
    PAGE_BREAK,
    PROCESSING_HOURS,
    SPARE_HOURS,
    batch_requests,
    documents_to_send_again,
    hours_to_wait,
    match,
    next_step,
    submission_hours,
)
from eshopclaude.s11_structured_output.extraction import HERE, load_document

PROMISE_HOURS = 30
ARCHIVE = "harbor-2026-archive"
WORDS = {
    "accept": "accepted",
    "person": "to a person",
    "retry": "to the retry loop",
    "again": "send again, unchanged",
    "split": "send again, split",
}


def archive(pages: int = 1500) -> str:
    """A stand-in for one file that holds all invoices of a year."""
    return PAGE_BREAK.join(
        f"HARBOR DOCK SUPPLY B.V.\nINVOICE HD/2026/{n:04d}\n"
        for n in range(1, pages + 1)
    )


def documents_of_the_batch() -> dict[str, str]:
    """The five documents of the folder, and the archive."""
    names = (
        "alder-0417", "harbor-2231", "harbor-2260", "lotus-1188", "lotus-1203",
    )
    return {name: load_document(name) for name in names} | {ARCHIVE: archive()}


def prepared_results() -> list[dict[str, Any]]:
    """The results, one JSON object in each line of the file."""
    path = HERE / "prepared_batch_results.jsonl"
    lines = path.read_text(encoding="utf-8").splitlines()
    return [json.loads(line) for line in lines]


def main() -> None:
    """Print the plan, the results and the next batch."""
    wait = hours_to_wait(PROMISE_HOURS)
    times = ", ".join(f"{h:02d}:00" for h in submission_hours(PROMISE_HOURS))
    print("The results are prepared. The plan and the match are real.")
    print()
    print(f"The promise: a record {PROMISE_HOURS} hours after its document")
    print(f"  a batch every {wait} hours: {times}")
    print(
        f"  the worst case: {wait} + {PROCESSING_HOURS} = "
        f"{wait + PROCESSING_HOURS} hours, and {SPARE_HOURS} to spare"
    )
    documents = documents_of_the_batch()
    requests = batch_requests(documents)
    results = prepared_results()
    steps = {
        name: next_step(result, documents[name])
        for name, result in match(requests, results).items()
    }
    kinds = {one["custom_id"]: one["result"]["type"] for one in results}
    print()
    print(f"{'custom_id':<21}{'result':<11}what happens next")
    for name, step in steps.items():
        print(f"{name:<21}{kinds[name]:<11}{WORDS[step.action]}")
        if step.reason:
            print(f"{'':<32}  {step.reason}")
    # one request expired, so this batch took its whole 24 hours
    left = PROMISE_HOURS - wait - PROCESSING_HOURS
    hours_left = dict.fromkeys(documents, left) | {ARCHIVE: None}
    ways = documents_to_send_again(documents, steps, hours_left)
    parts = list(ways["batch"])
    print()
    print("Only the failed documents go out again")
    print(f"  now, to the synchronous API: {', '.join(ways['now'])}")
    print(f"    {left} hours can be left of its promise: too few for a batch")
    print(f"  in the next batch: {parts[0]} to {parts[-1]}")
    print(f"    {len(parts)} requests, and nobody waits for an archive")


if __name__ == "__main__":
    main()

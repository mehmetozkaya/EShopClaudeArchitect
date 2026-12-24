"""Five documents through the retry loop, with prepared answers.

Start it with: python -m eshopclaude.s11_structured_output.retry_demo
The model is a script: prepared_answers.json holds the records that it
gives. We wrote them ourselves, two of them with a wrong value. The
validation and the loop are real, and no key is needed.
"""

import json
from typing import Any

from eshopclaude.s11_structured_output.extraction import HERE
from eshopclaude.s11_structured_output.retry_loop import (
    Outcome,
    read_document,
)
from eshopclaude.scripted_model import ScriptedModel


def prepared_records() -> dict[str, list[dict[str, Any]]]:
    """For each document the records of its answers, in their order."""
    path = HERE / "prepared_answers.json"
    return json.loads(path.read_text(encoding="utf-8"))


def as_response(record: dict[str, Any], number: int) -> dict[str, Any]:
    """A record as one response in the shape of the API."""
    return {
        "id": f"msg_prepared_{number}",
        "type": "message",
        "role": "assistant",
        "model": "a-prepared-model",
        "content": [
            {
                "type": "tool_use",
                "id": f"toolu_prepared_{number}",
                "name": "extract_invoice",
                "input": record,
            }
        ],
        "stop_reason": "tool_use",
        "stop_sequence": None,
        "usage": {"input_tokens": 0, "output_tokens": 0},
    }


def scripted(records: list[dict[str, Any]]) -> ScriptedModel:
    """The model as a script that gives these records."""
    return ScriptedModel(
        [as_response(one, n) for n, one in enumerate(records, start=1)]
    )


def outcome_to_text(name: str, outcome: Outcome) -> list[str]:
    """The way of one document, one line for each answer."""
    lines = [name]
    for number, attempt in enumerate(outcome.attempts, start=1):
        for error in attempt.errors or ["no error"]:
            lines.append(f"  answer {number}: {error}")
    if outcome.goes_to == "accepted":
        lines.append(f"  ACCEPTED, retries: {outcome.retries}")
    else:
        lines.append(f"  TO A PERSON, retries: {outcome.retries}")
        lines.append(f"    {outcome.reason}")
    return lines


def main() -> None:
    """Send all documents through the loop, and print what happens."""
    print("The model is a script. The validation and the loop are real.")
    outcomes = {}
    for name, records in prepared_records().items():
        outcomes[name] = read_document(scripted(records).create, name)
        print()
        print("\n".join(outcome_to_text(name, outcomes[name])))
    accepted = [o for o in outcomes.values() if o.goes_to == "accepted"]
    retries = sum(one.retries for one in outcomes.values())
    solved = sum(len(one.solved) for one in outcomes.values())
    print()
    print(
        f"{len(outcomes)} documents: {len(accepted)} accepted, "
        f"{len(outcomes) - len(accepted)} to a person"
    )
    print(f"{retries} retries solved {solved} errors")


if __name__ == "__main__":
    main()

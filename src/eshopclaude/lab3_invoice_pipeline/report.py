"""The kept runs of the lab, and what they show.

  python -m eshopclaude.lab3_invoice_pipeline.report step2
prints the text of a step again from its kept file. No model is called.
"""

import json
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path
from typing import Any

from eshopclaude.lab3_invoice_pipeline.batch import PROMISE_HOURS, price
from eshopclaude.lab3_invoice_pipeline.compare import (
    FIELDS,
    LAB,
    MAY_BE_MISSING,
    differences,
    readings,
    right_way,
)
from eshopclaude.lab3_invoice_pipeline.mailbox import FORMS, mailbox
from eshopclaude.s11_structured_output.batch_plan import (
    PROCESSING_HOURS,
    SPARE_HOURS,
    fits_into_a_batch,
    hours_to_wait,
)

RECORDED = LAB / "recorded"
STEPS = {
    "step1": ("step1_schema",),
    "step2": ("step2_retry",),
    "step3": ("step3_examples",),
    "step4": ("step4_batch", "step4_second_round"),
}
Run = dict[str, Any]


# The kept files


def shown(value: Any) -> str:
    """A value as JSON on one line."""
    return json.dumps(value, ensure_ascii=False)


def to_json(run: Run) -> str:
    """The run as JSON, with one line for each document."""
    lines = []
    for key, value in run.items():
        if isinstance(value, dict) and value:
            inner = ",\n".join(
                f"    {json.dumps(name)}: {shown(one)}"
                for name, one in value.items()
            )
            lines.append(f"  {json.dumps(key)}: {{\n{inner}\n  }}")
        else:
            lines.append(f"  {json.dumps(key)}: {shown(value)}")
    return "{\n" + ",\n".join(lines) + "\n}\n"


def keep(name: str, run: Run, folder: Path) -> str:
    """Write the two files of a run, and return its text."""
    text = TEXTS[name](run, folder)
    folder.mkdir(parents=True, exist_ok=True)
    (folder / f"{name}.json").write_text(to_json(run), encoding="utf-8")
    (folder / f"{name}.txt").write_text(text, encoding="utf-8")
    return text


def load(name: str, folder: Path) -> Run:
    """One kept run."""
    path = folder / f"{name}.json"
    return json.loads(path.read_text(encoding="utf-8"))


# Small parts of a text


def short(value: Any) -> str:
    """A value as the texts print it. A list says only its length."""
    return f"{len(value)} lines" if isinstance(value, list) else shown(value)


def paid(answers: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """The answers of this run. The others were paid in an earlier step."""
    return [one for one in answers if one["from"] == "new"]


def head(title: str, run: Run, answers: list[dict[str, Any]]) -> list[str]:
    """The first lines of a text: the run, its command and its tokens."""
    models = sorted({one["model"] for one in answers}) or ["not called"]
    tokens_in = sum(one["input_tokens"] for one in answers)
    tokens_out = sum(one["output_tokens"] for one in answers)
    return [
        title,
        f"Live run of {run['date']}, model {', '.join(models)}, "
        f"anthropic {run['sdk']}",
        f"Command: {run['command']}",
        f"Answers: {len(answers)}, tokens: {tokens_in:,} in, "
        f"{tokens_out:,} out",
        "",
    ]


def values_table(
    records: dict[str, dict[str, Any] | None],
    ours: dict[str, dict[str, Any]],
) -> list[str]:
    """The fields that a document can lack, and what differs from us."""
    widths = (17, 14, 14, 10)
    names = "".join(f"{n:<{w}}" for n, w in zip(MAY_BE_MISSING, widths))
    lines, notes = [f"{'document':<16}{names}other fields"], []
    for name, record in records.items():
        other = differences(ours[name], record)
        if record is None:
            lines.append(f"{name:<16}no record")
            continue
        cells = "".join(
            f"{(record[f] or 'null') + (' *' if f in other else ''):<{w}}"
            for f, w in zip(MAY_BE_MISSING, widths)
        )
        rest = [field for field in other if field not in MAY_BE_MISSING]
        lines.append(f"{name:<16}{cells}{', '.join(rest) or 'the same'}")
        notes += [
            f"  {name}: {field} is {short(record[field])}, "
            f"and we read {short(ours[name][field])}"
            for field in other
        ]
    if notes:
        lines += ["", "Not what we read in the document:", *notes]
    return lines


def missing_values(
    records: dict[str, dict[str, Any] | None],
    ours: dict[str, dict[str, Any]],
) -> tuple[int, int]:
    """How many values no document prints, and how many came as null."""
    empty = [
        (name, field) for name in records for field in MAY_BE_MISSING
        if ours[name][field] is None
    ]
    null = [
        1 for name, field in empty
        if records[name] is not None and records[name][field] is None
    ]
    return len(empty), len(null)


def changes(before: dict[str, Any], after: dict[str, Any]) -> list[str]:
    """Every value that is new in a record, also inside its lines."""
    found = []
    for field, value in after.items():
        old = before[field]
        if field == "lines" and len(old) == len(value):
            found += [
                f"lines.{n}.{key}: {shown(one[key])} -> {shown(two[key])}"
                for n, (one, two) in enumerate(zip(old, value))
                for key in two if one[key] != two[key]
            ]
        elif value != old:
            found.append(f"{field}: {short(old)} -> {short(value)}")
    return found


def way_lines(name: str, one: dict[str, Any]) -> list[str]:
    """The way of one document, one line for each answer."""
    lines, before = [name], None
    for number, answer in enumerate(one["answers"], start=1):
        source = "" if answer["from"] == "new" else f", of {answer['from']}"
        for error in answer["errors"] or ["no error"]:
            lines.append(f"  answer {number}{source}: {error}")
        record = answer["record"]
        if before is not None and record is not None:
            lines += [f"    changed: {x}" for x in changes(before, record)]
        before = record or before
    where = "ACCEPTED" if one["goes_to"] == "accepted" else "TO A PERSON"
    lines.append(f"  {where}{': ' + one['reason'] if one['reason'] else ''}")
    return lines


def errors_by_result(
    run: Run, ours: dict[str, dict[str, Any]]
) -> tuple[list[str], list[str], list[str]]:
    """What a retry did with each error: solved, hidden, or left.

    Hidden: no check finds an error any more, and the value is still not
    the one that the document prints. That is no success of a retry.
    """
    solved, hidden, left = [], [], []
    for name, one in run["documents"].items():
        *earlier, last = one["answers"]
        errors = [e.split(":")[0] for a in earlier for e in a["errors"]]
        still = [e.split(":")[0] for e in last["errors"]]
        other = differences(ours[name], last["record"])
        for field in dict.fromkeys(errors):
            found = solved
            if last["record"] is None or field in still:
                found = left
            elif field.split(".")[0] in other:
                found = hidden
            found.append(f"{name} {field}")
    return solved, hidden, left


def firsts(run: Run) -> dict[str, dict[str, Any]]:
    """The first answer for each document."""
    return {n: one["answers"][0] for n, one in run["documents"].items()}


def records_of(answers: dict[str, dict[str, Any]]) -> dict[str, Any]:
    """The record of each answer, or None."""
    return {name: one["record"] for name, one in answers.items()}


def currency_of(record: dict[str, Any] | None) -> str:
    """The currency of a record, when there is a record."""
    return "no record" if record is None else shown(record["currency"])


# One text for each kept file


def step1_text(run: Run, folder: Path) -> str:
    """Step 1: every null, and the currency that nobody printed."""
    ours = readings()
    first = firsts(run)
    old = run["first_schema"]["answers"][0]
    name = run["first_schema"]["document"]
    lines = head(
        "Lab 3, step 1: eight new documents, one request for each", run,
        [*first.values(), old],
    )
    records = records_of(first)
    lines += values_table(records, ours)
    empty, null = missing_values(records, ours)
    lines += [
        "",
        f"Values that the documents do not print: {empty}. "
        f"Null in the record: {null}",
        "",
        f"The currency of {name}, which prints none",
        "  the schema of Section 11 forces a text: "
        f"{currency_of(old['record'])}",
        "  the schema of the lab allows null: "
        f"{currency_of(records[name])}",
    ]
    return "\n".join(lines) + "\n"


def loop_answers(run: Run) -> list[dict[str, Any]]:
    """Every answer that a run of the loop paid for."""
    ways = [one["answers"] for one in run["documents"].values()]
    return [answer for answers in ways for answer in paid(answers)]


def step2_text(run: Run, folder: Path) -> str:
    """Step 2: which errors a retry solved, and which it did not."""
    lines = head(
        "Lab 3, step 2: the records of step 1 in the retry loop", run,
        loop_answers(run),
    )
    for name, one in run["documents"].items():
        lines += [*way_lines(name, one), ""]
    solved, hidden, left = errors_by_result(run, readings())
    lines.append(f"Solved by a retry: {', '.join(solved) or 'nothing'}")
    if hidden:
        lines.append(
            f"No error any more, but not what we read: {', '.join(hidden)}"
        )
    lines.append(f"Not solved: {', '.join(left) or 'nothing'}")
    lines.append("To a person without a retry:")
    lines += [
        f"  {name}: {one['reason']}"
        for name, one in run["documents"].items()
        if one["goes_to"] == "person" and len(one["answers"]) == 1
    ]
    return "\n".join(lines) + "\n"


def step3_text(run: Run, folder: Path) -> str:
    """Step 3: the same documents, without and with two examples."""
    ours = readings()
    first = {
        "without": firsts(load("step2_retry", folder)), "with": firsts(run)
    }
    lines = head(
        "Lab 3, step 3: the same documents, with two examples in the prompt",
        run, loop_answers(run),
    )
    lines.append(f"{'first answers':<34}{'no examples':<16}two examples")
    clean, right = {}, {}
    for key, answers in first.items():
        clean[key] = sum(not one["errors"] for one in answers.values())
        right[key] = sum(
            len(FIELDS) - len(differences(ours[name], one["record"]))
            for name, one in answers.items()
        )
    for words, found, total in (
        ("without an error", clean, len(ours)),
        ("values as we read them", right, len(ours) * len(FIELDS)),
    ):
        lines.append(
            f"  {words:<32}{f'''{found['without']} of {total}''':<16}"
            f"{found['with']} of {total}"
        )
    lines.append("")
    for name in ours:
        errors = [first[key][name]["errors"] for key in ("without", "with")]
        if any(errors):
            lines.append(name)
            for words, found in zip(("no examples", "two examples"), errors):
                lines += [f"  {words}: {e}" for e in found or ["no error"]]
    lines.append("")
    lines += values_table(records_of(first["with"]), ours)
    lines += ["", "The way of each document that needed a retry"]
    for name, one in run["documents"].items():
        if len(one["answers"]) > 1:
            lines += way_lines(name, one)
    return "\n".join(lines) + "\n"


def hours(start: str, end: str) -> float:
    """The hours between two times of the API."""
    first, last = (
        datetime.fromisoformat(one.replace("Z", "+00:00"))
        for one in (start, end)
    )
    return (last - first).total_seconds() / 3600


def minutes(value: float) -> str:
    """Hours as 0:18."""
    whole = round(value * 60)
    return f"{whole // 60}:{whole % 60:02d}"


def step4_batch_text(run: Run, folder: Path) -> str:
    """Step 4, the batch: its time, its counts, and every failure."""
    documents = run["documents"]
    answers = [a for one in documents.values() for a in one["answers"]]
    lines = head(
        f"Lab 3, step 4: one batch of {len(documents)} documents", run, answers
    )
    counts = Counter(one["type"] for one in documents.values())
    tokens = [sum(a[f"{x}put_tokens"] for a in answers) for x in ("in", "out")]
    lines += [
        f"Sent {run['created_at']}, ended {run['ended_at']}: "
        f"{minutes(hours(run['created_at'], run['ended_at']))} hours",
        "Results: " + ", ".join(f"{n} {kind}" for kind, n in counts.items()),
        f"Price: {price(*tokens, batch=True):.2f} US dollars, "
        "at half of the list price of that day",
        "",
        "Every other document has a record without an error.",
        f"{'custom_id':<14}{'result':<11}what the API or our checks say",
    ]
    for name, one in documents.items():
        wrong = [e for a in one["answers"] for e in a["errors"]]
        if one.get("error"):
            wrong = [f"{one['error']['type']}: {one['error']['message']}"]
        for error in wrong or ([] if one["answers"] else ["no answer"]):
            lines.append(f"{name:<14}{one['type']:<11}{error}")
    return "\n".join(lines) + "\n"


def time_lines(batch: Run, run: Run) -> list[str]:
    """The time of the whole way against the promise."""
    wait = hours_to_wait(PROMISE_HOURS)
    took = hours(batch["created_at"], batch["ended_at"])
    # the clock of this computer can be a little behind the one of the API
    gap = max(0.0, hours(batch["ended_at"], run["started_at"]))
    second = hours(run["started_at"], run["finished_at"])
    left = PROMISE_HOURS - wait - took - gap
    sure = "sure" if fits_into_a_batch(left) else "not sure"
    return [
        f"The promise: a record {PROMISE_HOURS} hours after its document",
        f"  waiting for the batch, at most: {minutes(wait)}",
        f"  the batch: {minutes(took)}, and it can take "
        f"{minutes(PROCESSING_HOURS)}",
        f"  until we read its results: {minutes(gap)}",
        f"  a second batch was {sure}: {minutes(left)} hours were left, and "
        f"it needs {minutes(PROCESSING_HOURS + SPARE_HOURS)}",
        f"  the second round, on the synchronous API: {minutes(second)}",
        f"  together: {minutes(wait + took + gap + second)}",
    ]


def second_round_text(run: Run, folder: Path) -> str:
    """Step 4, the second round: what went out again, and the end."""
    made = mailbox()
    documents = run["documents"]
    lines = head(
        "Lab 3, step 4: only the failed documents go out again", run,
        loop_answers(run),
    )
    again = {n: one for n, one in documents.items() if paid(one["answers"])}
    for name, one in again.items():
        way = way_lines(name, one)
        lines += [way[0], f"  what we changed: {one['changed']}", *way[1:]]
    lines += ["", *time_lines(load("step4_batch", folder), run), ""]
    lines.append(
        f"{'at the end':<14}{'documents':<11}{'accepted':<10}"
        f"{'to a person':<13}values as we wrote them"
    )
    silent, astray, sums = [], [], Counter()
    for form in FORMS:
        row = Counter()
        for name, one in documents.items():
            if made[name].form != form:
                continue
            ours = made[name].reading
            record = one["answers"][-1]["record"] if one["answers"] else None
            other = differences(ours, record)
            row.update({
                "documents": 1, one["goes_to"]: 1, "values": len(FIELDS),
                "right": len(FIELDS) - len(other),
            })
            if other and one["goes_to"] == "accepted":
                silent += [
                    f"  {name}: {f} is {short(record[f])}, and the document "
                    f"says {short(ours[f])}" for f in other
                ]
            if one["goes_to"] != right_way(ours):
                astray.append(
                    f"  {name}: {one['goes_to']}, and it should be "
                    f"{right_way(ours)}: {one['reason'] or 'no reason'}"
                )
        sums.update(row)
        lines.append(count_line(form, row))
    lines.append(count_line("all", sums))
    lines += ["", "Accepted, with a value that is wrong:"]
    lines += silent or ["  none"]
    lines += ["", "On the wrong way:", *(astray or ["  none"])]
    return "\n".join(lines) + "\n"


def count_line(name: str, row: Counter) -> str:
    """One row of the last table."""
    return (
        f"{name:<14}{row['documents']:<11}{row['accepted']:<10}"
        f"{row['person']:<13}{row['right']} of {row['values']}"
    )


TEXTS = {
    "step1_schema": step1_text,
    "step2_retry": step2_text,
    "step3_examples": step3_text,
    "step4_batch": step4_batch_text,
    "step4_second_round": second_round_text,
}


def main(arguments: list[str]) -> int:
    """Print the text of one step again."""
    if len(arguments) != 1 or arguments[0] not in STEPS:
        print(f"Name one step: {', '.join(STEPS)}")
        return 2
    for name in STEPS[arguments[0]]:
        try:
            print(TEXTS[name](load(name, RECORDED), RECORDED))
        except FileNotFoundError:
            print(f"There is no kept run {name} in labs/lab3/recorded/.")
            return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

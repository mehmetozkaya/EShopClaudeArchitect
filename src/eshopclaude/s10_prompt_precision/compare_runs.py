"""Put the two kept live runs side by side.

Start it with: python -m eshopclaude.s10_prompt_precision.compare_runs
It reads the two kept runs in live/s10-review-prompt/, and the file
run_labels.json. There a person has labeled every finding of both
runs by hand: accepted or dismissed, with the reason, and which of
the four problems of known_problems.json it names. When the labels do
not fit the runs, it prints what is wrong, and no table. No model is
called.
"""

import json
import sys
from pathlib import Path
from typing import Any

from eshopclaude.s10_prompt_precision.live_run import FOLDER, NAMES
from eshopclaude.s10_prompt_precision.review import (
    findings_of,
    known_problems,
    says_no_findings,
)

RUN_LABELS = Path(__file__).with_name("run_labels.json")
HEADS = {"first_prompt": "first prompt", "second_prompt": "second prompt"}


def load_run(name: str, folder: Path = FOLDER) -> dict[str, Any]:
    """One kept run."""
    path = folder / f"{name}.json"
    return json.loads(path.read_text(encoding="utf-8"))


def load_labels(path: Path = RUN_LABELS) -> list[dict[str, Any]]:
    """The labels of the findings of both runs."""
    return json.loads(path.read_text(encoding="utf-8"))


def label_problems(
    labels: list[dict[str, Any]], runs: dict[str, dict[str, Any]]
) -> list[str]:
    """What is wrong with the labels: each finding needs exactly one."""
    found = []
    known = {one["id"] for one in known_problems()}
    for name, run in runs.items():
        count = len(findings_of(run["answer"]))
        if not count and not says_no_findings(run["answer"]):
            found.append(f"{name}: the script reads no finding in the answer")
        numbers = [one["finding"] for one in labels if one["run"] == name]
        if sorted(numbers) != list(range(1, count + 1)):
            found.append(
                f"{name}: {count} findings, and labels for {sorted(numbers)}"
            )
    for one in labels:
        where = f"{one['run']}, finding {one['finding']}"
        if one["label"] not in ("accepted", "dismissed"):
            found.append(f"{where}: no such label: {one['label']}")
        if one["problem"] is not None and one["problem"] not in known:
            found.append(f"{where}: no such problem: {one['problem']}")
        if one["problem"] is not None and one["label"] != "accepted":
            found.append(f"{where}: a known problem is no false positive")
        if not one["reason"].strip():
            found.append(f"{where}: no reason")
    return found


def compare(labels: list[dict[str, Any]]) -> str:
    """The table: what each prompt found, and what was dismissed."""

    def cells(texts: list[str]) -> str:
        return "".join(f"{text:>15}" for text in texts)

    def of_run(name: str, **wanted: Any) -> list[dict[str, Any]]:
        return [
            one for one in labels
            if one["run"] == name
            and all(one[key] == value for key, value in wanted.items())
        ]

    lines = [f"{'':<24}" + cells([HEADS[name] for name in NAMES])]
    for problem in known_problems():
        found = [of_run(name, problem=problem["id"]) for name in NAMES]
        lines.append(
            f"{problem['id']:<24}"
            + cells(["found" if one else "not found" for one in found])
        )
    others = [
        str(len(of_run(name, problem=None, label="accepted")))
        for name in NAMES
    ]
    dismissed = [str(len(of_run(name, label="dismissed"))) for name in NAMES]
    everything = [str(len(of_run(name))) for name in NAMES]
    lines += [
        f"{'accepted, not planned':<24}" + cells(others),
        f"{'dismissed':<24}" + cells(dismissed),
        f"{'all findings':<24}" + cells(everything),
    ]
    return "\n".join(lines)


def main() -> int:
    """Print the comparison of the two kept runs."""
    files = [RUN_LABELS, *(FOLDER / f"{name}.json" for name in NAMES)]
    missing = [path.name for path in files if not path.exists()]
    if missing:
        print(f"Not there yet: {', '.join(missing)}")
        return 1
    labels = load_labels(RUN_LABELS)
    runs = {name: load_run(name, FOLDER) for name in NAMES}
    problems = label_problems(labels, runs)
    if problems:
        print("The labels do not fit the runs:")
        print("\n".join(problems))
        return 1
    print(compare(labels))
    return 0


if __name__ == "__main__":
    sys.exit(main())

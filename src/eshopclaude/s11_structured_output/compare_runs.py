"""Put the records of the two kept runs beside our own reading.

Start it with: python -m eshopclaude.s11_structured_output.compare_runs
No model is called. expected_records.json holds what a person reads in
each document. Texts such as a description are not compared: two right
descriptions can have different words.
"""

import json
import sys
from pathlib import Path
from typing import Any

from eshopclaude.s11_structured_output.extraction import HERE, SETTINGS

LEFT_OUT = "left out"  # only a strict tool guarantees that a field is there
FOLDER = Path(__file__).resolve().parents[3] / "live" / "s11-invoice-schema"


def expected_records() -> dict[str, dict[str, Any]]:
    """Our own reading of each document."""
    path = HERE / "expected_records.json"
    return json.loads(path.read_text(encoding="utf-8"))


def comparable(record: dict[str, Any]) -> dict[str, Any]:
    """A record in the form of our own reading, also a broken one."""
    lines = record.get("lines", LEFT_OUT)
    if isinstance(lines, list) and all(isinstance(x, dict) for x in lines):
        names = ("quantity", "unit_price", "amount")
        lines = [[one.get(name, LEFT_OUT) for name in names] for one in lines]
    return {**record, "lines": lines}


def differences(name: str, record: dict[str, Any]) -> list[str]:
    """The fields that differ from our own reading of the document."""
    found = comparable(record)
    return [
        field for field, value in expected_records()[name].items()
        if found.get(field, LEFT_OUT) != value
    ]


def load_run(setting: str, folder: Path = FOLDER) -> dict[str, Any]:
    """One kept run."""
    path = folder / f"{setting}.json"
    return json.loads(path.read_text(encoding="utf-8"))


def shown(value: Any) -> str:
    """A value as the table prints it."""
    if isinstance(value, list):
        return f"{len(value)} lines"
    return "null" if value is None else str(value)


def table(runs: dict[str, dict[str, Any]]) -> list[str]:
    """One block for each document: our reading, and both runs."""
    lines = []
    for name, expected in expected_records().items():
        head = "".join(f"{setting:<16}" for setting in runs)
        lines.append(f"{name:<18}{'our reading':<16}{head}".rstrip())
        for field, value in expected.items():
            cells = []
            for run in runs.values():
                record = comparable(run["documents"][name]["record"])
                read = record.get(field, LEFT_OUT)
                other = "other values" if field == "lines" else shown(read)
                cells.append("same" if read == value else other)
            row = "".join(f"{cell:<16}" for cell in cells)
            lines.append(f"  {field:<16}{shown(value):<16}{row}".rstrip())
        lines.append("")
    return lines[:-1]


def main() -> int:
    """Print the table."""
    try:
        runs = {setting: load_run(setting) for setting in SETTINGS}
    except FileNotFoundError:
        print("A kept run is missing in live/s11-invoice-schema/.")
        return 1
    print("\n".join(table(runs)))
    return 0


if __name__ == "__main__":
    sys.exit(main())

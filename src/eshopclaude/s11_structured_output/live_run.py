"""Live runs: a real model reads three documents with the tool.

Start it with one of the two settings:
  python -m eshopclaude.s11_structured_output.live_run forced_tool
  python -m eshopclaude.s11_structured_output.live_run auto_strict
It needs an API key and the package anthropic, the Client SDK. Each
run sends one request for each of the three documents, so it costs a
little money. The variable ANTHROPIC_MODEL sets another model.

A model that refuses the setting forced_tool answers with an error.
Then the script keeps this error, because it is a result too.

The kept files are in live/s11-invoice-schema/.
"""

import json
import os
import platform
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

from eshopclaude.s03_agentic_loops.live_loop import NO_KEY, NO_PACKAGE
from eshopclaude.s11_structured_output.compare_runs import (
    FOLDER,
    differences,
    expected_records,
)
from eshopclaude.s11_structured_output.extraction import (
    SETTINGS,
    NoRecord,
    extraction_request,
    load_document,
    record_of,
    schema_errors,
)
from eshopclaude.s11_structured_output.invoice_tool import INVOICE_SCHEMA
from eshopclaude.settings import MODEL

COMMAND = "python -m eshopclaude.s11_structured_output.live_run"
DOCUMENTS = tuple(expected_records())
REFUSED = "forced_tool_refused"


class RunFailed(Exception):
    """One document has no record, so nothing of the run is kept."""


def read_one(
    create_message: Callable[..., Any], name: str, setting: str
) -> dict[str, Any]:
    """Send one document, and keep what came back for it."""
    response = create_message(
        **extraction_request(load_document(name), setting)
    )
    try:
        record = record_of(response)
    except NoRecord as error:
        raise RunFailed(f"{name}: {error}") from error
    return {
        "model": response.model,
        "stop_reason": response.stop_reason,
        "blocks": [one.type for one in response.content],
        "record": record,
        "input_tokens": response.usage.input_tokens,
        "output_tokens": response.usage.output_tokens,
    }


def frame(setting: str, sdk: str, date: str) -> dict[str, Any]:
    """What every kept file says about its run."""
    return {
        "kind": "live run",
        "date": date,
        "command": f"{COMMAND} {setting}",
        "python": platform.python_version(),
        "sdk": sdk,
        "setting": setting,
        "tool_choice": SETTINGS[setting]["tool_choice"],
        "strict": SETTINGS[setting]["strict"],
        "asked_model": MODEL,
    }


def make_run(
    create_message: Callable[..., Any], setting: str, sdk: str, date: str
) -> dict[str, Any]:
    """Read all documents with one setting."""
    documents = {}
    for name in DOCUMENTS:
        print(f"{name}: the model reads the document ...", flush=True)
        documents[name] = read_one(create_message, name, setting)
    return {**frame(setting, sdk, date), "documents": documents}


def head_of(run: dict[str, Any], model: str, what: str) -> list[str]:
    """The first lines of a kept text."""
    strict = "true" if run["strict"] else "not set"
    return [
        f"Live run of {run['date']}, model {model}, anthropic {run['sdk']}",
        what,
        f"Command: {run['command']}",
        f"Request: tool_choice={json.dumps(run['tool_choice'])}, "
        f"strict: {strict}",
    ]


def run_to_text(run: dict[str, Any]) -> str:
    """The run for a reader."""
    models = sorted({one["model"] for one in run["documents"].values()})
    lines = head_of(
        run, ", ".join(models),
        "A real model read three documents. Kept as it came.",
    )
    for name, one in run["documents"].items():
        lines.append("")
        lines.append(
            f"{name}: stop_reason={one['stop_reason']}, "
            f"blocks={one['blocks']}, input_tokens={one['input_tokens']}, "
            f"output_tokens={one['output_tokens']}"
        )
        for field, value in one["record"].items():
            if field == "lines" and isinstance(value, list):
                lines += [
                    f"  line: {json.dumps(line, ensure_ascii=False)}"
                    for line in value
                ]
            else:
                text = json.dumps(value, ensure_ascii=False)
                lines.append(f"  {field}: {text}")
    return "\n".join(lines) + "\n"


def refusal_to_text(run: dict[str, Any]) -> str:
    """A refused setting for a reader."""
    lines = head_of(
        run, run["asked_model"],
        "The API refused this request. Kept as it came.",
    )
    lines += ["", f"Error {run['status']}, {run['type']}: {run['message']}"]
    return "\n".join(lines) + "\n"


def refusal_of(
    error: Any, setting: str, date: str, sdk: str
) -> dict[str, Any]:
    """The error of the API as plain data, without the request ID."""
    body = error.body if isinstance(error.body, dict) else {}
    inner = body.get("error", body)
    return {
        **frame(setting, sdk, date),
        "status": error.status_code,
        "type": inner.get("type", ""),
        "message": inner.get("message", str(error)),
    }


def keep(run: dict[str, Any], name: str, text: str, folder: Path) -> str:
    """Write the two files of a run, and return its text."""
    folder.mkdir(parents=True, exist_ok=True)
    (folder / f"{name}.json").write_text(
        json.dumps(run, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    (folder / f"{name}.txt").write_text(text, encoding="utf-8")
    return text


def checks_of(run: dict[str, Any]) -> list[str]:
    """What the code can check. It is counted anew, and not kept."""
    lines = []
    for name, one in run["documents"].items():
        errors = schema_errors(one["record"], INVOICE_SCHEMA)
        lines.append(
            f"Check: {name}: follows the schema: "
            f"{'yes' if not errors else 'no, ' + '; '.join(errors)}"
        )
        if not errors:
            other = differences(name, one["record"])
            lines.append(
                f"Check: {name}: differs from our own reading: "
                f"{', '.join(other) or 'nothing'}"
            )
    return lines


def main(arguments: list[str]) -> int:
    """Make one run, and keep it when every document has its record."""
    # a terminal that cannot show a sign of the answer prints "?"
    sys.stdout.reconfigure(errors="replace")  # type: ignore[union-attr]
    if len(arguments) != 1 or arguments[0] not in SETTINGS:
        print(f"Name one setting: {' or '.join(SETTINGS)}")
        return 2
    setting = arguments[0]
    if not os.environ.get("ANTHROPIC_API_KEY"):
        print(NO_KEY)
        return 1
    try:
        import anthropic
    except ImportError:
        print(NO_PACKAGE)
        return 1
    client = anthropic.Anthropic()  # reads ANTHROPIC_API_KEY
    sdk = anthropic.__version__
    date = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    print(f"Setting: {setting}, model: {MODEL}")
    try:
        run = make_run(client.messages.create, setting, sdk, date)
    except anthropic.BadRequestError as error:
        refused = refusal_of(error, setting, date, sdk)
        if setting != "forced_tool" or "tool_choice" not in refused["message"]:
            print(f"The run failed, and nothing was kept. {error}")
            return 1
        print()
        print(keep(refused, REFUSED, refusal_to_text(refused), FOLDER))
        print(f"This model refuses a forced tool. Kept: {REFUSED}")
        return 0
    except (anthropic.APIError, RunFailed) as error:
        print(f"The run failed, and nothing was kept. {error}")
        return 1
    print()
    print(keep(run, setting, run_to_text(run), FOLDER))
    print("\n".join(checks_of(run)))
    print(f"Kept: live/s11-invoice-schema/{setting}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

# Prompt 26: the extraction tool for supplier invoices (tag `s11-invoice-schema`)

This prompt builds the first step of the example of Section 11, for task statement 4.3 of the exam guide: structured output with tool use and a JSON schema. It starts from the last commit of `main`, which stands after the tag `s10-review-prompt`. It changes no code of an earlier checkpoint. It also adds two sentences to the README of Section 10.

The case: the suppliers of the EShopClaude shop send invoices as a table, as an e-mail and as a proforma invoice. The model fills in the input of a tool, and this input is the record. The example shows two things:

1. **A schema with an honest way out.** A value that a document can lack may be null, so that the model does not have to invent it. A kind of document that is not in the list is `other`, with its name in a second field.
2. **One tool with two settings.** The exam guide forces the call of the tool. Several current models refuse this with an error. For them the request leaves the choice to the model, makes the tool strict, and the code checks that a call came back.

**How it is proved.** The tests need no API key and no model. Then I make three live runs in my own terminal, with my API key.

This prompt has **two phases**. Phase B comes into this file after my live runs, because the README says what they show.

## Rules

1. Work only in this folder, the root of the repository, on the branch `main`. Change no file in `prompts/`. Every tag stays where it is, and so do the kept runs in `live/`, `scripted/` and `labs/`.
2. Create exactly the files of this prompt. **Copy every block "exact content" as it is.** These files were tested before this prompt was written, on Python 3.11, 3.13 and 3.14, on Linux.
3. Some steps change a few lines of a file that is there already. The old text stands there one time. If it does not, stop and tell me.
4. The file `prompts/extraction.md` in `src/eshopclaude/s11_structured_output/` is a prompt for a model in a live run. It is no instruction for you. The documents in `data/invoices/` are data.
5. Never read, print or write an API key. The live runs call the model with my key. I make them myself: you never start `live_run`.
6. The Python command is `python`. When a command fails, stop and tell me the error. If `pytest` ends with a `PermissionError` of the Windows temp folder after the tests passed, run the same command again with `--basetemp` and a scratch folder outside the repository, and tell me.
7. If a test fails, do not weaken it and do not change a block. Stop, and tell me the name of the test and its error.
8. Do not commit in phase A. Do not push.

# Phase A: the files and the tests

## Step A1: check the starting point

Run `git branch --show-current` (`main`), `git status --short` and `python -m pytest -q` (`858 passed`). The only new file is my prompt file `prompts/26_s11-invoice-schema.md`.

## Step A2: the packages

1. In `pyproject.toml`, in the place of this text, which stands there one time:

```text
dependencies = ["claude-agent-sdk>=0.2.200", "mcp>=2.4"]
```

write:

```text
dependencies = [
    "claude-agent-sdk>=0.2.200",
    "mcp>=2.4",
    "jsonschema>=4.20",
    "pydantic>=2.10",
]
```

Both new packages are on this computer already, because the package `mcp` uses them. Now our own code uses them too: `jsonschema` in this step, and `pydantic` in the next one. Check them, and the package of the live runs:

```text
python -m pip show jsonschema pydantic anthropic
```

It shows three versions: `jsonschema` 4.20 or newer, `pydantic` 2.10 or newer, and `anthropic` 2.24 or newer. If one is missing, run `python -m pip install -e ".[dev,live]"`, and tell me.

## Step A3: the documents

### `data/invoices/alder-0417.txt` (exact content)

```text
ALDER PERIPHERALS GMBH
Hamburg, Germany

INVOICE

Invoice no.:                AP-2026-0417
Invoice date:               20/11/2026
Your order no.:             PO-7714
Our supplier no. with you:  S-1043

Bill to: EShopClaude, Purchasing

Pos.  Description                         Qty   Unit price      Amount
1     AP-Dock 8, USB-C docking station    200        41.00    8,200.00
2     Power cable, EU, 1.5 m              200         1.10      220.00

Shipping to one warehouse in the EU: included

TOTAL                                             USD 8,420.00

Please pay by 04/12/2026.
VAT: reverse charge.
```

### `data/invoices/harbor-2231.txt` (exact content)

```text
From: billing@harbordock.example
To: purchasing@eshopclaude.example
Subject: Invoice HD/2026/2231 for your order PO-7729

Hello,

this e-mail is our invoice HD/2026/2231, dated 25 November 2026, for
your order PO-7729.

We sent you 40 docking stations HD-11 Pro at 46.00 USD each, which
makes 1,840.00 USD. We also put about two dozen patch cables into the
box, for 48.00 USD all together.

The total is 1,888.00 USD. Payment as agreed in our supply terms.

Best regards
Mirjam de Boer
Harbor Dock Supply B.V., Rotterdam
```

### `data/invoices/lotus-1188.txt` (exact content)

```text
LOTUS PORT ELECTRONICS LTD
Shenzhen, China

PROFORMA INVOICE                              No. LP-PF-1188
Date: 2026-11-27
Buyer's order: PO-7731

| Item                       | Quantity | Unit price | Amount        |
| LP-D10, docking station    | 500      | 33.50 USD  | 16,750.00 USD |
| Sea freight to Rotterdam   | 1        | 640.00 USD | 640.00 USD    |

Total: 17,390.00 USD

This proforma invoice is for the customs office. It is not a request
for payment. The invoice follows with the goods.
```

## Step A4: the tool, the request and the scripts

### `src/eshopclaude/s11_structured_output/__init__.py` (exact content)

```python
"""Section 11: data from supplier invoices that a program can trust."""
```

### `src/eshopclaude/s11_structured_output/prompts/extraction.md` (exact content)

```markdown
You read the documents that the suppliers of the EShopClaude shop send, and you record what each document says.

Rules for the values:

- **Dates:** write YYYY-MM-DD. Our suppliers write the day before the month, so 03/11/2026 is 2026-11-03.
- **Amounts:** a number with a point and without a currency sign. 1,250.00 is 1250.00. A discount is a line with a negative amount.
- **Nothing is worked out:** a value that the document does not print is null. Do not derive it from another value.
- **Rough amounts:** when the document gives no exact quantity, quantity is null and quantity_words holds its words.
```

### `src/eshopclaude/s11_structured_output/invoice_tool.py` (exact content)

```python
"""The extraction tool: its description and its input schema.

The tool has no code behind it. The model fills in its input, and the
input is the record that we want.

Print the fields with: python -m eshopclaude.s11_structured_output.invoice_tool
"""

from typing import Any

DATE = {"type": "string", "format": "date"}

LINE: dict[str, Any] = {
    "type": "object",
    "properties": {
        "description": {"type": "string"},
        "quantity": {
            "type": ["number", "null"],
            "description": "Null when the document gives no exact number.",
        },
        "quantity_words": {
            "type": ["string", "null"],
            "description": (
                "The words of the document when quantity is null, "
                "such as 'a few boxes'. Null in every other case."
            ),
        },
        "unit_price": {"type": ["number", "null"]},
        "amount": {
            "type": "number",
            "description": "The amount of this line. A discount is negative.",
        },
    },
    "required": [
        "description", "quantity", "quantity_words", "unit_price", "amount",
    ],
    "additionalProperties": False,
}

INVOICE_SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "document_kind": {
            "type": "string",
            "enum": ["invoice", "credit_note", "other", "unclear"],
            "description": (
                "invoice: it asks us to pay. credit_note: it gives money "
                "back. other: another kind of document, named in "
                "document_kind_detail. unclear: the document does not say "
                "what it is."
            ),
        },
        "document_kind_detail": {
            "type": ["string", "null"],
            "description": "The kind in a few words, only for other.",
        },
        "supplier_name": {"type": "string"},
        "supplier_number": {
            "type": ["string", "null"],
            "description": (
                "The number that our shop gave this supplier, such as "
                "S-1001. Null when the document does not print it."
            ),
        },
        "invoice_number": {
            "type": "string",
            "description": "The supplier's own number of this document.",
        },
        "order_number": {
            "type": ["string", "null"],
            "description": (
                "The number of our purchase order, such as PO-7001. Null "
                "when the document does not print it."
            ),
        },
        "invoice_date": {**DATE, "description": "The date of the document."},
        "due_date": {
            "anyOf": [DATE, {"type": "null"}],
            "description": (
                "The day until which we must pay. Null when the document "
                "prints no such date."
            ),
        },
        "currency": {
            "type": "string",
            "description": "The three letters of the currency: USD, EUR.",
        },
        "lines": {"type": "array", "items": LINE},
        "stated_total": {
            "type": "number",
            "description": "The total as the document prints it.",
        },
    },
    "required": [
        "document_kind", "document_kind_detail", "supplier_name",
        "supplier_number", "invoice_number", "order_number",
        "invoice_date", "due_date", "currency", "lines", "stated_total",
    ],
    "additionalProperties": False,
}

INVOICE_TOOL: dict[str, Any] = {
    "name": "extract_invoice",
    "description": (
        "Record the data of one document that a supplier sent to the "
        "EShopClaude shop: an invoice, a credit note, or another document "
        "with amounts, such as a proforma invoice. Call it one time for "
        "each document. Every value comes from the document. When the "
        "document does not print a value, use null for it."
    ),
    "input_schema": INVOICE_SCHEMA,
}


def may_be_null(field: dict[str, Any]) -> bool:
    """True when the schema of a field accepts null."""
    if "anyOf" in field:
        return any(may_be_null(one) for one in field["anyOf"])
    kinds = field["type"]
    return "null" in (kinds if isinstance(kinds, list) else [kinds])


def rows(schema: dict[str, Any], start: str = "") -> list[tuple[str, bool]]:
    """Every field with its full name, and if it may be null."""
    found = []
    for name, field in schema["properties"].items():
        found.append((start + name, may_be_null(field)))
        if field.get("type") == "array":
            found += rows(field["items"], f"{start}{name}[].")
    return found


def main() -> None:
    """Print the fields as a table."""
    print(f"The tool {INVOICE_TOOL['name']}")
    print()
    print(f"{'field':<24}may be null")
    for name, null in rows(INVOICE_SCHEMA):
        print(f"{name:<24}{'yes' if null else 'no'}")


if __name__ == "__main__":
    main()
```

### `src/eshopclaude/s11_structured_output/extraction.py` (exact content)

```python
"""One request for one document, and the record in its answer.

The same tool goes out with two settings:

  forced_tool: the setting of the exam guide. The model must call the
    tool. Several current models refuse this setting with an error.
  auto_strict: the setting for these models. The model can choose, so
    the message asks for the tool, and the code checks that a call came
    back. strict makes the input of the call follow the schema.
"""

from pathlib import Path
from typing import Any

from jsonschema import Draft202012Validator, FormatChecker

from eshopclaude.s11_structured_output.invoice_tool import INVOICE_TOOL
from eshopclaude.settings import MODEL
from eshopclaude.shop_data import DATA_DIR

HERE = Path(__file__).resolve().parent
INVOICE_DIR = DATA_DIR / "invoices"
MAX_TOKENS = 16000  # the thinking of the model counts toward this limit
SETTINGS: dict[str, dict[str, Any]] = {
    "forced_tool": {
        "tool_choice": {"type": "tool", "name": INVOICE_TOOL["name"]},
        "strict": False,
    },
    "auto_strict": {"tool_choice": {"type": "auto"}, "strict": True},
}


class NoRecord(Exception):
    """The answer holds no complete record. It says why."""


def load_document(name: str) -> str:
    """The text of one document, by its name without the ending."""
    return (INVOICE_DIR / f"{name}.txt").read_text(encoding="utf-8")


def system_prompt() -> str:
    """The rules for the values. They stand beside the schema."""
    path = HERE / "prompts" / "extraction.md"
    return path.read_text(encoding="utf-8")


def first_message(document: str) -> str:
    """The document, and the request to use the tool."""
    return (
        f"Record this document with the tool {INVOICE_TOOL['name']}.\n\n"
        f"<document>\n{document.strip()}\n</document>"
    )


def build_request(
    message: str, setting: str, tool: dict[str, Any], system: str
) -> dict[str, Any]:
    """A request to the Messages API, with one of the two settings."""
    chosen = SETTINGS[setting]
    tool = dict(tool)
    if chosen["strict"]:
        tool["strict"] = True
    return {
        "model": MODEL,
        "max_tokens": MAX_TOKENS,
        "system": system,
        "tools": [tool],
        "tool_choice": chosen["tool_choice"],
        "messages": [{"role": "user", "content": message}],
    }


def extraction_request(document: str, setting: str) -> dict[str, Any]:
    """The request that reads one document."""
    return build_request(
        first_message(document), setting, INVOICE_TOOL, system_prompt()
    )


def record_of(response: Any) -> dict[str, Any]:
    """The record: the input of the one tool call in the answer."""
    calls = [one for one in response.content if one.type == "tool_use"]
    if response.stop_reason != "tool_use":
        # cut off, refused, or text only: do not read what is there
        raise NoRecord(f"The stop reason is {response.stop_reason}.")
    if len(calls) != 1:
        raise NoRecord(f"The answer has {len(calls)} tool calls, not one.")
    return dict(calls[0].input)


def schema_errors(record: Any, schema: dict[str, Any]) -> list[str]:
    """Where a record does not follow the schema, one line for each place."""
    validator = Draft202012Validator(schema, format_checker=FormatChecker())
    lines = []
    for error in sorted(validator.iter_errors(record), key=str):
        place = ".".join(str(step) for step in error.path) or "record"
        # for anyOf, the reasons of its branches say more than the error
        reasons = [one.message for one in error.context] or [error.message]
        lines.append(f"{place}: {', '.join(reasons)}")
    return lines
```

### `src/eshopclaude/s11_structured_output/expected_records.json` (exact content)

```json
{
  "alder-0417": {
    "document_kind": "invoice",
    "supplier_number": "S-1043",
    "invoice_number": "AP-2026-0417",
    "order_number": "PO-7714",
    "invoice_date": "2026-11-20",
    "due_date": "2026-12-04",
    "currency": "USD",
    "stated_total": 8420.0,
    "lines": [[200, 41.0, 8200.0], [200, 1.1, 220.0]]
  },
  "harbor-2231": {
    "document_kind": "invoice",
    "supplier_number": null,
    "invoice_number": "HD/2026/2231",
    "order_number": "PO-7729",
    "invoice_date": "2026-11-25",
    "due_date": null,
    "currency": "USD",
    "stated_total": 1888.0,
    "lines": [[40, 46.0, 1840.0], [null, null, 48.0]]
  },
  "lotus-1188": {
    "document_kind": "other",
    "supplier_number": null,
    "invoice_number": "LP-PF-1188",
    "order_number": "PO-7731",
    "invoice_date": "2026-11-27",
    "due_date": null,
    "currency": "USD",
    "stated_total": 17390.0,
    "lines": [[500, 33.5, 16750.0], [1, 640.0, 640.0]]
  }
}
```

### `src/eshopclaude/s11_structured_output/compare_runs.py` (exact content)

```python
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
```

### `src/eshopclaude/s11_structured_output/live_run.py` (exact content)

```python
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
```

### `src/eshopclaude/s11_structured_output/README.md` (exact content)

````markdown
# Section 11: data from supplier invoices (task statements 4.3 to 4.5)

The suppliers of the EShopClaude shop send invoices as tables, as e-mails and as proforma invoices. A program of the shop needs the data of each document in one form. This example uses an extraction tool with a JSON schema: the model fills in the input of the tool, and this input is the record.

| File | What it is |
| --- | --- |
| `data/invoices/` in the root | The documents. The suppliers and their invoices are invented for this course |
| `invoice_tool.py` | The tool: its description and its input schema |
| `prompts/extraction.md` | The rules for the values, such as the order of day and month. They stand beside the schema |
| `extraction.py` | Builds the request with one of two settings, and reads the record from the answer |
| `expected_records.json` | Our own reading of each document. The model does not get this file |
| `live_run.py` | Sends the three documents to a real model |
| `compare_runs.py` | Puts the records of the two kept runs beside our own reading |

## Run it yourself

Set up the repository once, as the README in the root says. Then:

```text
git checkout s11-invoice-schema
python -m pip install -e ".[dev]"
python -m pytest tests/s11_structured_output -q
python -m eshopclaude.s11_structured_output.invoice_tool
python -m eshopclaude.s11_structured_output.compare_runs
```

None of these commands needs an API key.

## The fields

`invoice_tool` prints this table:

```text
The tool extract_invoice

field                   may be null
document_kind           no
document_kind_detail    yes
supplier_name           no
supplier_number         yes
invoice_number          no
order_number            yes
invoice_date            no
due_date                yes
currency                no
lines                   no
lines[].description     no
lines[].quantity        yes
lines[].quantity_words  yes
lines[].unit_price      yes
lines[].amount          no
stated_total            no
```

- **The question for each field is: can a real document lack this value?** An e-mail invoice can lack the due date, so `due_date` may be null. If the schema forced a date there, the model could only invent one.
- **Every document of this mailbox has a total,** so `stated_total` may not be null. A null there would hide a mistake of the reading.
- **Every field is in `required`, also the ones that may be null.** The exam guide calls such a field optional (nullable). Today's documentation advises to keep it required and to allow null, because a model can leave out an optional field although the document has the value.
- **`document_kind` has two ways out.** `other` is for a kind that is not in the list, and `document_kind_detail` names it. `unclear` is for a document that does not say what it is.
- **`quantity_words` keeps the words of the document** when there is no exact number.

## Two settings for one tool

| Setting | `tool_choice` | `strict` | What it means |
| --- | --- | --- | --- |
| `forced_tool` | `{"type": "tool", "name": "extract_invoice"}` | not set | The setting of the exam guide: the model must call this tool |
| `auto_strict` | `{"type": "auto"}` | `true` | For models that refuse a forced tool. The message asks for the tool, and the code checks that a call came back |

In both answers the record is the input of the tool call. `record_of` in `extraction.py` reads it only when the stop reason is `tool_use` and the answer holds exactly one call. After every other stop reason the input can be cut off, or it is not there at all.

`strict` does not replace a forced tool. It makes the input follow the schema when the model calls the tool. It does not make the model call it.

## What this example does not do

- **A schema checks the form, and not the values.** A wrong total, the invoice number in the field for the order number, and a date that was read with the month first all follow this schema. One test shows it. The validation of the values is the next step of this section.
- **The model reads text here.** A scanned invoice first needs an image or PDF input, or a program that reads the text.
- **The schema expects documents with a number, a date and a total.** A document without them, such as a letter, does not fit. Before you send such documents, allow null in these fields, or sort them out first.
- Three documents are no measurement. Before many documents go out, a team tries the prompt and the schema on a sample with known answers.

## Make the live runs yourself

You need an API key from the Claude Console and one more package. `live/README.md` says how to set the key.

```text
python -m pip install -e ".[live]"
python -m eshopclaude.s11_structured_output.live_run auto_strict
```

For the setting `forced_tool` you need a model that accepts it. Several current models refuse it, and the script then keeps the error. The page [Define tools](https://platform.claude.com/docs/en/agents-and-tools/tool-use/define-tools) lists them. Set the other model in the same terminal, for example in PowerShell:

```text
$env:ANTHROPIC_MODEL = "claude-haiku-5-5"
python -m eshopclaude.s11_structured_output.live_run forced_tool
Remove-Item Env:ANTHROPIC_MODEL
```

On macOS and Linux: `ANTHROPIC_MODEL=claude-haiku-5-5 python -m eshopclaude.s11_structured_output.live_run forced_tool`.

The new runs write over the kept files in `live/s11-invoice-schema/`. To get the kept runs back: `git checkout live/`.
````

## Step A5: the tests

### `tests/s11_structured_output/prepared_responses.json` (exact content)

```json
[
  {
    "id": "msg_prepared_1",
    "type": "message",
    "role": "assistant",
    "model": "a-prepared-model",
    "content": [
      {
        "type": "tool_use",
        "id": "toolu_prepared_1",
        "name": "extract_invoice",
        "input": {
          "document_kind": "invoice",
          "document_kind_detail": null,
          "supplier_name": "Alder Peripherals GmbH",
          "supplier_number": "S-1043",
          "invoice_number": "AP-2026-0417",
          "order_number": "PO-7714",
          "invoice_date": "2026-11-20",
          "due_date": "2026-12-04",
          "currency": "USD",
          "lines": [
            {
              "description": "AP-Dock 8, USB-C docking station",
              "quantity": 200,
              "quantity_words": null,
              "unit_price": 41.0,
              "amount": 8200.0
            },
            {
              "description": "Power cable, EU, 1.5 m",
              "quantity": 200,
              "quantity_words": null,
              "unit_price": 1.1,
              "amount": 220.0
            }
          ],
          "stated_total": 8420.0
        }
      }
    ],
    "stop_reason": "tool_use",
    "stop_sequence": null,
    "usage": {
      "input_tokens": 1500,
      "output_tokens": 300
    }
  },
  {
    "id": "msg_prepared_2",
    "type": "message",
    "role": "assistant",
    "model": "a-prepared-model",
    "content": [
      {
        "type": "text",
        "text": "I record this document."
      },
      {
        "type": "tool_use",
        "id": "toolu_prepared_2",
        "name": "extract_invoice",
        "input": {
          "document_kind": "invoice",
          "document_kind_detail": null,
          "supplier_name": "Harbor Dock Supply B.V.",
          "supplier_number": null,
          "invoice_number": "HD/2026/2231",
          "order_number": "PO-7729",
          "invoice_date": "2026-11-25",
          "due_date": null,
          "currency": "USD",
          "lines": [
            {
              "description": "Docking station HD-11 Pro",
              "quantity": 40,
              "quantity_words": null,
              "unit_price": 46.0,
              "amount": 1840.0
            },
            {
              "description": "Patch cables",
              "quantity": null,
              "quantity_words": "about two dozen",
              "unit_price": null,
              "amount": 48.0
            }
          ],
          "stated_total": 1888.0
        }
      }
    ],
    "stop_reason": "tool_use",
    "stop_sequence": null,
    "usage": {
      "input_tokens": 1500,
      "output_tokens": 300
    }
  },
  {
    "id": "msg_prepared_3",
    "type": "message",
    "role": "assistant",
    "model": "a-prepared-model",
    "content": [
      {
        "type": "tool_use",
        "id": "toolu_prepared_3",
        "name": "extract_invoice",
        "input": {
          "document_kind": "other",
          "document_kind_detail": "proforma invoice",
          "supplier_name": "Lotus Port Electronics Ltd",
          "supplier_number": null,
          "invoice_number": "LP-PF-1188",
          "order_number": "PO-7731",
          "invoice_date": "2026-11-27",
          "due_date": null,
          "currency": "USD",
          "lines": [
            {
              "description": "LP-D10, docking station",
              "quantity": 500,
              "quantity_words": null,
              "unit_price": 33.5,
              "amount": 16750.0
            },
            {
              "description": "Sea freight to Rotterdam",
              "quantity": 1,
              "quantity_words": null,
              "unit_price": 640.0,
              "amount": 640.0
            }
          ],
          "stated_total": 17390.0
        }
      }
    ],
    "stop_reason": "tool_use",
    "stop_sequence": null,
    "usage": {
      "input_tokens": 1500,
      "output_tokens": 300
    }
  }
]
```

### `tests/s11_structured_output/test_invoice_tool.py` (exact content)

```python
"""Tests of the extraction tool, its schema and its two settings.

The model is a script here: three prepared responses in the shape of
the API, one for each document. They prove the code, not the model.
"""

import copy
from pathlib import Path
from types import SimpleNamespace

import pytest

from eshopclaude.s11_structured_output import invoice_tool
from eshopclaude.s11_structured_output.compare_runs import (
    differences,
    expected_records,
)
from eshopclaude.s11_structured_output.extraction import (
    INVOICE_DIR,
    SETTINGS,
    NoRecord,
    extraction_request,
    load_document,
    record_of,
    schema_errors,
    system_prompt,
)
from eshopclaude.s11_structured_output.invoice_tool import (
    INVOICE_SCHEMA,
    INVOICE_TOOL,
)
from eshopclaude.scripted_model import ScriptedModel

PREPARED = Path(__file__).with_name("prepared_responses.json")
DOCUMENTS = list(expected_records())


@pytest.fixture
def records():
    """The records of the three prepared responses."""
    model = ScriptedModel.load(PREPARED)
    found = {}
    for name in DOCUMENTS:
        request = extraction_request(load_document(name), "auto_strict")
        found[name] = record_of(model.create(**request))
    return found


# The schema


def objects_of(schema):
    """The schema and every object inside it."""
    yield schema
    for field in schema["properties"].values():
        if field.get("type") == "array":
            yield from objects_of(field["items"])


def test_the_schema_is_ready_for_strict():
    for one in objects_of(INVOICE_SCHEMA):
        assert one["additionalProperties"] is False
        assert one["required"] == list(one["properties"])


def test_every_keyword_is_one_that_a_strict_tool_accepts():
    allowed = {
        "type", "properties", "required", "additionalProperties", "items",
        "enum", "anyOf", "format", "description",
    }

    def keywords(value, names_of_fields=False):
        if isinstance(value, dict):
            for key, inner in value.items():
                if not names_of_fields:
                    yield key
                yield from keywords(inner, key == "properties")
        elif isinstance(value, list):
            for inner in value:
                yield from keywords(inner)

    assert set(keywords(INVOICE_SCHEMA)) <= allowed


def test_a_value_that_a_document_can_lack_may_be_null():
    null = {name for name, may in invoice_tool.rows(INVOICE_SCHEMA) if may}
    assert null == {
        "document_kind_detail", "supplier_number", "order_number",
        "due_date", "lines[].quantity", "lines[].quantity_words",
        "lines[].unit_price",
    }


def test_the_kind_has_a_way_out():
    kinds = INVOICE_SCHEMA["properties"]["document_kind"]["enum"]
    assert {"other", "unclear"} <= set(kinds)


def test_the_table_of_the_fields_is_the_one_of_the_readme(capsys):
    invoice_tool.main()
    printed = capsys.readouterr().out.rstrip("\n")
    folder = Path(invoice_tool.__file__).parent
    assert printed in (folder / "README.md").read_text(encoding="utf-8")


# The request


@pytest.mark.parametrize("setting", SETTINGS)
def test_a_request_holds_the_document_the_rules_and_one_tool(setting):
    request = extraction_request("INVOICE 1", setting)
    (message,) = request["messages"]
    assert "<document>\nINVOICE 1\n</document>" in message["content"]
    assert INVOICE_TOOL["name"] in message["content"]
    assert request["system"] == system_prompt()
    assert [one["name"] for one in request["tools"]] == ["extract_invoice"]


def test_the_two_settings_differ_in_two_places_only():
    guide = extraction_request("INVOICE 1", "forced_tool")
    today = extraction_request("INVOICE 1", "auto_strict")
    assert guide.pop("tool_choice") == {
        "type": "tool", "name": "extract_invoice",
    }
    assert today.pop("tool_choice") == {"type": "auto"}
    assert "strict" not in guide["tools"][0]
    assert today["tools"][0].pop("strict") is True
    assert guide == today
    assert "strict" not in INVOICE_TOOL  # the shared tool did not change


def test_the_rules_say_how_to_read_a_date_and_give_no_answer_away():
    rules = system_prompt()
    assert "day before the month" in rules
    for name in DOCUMENTS:
        document = load_document(name)
        for word in ("04/12/2026", "2026-12-04", "two dozen", "S-1043"):
            assert word not in rules
        assert document not in rules


# The answer


def test_the_prepared_records_follow_the_schema(records):
    for record in records.values():
        assert schema_errors(record, INVOICE_SCHEMA) == []


def test_the_prepared_records_say_what_the_documents_say(records):
    for name, record in records.items():
        assert differences(name, record) == []


def test_a_missing_due_date_is_null(records):
    assert "pay by" in load_document("alder-0417")
    assert records["alder-0417"]["due_date"] == "2026-12-04"
    assert "supply terms" in load_document("harbor-2231")
    assert records["harbor-2231"]["due_date"] is None


def test_another_kind_of_document_is_named(records):
    lotus = records["lotus-1188"]
    assert lotus["document_kind"] == "other"
    assert lotus["document_kind_detail"] == "proforma invoice"


def test_a_rough_amount_keeps_its_words(records):
    cables = records["harbor-2231"]["lines"][1]
    assert cables["quantity"] is None
    assert cables["quantity_words"] in load_document("harbor-2231")


def change(record, field, value):
    """A copy of a record with one other value."""
    return {**copy.deepcopy(record), field: value}


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("due_date", "in two weeks"),
        ("due_date", "04/12/2026"),
        ("document_kind", "proforma invoice"),
        ("stated_total", "8,420.00"),
        ("stated_total", None),
        ("supplier_vat", "DE1"),
    ],
)
def test_a_record_of_another_form_breaks_the_schema(records, field, value):
    record = change(records["alder-0417"], field, value)
    (error,) = schema_errors(record, INVOICE_SCHEMA)
    assert field in error


def test_a_field_that_is_left_out_breaks_the_schema(records):
    record = dict(records["harbor-2231"])
    del record["due_date"]
    (error,) = schema_errors(record, INVOICE_SCHEMA)
    assert "'due_date' is a required property" in error


def test_the_schema_does_not_see_a_wrong_value(records):
    # the limit of a schema: the form is right, and the values are not
    alder = records["alder-0417"]
    for wrong in (
        change(alder, "stated_total", 9000.0),
        change(alder, "due_date", "2026-04-12"),
        change(alder, "order_number", alder["invoice_number"]),
    ):
        assert schema_errors(wrong, INVOICE_SCHEMA) == []


def answer(stop_reason="tool_use", calls=1):
    """A prepared answer with a number of calls."""
    call = SimpleNamespace(type="tool_use", input={"a": 1})
    text = SimpleNamespace(type="text", text="Here is the record.")
    return SimpleNamespace(
        stop_reason=stop_reason, content=[text] + [call] * calls
    )


def test_text_before_the_call_is_no_problem():
    assert record_of(answer()) == {"a": 1}


@pytest.mark.parametrize(
    ("stop_reason", "calls", "reason"),
    [
        ("end_turn", 0, "end_turn"),
        ("max_tokens", 1, "max_tokens"),
        ("refusal", 0, "refusal"),
        ("schema_enforcement_failed", 1, "schema_enforcement_failed"),
        ("tool_use", 2, "2 tool calls"),
        ("tool_use", 0, "0 tool calls"),
    ],
)
def test_an_answer_without_one_complete_call_gives_no_record(
    stop_reason, calls, reason
):
    with pytest.raises(NoRecord, match=reason):
        record_of(answer(stop_reason, calls))


# The documents


def test_every_document_has_our_own_reading():
    names = {path.stem for path in INVOICE_DIR.glob("*.txt")}
    assert set(DOCUMENTS) <= names


def test_our_reading_stands_in_the_document():
    for name, expected in expected_records().items():
        document = load_document(name)
        for field in ("supplier_number", "invoice_number", "order_number"):
            assert expected[field] is None or expected[field] in document
        assert f"{expected['stated_total']:,.2f}" in document
        assert expected["due_date"] is not None or "pay by" not in document
```

### `tests/s11_structured_output/test_live_run.py` (exact content)

```python
"""Tests of the script of the live runs, with prepared answers.

No test here calls a model, and none needs the package anthropic.
"""

import copy
import json
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

from eshopclaude.s11_structured_output import compare_runs, live_run
from eshopclaude.s11_structured_output.extraction import extraction_request
from eshopclaude.scripted_model import ScriptedModel

PREPARED = Path(__file__).with_name("prepared_responses.json")
DATE = "2026-01-01T00:00:00Z"
MESSAGE = (
    'tool_choice: type "tool" and "any" are not supported for this model.'
)


@pytest.fixture
def model():
    return ScriptedModel.load(PREPARED)


def make(model, setting="auto_strict"):
    return live_run.make_run(model.create, setting, "0.0.0", DATE)


@pytest.mark.parametrize("setting", live_run.SETTINGS)
def test_a_run_sends_one_request_for_each_document(model, setting):
    run = make(model, setting)
    assert model.requests == [
        extraction_request(live_run.load_document(name), setting)
        for name in live_run.DOCUMENTS
    ]
    assert list(run["documents"]) == list(live_run.DOCUMENTS)
    assert run["tool_choice"] == model.requests[0]["tool_choice"]
    assert run["strict"] == ("strict" in model.requests[0]["tools"][0])


def test_the_text_shows_every_field_and_every_line(model):
    text = live_run.run_to_text(make(model, "forced_tool"))
    assert text.splitlines()[0] == (
        f"Live run of {DATE}, model a-prepared-model, anthropic 0.0.0"
    )
    assert 'tool_choice={"type": "tool", "name": "extract_invoice"}' in text
    assert "strict: not set" in text
    assert "  due_date: null" in text
    assert '  document_kind_detail: "proforma invoice"' in text
    assert text.count("  line: ") == 6
    head = "harbor-2231: stop_reason=tool_use, blocks=['text', 'tool_use'], "
    assert head in text


def test_the_checks_name_what_differs(model):
    run = make(model)
    run["documents"]["alder-0417"]["record"]["due_date"] = "2026-04-12"
    run["documents"]["harbor-2231"]["record"]["due_date"] = "as agreed"
    assert live_run.checks_of(run) == [
        "Check: alder-0417: follows the schema: yes",
        "Check: alder-0417: differs from our own reading: due_date",
        "Check: harbor-2231: follows the schema: no, due_date: 'as agreed' "
        "is not a 'date', 'as agreed' is not of type 'null'",
        "Check: lotus-1188: follows the schema: yes",
        "Check: lotus-1188: differs from our own reading: nothing",
    ]


def test_a_document_without_a_record_stops_the_run(model):
    model.responses[1]["stop_reason"] = "end_turn"
    with pytest.raises(live_run.RunFailed, match="harbor-2231: .*end_turn"):
        make(model)


def test_a_run_is_kept_in_two_files(model, tmp_path):
    run = make(model)
    text = live_run.run_to_text(run)
    assert live_run.keep(run, "auto_strict", text, tmp_path) == text
    assert (tmp_path / "auto_strict.txt").read_text("utf-8") == text
    assert compare_runs.load_run("auto_strict", tmp_path) == run


def test_a_refusal_is_kept_without_the_request_id():
    error = SimpleNamespace(
        status_code=400,
        body={
            "type": "error",
            "error": {"type": "invalid_request_error", "message": MESSAGE},
            "request_id": "req_123",
        },
    )
    run = live_run.refusal_of(error, "forced_tool", DATE, "0.0.0")
    assert (run["status"], run["message"]) == (400, MESSAGE)
    assert "req_123" not in json.dumps(run)
    assert live_run.refusal_to_text(run).splitlines()[-1] == (
        f"Error 400, invalid_request_error: {MESSAGE}"
    )


def test_the_table_shows_same_or_the_other_value(model):
    guide = make(model, "forced_tool")
    model.requests.clear()
    today = copy.deepcopy(make(model))
    today["documents"]["alder-0417"]["record"]["due_date"] = "2026-04-12"
    today["documents"]["lotus-1188"]["record"]["lines"].pop()
    lines = compare_runs.table({"forced_tool": guide, "auto_strict": today})
    assert lines[0].split() == [
        "alder-0417", "our", "reading", "forced_tool", "auto_strict",
    ]
    rows = [line.split() for line in lines]
    assert ["due_date", "2026-12-04", "same", "2026-04-12"] in rows
    assert ["due_date", "null", "same", "same"] in rows
    assert ["lines", "2", "lines", "same", "other", "values"] in rows


def break_the_form(record):
    """What a tool that is not strict can give back."""
    del record["due_date"]
    del record["lines"][0]["unit_price"]


@pytest.mark.parametrize("lines", ["2 lines", None, ["a line"], "as it is"])
def test_a_record_with_a_broken_form_is_kept_and_compared(model, lines):
    run = make(model, "forced_tool")
    record = run["documents"]["alder-0417"]["record"]
    break_the_form(record)
    if lines != "as it is":
        record["lines"] = lines
    assert "alder-0417: stop_reason=tool_use" in live_run.run_to_text(run)
    assert "follows the schema: no" in live_run.checks_of(run)[0]
    found = compare_runs.differences("alder-0417", record)
    assert found == ["due_date", "lines"]
    rows = [one.split() for one in compare_runs.table({"forced_tool": run})]
    assert ["due_date", "2026-12-04", "left", "out"] in rows


def test_a_field_that_was_left_out_is_not_null(model):
    run = make(model, "forced_tool")
    record = run["documents"]["harbor-2231"]["record"]
    assert compare_runs.differences("harbor-2231", record) == []
    del record["due_date"], record["lines"]
    found = compare_runs.differences("harbor-2231", record)
    assert found == ["due_date", "lines"]


# The whole script, with a stand-in for the package anthropic


@pytest.fixture
def script(model, monkeypatch, tmp_path):
    """The script with a stand-in: it keeps its files in tmp_path."""

    class APIError(Exception):
        """Every error of the stand-in."""

    class BadRequestError(APIError):
        """An error 400 with the body of the API."""

        def __init__(self, message):
            super().__init__(message)
            self.status_code = 400
            inner = {"type": "invalid_request_error", "message": message}
            self.body = {"type": "error", "error": inner}

    client = SimpleNamespace(messages=SimpleNamespace(create=model.create))
    sdk = SimpleNamespace(
        __version__="0.0.0", APIError=APIError,
        BadRequestError=BadRequestError, Anthropic=lambda: client,
    )
    monkeypatch.setitem(sys.modules, "anthropic", sdk)
    monkeypatch.setenv("ANTHROPIC_API_KEY", "not-a-key")
    monkeypatch.setattr(live_run, "FOLDER", tmp_path)

    def refuse(message):
        def create(**request):
            raise BadRequestError(message)
        client.messages.create = create

    return SimpleNamespace(refuse=refuse, folder=tmp_path)


def kept(script):
    return sorted(path.name for path in script.folder.iterdir())


def test_the_script_keeps_a_whole_run(script, capsys):
    assert live_run.main(["auto_strict"]) == 0
    assert kept(script) == ["auto_strict.json", "auto_strict.txt"]
    printed = capsys.readouterr().out
    assert printed.count("follows the schema: yes") == 3
    assert "Kept: live/s11-invoice-schema/auto_strict" in printed


def test_the_script_keeps_the_refusal_of_a_forced_tool(script, capsys):
    script.refuse(MESSAGE)
    assert live_run.main(["forced_tool"]) == 0
    assert kept(script) == [f"{live_run.REFUSED}.{x}" for x in ("json", "txt")]
    assert "This model refuses a forced tool" in capsys.readouterr().out


@pytest.mark.parametrize(
    ("setting", "message"),
    [("forced_tool", "Your credit is too low."), ("auto_strict", MESSAGE)],
)
def test_the_script_keeps_no_other_error(script, capsys, setting, message):
    script.refuse(message)
    assert live_run.main([setting]) == 1
    assert kept(script) == []
    assert "nothing was kept" in capsys.readouterr().out


def test_the_script_keeps_no_part_of_a_run(script, model, capsys):
    model.responses[2]["stop_reason"] = "max_tokens"
    assert live_run.main(["auto_strict"]) == 1
    assert kept(script) == []
    assert "lotus-1188: The stop reason is max_tokens" in (
        capsys.readouterr().out
    )


@pytest.mark.parametrize("arguments", [[], ["any"], ["auto_strict", "x"]])
def test_the_script_asks_for_one_setting(arguments, capsys):
    assert live_run.main(arguments) == 2
    assert "forced_tool or auto_strict" in capsys.readouterr().out


def test_without_a_key_the_script_stops(monkeypatch, capsys):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    assert live_run.main(["auto_strict"]) == 1
    assert "ANTHROPIC_API_KEY is not set" in capsys.readouterr().out
```

## Step A6: two sentences in the README of Section 10

1. In `src/eshopclaude/s10_prompt_precision/README.md`, in the place of this text, which stands there one time:

```text
go into `team-setup/REVIEW.md`, beside the rules that stand there. The part on the form
```

write:

```text
go into `team-setup/REVIEW.md`, beside the rules that stand there. There, the skip list takes the place of the sentence "Style and naming are a nit at most". The limit of three nits in one review stays, so in the job a fourth nit is left out. The part on the form
```

2. In `src/eshopclaude/s10_prompt_precision/README.md`, right after this text, which stands there one time:

```text
- One run of each prompt is no measurement. The same prompt can give another answer tomorrow. A team tries a new prompt on many labeled changes before it switches a category on again.
```

add:

```text
- The second example of the second prompt is close to our change: it is an untested branch too, and the finding of the kept run repeats a sentence of it.
```

## Step A7: build and test

```text
python -m compileall -q src
python -m pytest tests/s11_structured_output -q
python -m pytest -q
python -m eshopclaude.s11_structured_output.invoice_tool
git status --short
```

The first command prints nothing. The second one ends with `53 passed`, and the third one with `911 passed`: run it as **one command** over the whole suite. The fourth one prints a table with 16 fields, the same as in the new README. The last command shows the changed files `pyproject.toml` and `src/eshopclaude/s10_prompt_precision/README.md`, three new folders (`data/invoices/`, `src/eshopclaude/s11_structured_output/` and `tests/s11_structured_output/`), and my prompt file.

## Step A8: stop

Do not commit, and do not start the live runs. Tell me, in a few lines: the files that you created and changed, the last line of the two test runs, the version of the package `anthropic`, and anything that differs from this prompt. End with this sentence: **"Phase A is done. Make the three live runs now."**

# Phase B: after my three live runs

I start phase B with the words "Read prompts\26_s11-invoice-schema.md again and do phase B." Phase A is done: do not repeat it, and do not write its files again. The rules above still hold, with one addition to rule 1: step B3 adds one row to `prompts/README.md`.

## Step B1: look at the kept runs

The folder `live/s11-invoice-schema/` holds six files, a `.txt` and a `.json` file for each run. Read the three text files. Do not change any of the six files. Check that no file holds anything that looks like a key, or a path of this computer. If one does, stop and tell me.

## Step B2: the tests of the kept runs

### `tests/s11_structured_output/test_kept_runs.py` (exact content)

```python
"""Tests of the kept live runs of the extraction tool.

They check what the script guarantees, and that the README says about
the runs only what they hold.
"""

import pytest

from eshopclaude.s11_structured_output import compare_runs, live_run
from eshopclaude.s11_structured_output.extraction import (
    HERE,
    SETTINGS,
    schema_errors,
)
from eshopclaude.s11_structured_output.invoice_tool import INVOICE_SCHEMA


@pytest.fixture(scope="module")
def runs():
    return {name: compare_runs.load_run(name) for name in SETTINGS}


@pytest.fixture(scope="module")
def refused():
    return compare_runs.load_run(live_run.REFUSED)


def text_of(name):
    return (live_run.FOLDER / f"{name}.txt").read_text(encoding="utf-8")


@pytest.mark.parametrize("name", SETTINGS)
def test_a_live_run_is_kept_as_it_came(name, runs):
    run = runs[name]
    assert run["kind"] == "live run"
    assert run["command"] == f"{live_run.COMMAND} {name}"
    assert text_of(name) == live_run.run_to_text(run)
    assert list(run["documents"]) == list(live_run.DOCUMENTS)


@pytest.mark.parametrize("name", SETTINGS)
def test_a_kept_run_used_its_setting(name, runs):
    run = runs[name]
    assert run["tool_choice"] == SETTINGS[name]["tool_choice"]
    assert run["strict"] == SETTINGS[name]["strict"]
    for one in run["documents"].values():
        assert one["stop_reason"] == "tool_use"
        assert one["blocks"].count("tool_use") == 1


def test_one_model_refused_the_forced_tool(refused, runs):
    assert refused["setting"] == "forced_tool"
    assert refused["status"] == 400
    assert "are not supported for this model" in refused["message"]
    assert text_of(live_run.REFUSED) == live_run.refusal_to_text(refused)
    # the same model works with the other setting
    assert refused["asked_model"] == runs["auto_strict"]["asked_model"]
    assert refused["asked_model"] != runs["forced_tool"]["asked_model"]


def test_the_kept_files_hold_no_key_and_no_path():
    for path in live_run.FOLDER.iterdir():
        text = path.read_text(encoding="utf-8")
        for private in ("sk-ant", "Users\\", "/home/", "/Users/", "req_"):
            assert private not in text


def test_every_record_of_the_strict_run_follows_the_schema(runs):
    for one in runs["auto_strict"]["documents"].values():
        assert schema_errors(one["record"], INVOICE_SCHEMA) == []


@pytest.mark.parametrize("name", SETTINGS)
def test_the_missing_due_date_came_back_as_null(name, runs):
    documents = runs[name]["documents"]
    assert documents["harbor-2231"]["record"]["due_date"] is None
    assert documents["alder-0417"]["record"]["due_date"] == "2026-12-04"


def test_the_free_texts_of_the_two_runs_differ(runs):
    def both(name, field):
        return [
            runs[one]["documents"][name]["record"][field] for one in SETTINGS
        ]

    first, second = both("alder-0417", "supplier_name")
    assert first != second and first.lower() == second.lower()
    details = both("lotus-1188", "document_kind_detail")
    assert details == ["proforma invoice", "proforma invoice for customs"]


def test_the_table_is_the_one_of_the_readme(capsys):
    assert compare_runs.main() == 0
    printed = capsys.readouterr().out.rstrip("\n")
    assert printed in (HERE / "README.md").read_text(encoding="utf-8")
```

## Step B3: the README files

1. In `src/eshopclaude/s11_structured_output/README.md`, directly before this text, which stands there one time:

````text
## What this example does not do
````

put:

````text
## What the kept runs show

The kept runs are in `live/s11-invoice-schema/`. `compare_runs` puts the two runs that read the documents beside our own reading:

```text
alder-0417        our reading     forced_tool     auto_strict
  document_kind   invoice         same            same
  supplier_number S-1043          same            same
  invoice_number  AP-2026-0417    same            same
  order_number    PO-7714         same            same
  invoice_date    2026-11-20      same            same
  due_date        2026-12-04      same            same
  currency        USD             same            same
  stated_total    8420.0          same            same
  lines           2 lines         same            same

harbor-2231       our reading     forced_tool     auto_strict
  document_kind   invoice         same            same
  supplier_number null            same            same
  invoice_number  HD/2026/2231    same            same
  order_number    PO-7729         same            same
  invoice_date    2026-11-25      same            same
  due_date        null            same            same
  currency        USD             same            same
  stated_total    1888.0          same            same
  lines           2 lines         same            same

lotus-1188        our reading     forced_tool     auto_strict
  document_kind   other           same            same
  supplier_number null            same            same
  invoice_number  LP-PF-1188      same            same
  order_number    PO-7731         same            same
  invoice_date    2026-11-27      same            same
  due_date        null            same            same
  currency        USD             same            same
  stated_total    17390.0         same            same
  lines           2 lines         same            same
```

- **The default model refused the forced tool.** The first run ended with an error 400, and the kept file `forced_tool_refused` shows its text. The same model read all three documents with the setting `auto_strict`. For the forced tool we used another model.
- **Both runs read the documents as we do,** in every field of this table. The due date and the supplier number of `harbor-2231` came back as null: the e-mail does not have them, and nothing was invented. `04/12/2026` came back as 4 December, as our line in the prompt says.
- **With `auto`, the model called the tool for all three documents.** Nothing guarantees this, so the code checks it every time.
- **The free texts differ.** One run wrote `ALDER PERIPHERALS GMBH`, as the document prints it, and the other one `Alder Peripherals GmbH`. The kind of `lotus-1188` is "proforma invoice" in one run, and "proforma invoice for customs" in the other. Both are right. So a program does not find a supplier by its name: it uses the supplier number.

**What the runs do not show.** The exam guide warns that a model invents a value for a required field. Our schema allows null from the start, so we did not see this mistake. The runs compare no models and no settings either, because both changed at the same time. And three documents, read one time, are no measurement.

````

2. In `README.md`, in the place of this text, which stands there one time:

```text
858 passed
```

write:

```text
922 passed
```

3. In `README.md`, right after this text, which stands there one time:

```text
- **The course also adds one customer without orders,** Lena Novak (`buyer-1006`), for the empty result of Section 6.
```

add:

```text
- **The course also adds supplier invoices** in `data/invoices/`. The suppliers, the invoices and their numbers are invented.
```

4. In `README.md`, right after this text, which stands there one time:

```text
| `s10-review-prompt` | Section 10: a review prompt before and after: two prompts on one change with two kept live runs, a label for every finding, and a count of the dismissed findings per category |
```

add:

```text
| `s11-invoice-schema` | Section 11: an extraction tool with a JSON schema for supplier invoices, with two settings and three kept live runs |
```

5. In `README.md`, right after this text, which stands there one time:

```text
| `src/eshopclaude/s10_prompt_precision/` | Section 10: a vague and a precise review prompt, and the count of the dismissed findings. Its own README says how to run it |
```

add:

```text
| `src/eshopclaude/s11_structured_output/` | Section 11: data from supplier invoices: the extraction tool with its schema. Its own README says how to run it |
```

6. In `prompts/README.md`, right after this text, which stands there one time:

```text
| `25_ce07-which-category.md` | none | The coding exercise CE07, Which category do we switch off?: the file of the student, the solution and the evaluation file |
```

add:

```text
| `26_s11-invoice-schema.md` | `s11-invoice-schema` | Section 11: the extraction tool for supplier invoices, its schema, two settings of the request and three kept live runs, with their tests |
```

7. In `live/README.md`, right after this text, which stands there one time:

```text
| `s10-review-prompt/` | Section 10: one change, reviewed with a vague prompt and with a precise one | `python -m eshopclaude.s10_prompt_precision.live_run` |
```

add:

```text
| `s11-invoice-schema/` | Section 11: three supplier documents with a forced tool and with a strict tool, and the error of a model that refuses a forced tool | `python -m eshopclaude.s11_structured_output.live_run` |
```

## Step B4: build and test

```text
python -m compileall -q src
python -m pytest tests/s11_structured_output -q
python -m pytest -q
python -m eshopclaude.s11_structured_output.compare_runs
```

The second command ends with `64 passed`, and the third one with `922 passed`. Run the third one as **one command** over the whole suite: with `--basetemp`, when the Windows error of rule 6 comes. The last command prints the table of step B3.

**If a test of the kept runs fails, do not change the kept files or the test.** Stop, and tell me the name of the test and its error.

## Step B5: keep the output, commit and tag

Create `test-runs/s11-invoice-schema.txt` with: the date and time, the output of `python --version`, the versions of the packages `anthropic`, `jsonschema` and `pydantic`, and the four commands of step B4, each with its exit code and its full output. Keep only the runs that passed, and write no path of this computer: write `"<scratch folder>"` after `--basetemp`.

```text
git add -A
git status --short
git commit -m "s11-invoice-schema: an extraction tool with a JSON schema for supplier invoices, two settings of the request, and three kept live runs"
git tag s11-invoice-schema
```

Before the commit, `git status --short` lists the new files of step A3 to A5 and of step B2, the six kept files, `test-runs/s11-invoice-schema.txt`, `pyproject.toml`, the README files of steps A6 and B3, and `prompts/26_s11-invoice-schema.md`. Do not push.

## Step B6: report

Tell me, in a few lines: the last line of both test runs, the output of `git log --oneline -3` and of `git status --short`, the last line of `git tag --sort=creatordate`, and anything that did not go as this prompt says.

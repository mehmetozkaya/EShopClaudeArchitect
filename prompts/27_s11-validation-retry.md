# Prompt 27: the validation and the retry loop (tag `s11-validation-retry`)

This prompt builds the second step of the example of Section 11, for task statement 4.4 of the exam guide: validation, retry, and feedback loops. It starts from the tag `s11-invoice-schema`, and it changes no code of that tag.

The case: a record can follow its schema and still be wrong. The example shows three things:

1. **The validation finds wrong values:** a total that the lines do not add up to, a day of payment before the date of the invoice, a number in the wrong field.
2. **A retry gets what it needs:** the document, the failed record, and the exact errors.
3. **A retry has a limit.** A value that the document does not hold goes to a person, and no request asks the model for it again. An answer without a record gets the same request once more, inside the same limit.

**How it is proved.** The tests need no API key and no model: the model is a script here, with prepared answers. No live run belongs to this step.

## Rules

1. Work only in this folder, the root of the repository, on the branch `main`. Change no file in `prompts/`, but the one row that this prompt names. Every tag stays where it is, and so do the kept runs in `live/`, `scripted/` and `labs/`.
2. Create exactly the files of this prompt. **Copy every block "exact content" as it is.** These files were tested before this prompt was written, on Python 3.11, 3.13 and 3.14, on Linux.
3. Some steps change a few lines of a file that is there already. The old text stands there one time. If it does not, stop and tell me.
4. The Python command is `python`. When a command fails, stop and tell me the error. If `pytest` ends with a `PermissionError` of the Windows temp folder after the tests passed, run the same command again with `--basetemp` and a scratch folder outside the repository, and tell me.
5. If a test fails, do not weaken it and do not change a block. Stop, and tell me the name of the test and its error.
6. Do not push.

## Step 1: check the starting point

Run `git branch --show-current` (`main`), `git status --short`, `git describe --tags` (`s11-invoice-schema`) and `python -m pytest -q` (`922 passed`). The only new file is my prompt file `prompts/27_s11-validation-retry.md`.

## Step 2: the documents

### `data/invoices/harbor-2260.txt` (exact content)

```text
HARBOR DOCK SUPPLY B.V.
Rotterdam, Netherlands

INVOICE HD/2026/2260

Date: 2 December 2026
Your order: PO-7740
Supplier number at your company: S-1050

HD-11 Pro, USB-C docking station
60 units at 46.00 USD                                  2,760.00
Discount of 5 percent (order of 50 units or more)       -138.00

Total USD                                              2,622.00

Due date: 16 December 2026
```

### `data/invoices/lotus-1203.txt` (exact content)

```text
LOTUS PORT ELECTRONICS LTD
Shenzhen, China

COMMERCIAL INVOICE                            No. LP-CI-1203
Date: 2026-12-08
Buyer's order: PO-7731
Supplier no. at the buyer: S-1061

| Item                       | Quantity | Unit price | Amount        |
| LP-D10, docking station    | 500      | 33.50 USD  | 16,750.00 USD |
| Sea freight to Rotterdam   | 1        | 640.00 USD | 640.00 USD    |

Total: 17,930.00 USD

Payment due: 2027-01-07
```

## Step 3: the validation and the loop

### `src/eshopclaude/s11_structured_output/prompts/checks.md` (exact content)

```markdown

Rules for the checks:

- **calculated_total** is the only value that you work out: add up the amounts of all lines.
- **stated_total** stays as the document prints it, also when it does not fit.
- **conflict_detected** is true only when the document itself is wrong. Read the document a second time before you say so. conflict_note then says what does not fit.
```

### `src/eshopclaude/s11_structured_output/checked_tool.py` (exact content)

```python
"""The same tool with three more fields, so that a record checks itself.

calculated_total and conflict_detected are names of the exam guide.
stated_total stands in the first tool already.
"""

from typing import Any

from eshopclaude.s11_structured_output.extraction import (
    HERE,
    build_request,
    system_prompt,
)
from eshopclaude.s11_structured_output.invoice_tool import (
    INVOICE_SCHEMA,
    INVOICE_TOOL,
)

CHECK_FIELDS: dict[str, Any] = {
    "calculated_total": {
        "type": "number",
        "description": "Your own sum of the amounts of all lines.",
    },
    "conflict_detected": {
        "type": "boolean",
        "description": (
            "True when the document contradicts itself, for example when "
            "its lines do not add up to the total that it prints."
        ),
    },
    "conflict_note": {
        "type": ["string", "null"],
        "description": "What does not fit, in one sentence.",
    },
}

CHECKED_SCHEMA: dict[str, Any] = {
    **INVOICE_SCHEMA,
    "properties": {**INVOICE_SCHEMA["properties"], **CHECK_FIELDS},
    "required": [*INVOICE_SCHEMA["required"], *CHECK_FIELDS],
}
CHECKED_TOOL: dict[str, Any] = {**INVOICE_TOOL, "input_schema": CHECKED_SCHEMA}


def check_rules() -> str:
    """The rules for the three fields. They follow the first rules."""
    path = HERE / "prompts" / "checks.md"
    return path.read_text(encoding="utf-8")


def checked_request(message: str, setting: str) -> dict[str, Any]:
    """A request with the three more fields and their rules."""
    system = system_prompt() + check_rules()
    return build_request(message, setting, CHECKED_TOOL, system)
```

### `src/eshopclaude/s11_structured_output/invoice_model.py` (exact content)

```python
"""What a schema cannot check: the values of a record, with Pydantic.

Each check belongs to one field, so each error names its field. Pydantic
collects all errors of a record, and does not stop at the first one.
"""

import re
from datetime import date
from decimal import ROUND_HALF_UP, Decimal
from typing import Any, Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    ValidationError,
    ValidationInfo,
    field_validator,
)


HALF_A_CENT = Decimal("0.005")


def money(value: Decimal) -> Decimal:
    """An amount with two places, so that 41 and 41.0 are the same."""
    return value.quantize(Decimal("0.01"), ROUND_HALF_UP)


class InvoiceLine(BaseModel):
    """One line of a document."""

    model_config = ConfigDict(extra="forbid")

    description: str
    quantity: Decimal | None
    quantity_words: str | None
    unit_price: Decimal | None
    amount: Decimal

    @field_validator("amount")
    @classmethod
    def fits_quantity_and_price(
        cls, amount: Decimal, info: ValidationInfo
    ) -> Decimal:
        """Quantity times price is the amount, rounded up or down."""
        quantity = info.data.get("quantity")
        price = info.data.get("unit_price")
        if quantity is None or price is None:
            return amount
        if abs(quantity * price - amount) > HALF_A_CENT:
            raise ValueError(
                f"{quantity} x {price} is {money(quantity * price)}, "
                f"and the amount is {money(amount)}"
            )
        return amount


class Invoice(BaseModel):
    """One record. A check can use the fields that stand above it."""

    model_config = ConfigDict(extra="forbid")

    document_kind: Literal["invoice", "credit_note", "other", "unclear"]
    document_kind_detail: str | None
    supplier_name: str
    supplier_number: str | None
    invoice_number: str
    order_number: str | None
    invoice_date: date
    due_date: date | None
    currency: str
    lines: list[InvoiceLine]
    conflict_detected: bool
    conflict_note: str | None
    calculated_total: Decimal
    stated_total: Decimal

    @field_validator("supplier_number", "order_number")
    @classmethod
    def is_a_number_of_our_shop(
        cls, value: str | None, info: ValidationInfo
    ) -> str | None:
        """A number of the supplier in the wrong field is found here."""
        start = {"supplier_number": "S-", "order_number": "PO-"}
        form = start[info.field_name]
        if value is not None and not re.fullmatch(form + r"\d{4}", value):
            raise ValueError(
                f"{value} is not a number of our shop: ours are "
                f"{form} and four digits"
            )
        return value

    @field_validator("due_date")
    @classmethod
    def is_not_before_the_invoice(
        cls, due: date | None, info: ValidationInfo
    ) -> date | None:
        """Nobody has to pay before the invoice is written."""
        written = info.data.get("invoice_date")
        if due and written and due < written:
            raise ValueError(f"{due} is before the invoice_date {written}")
        return due

    @field_validator("calculated_total")
    @classmethod
    def is_the_sum_of_the_lines(
        cls, total: Decimal, info: ValidationInfo
    ) -> Decimal:
        """A program adds up better than a model, so it adds up again."""
        lines = info.data.get("lines")
        if lines is not None and money(total) != sum_of(lines):
            raise ValueError(
                f"the lines add up to {sum_of(lines)}, "
                f"and calculated_total is {money(total)}"
            )
        return total

    @field_validator("stated_total")
    @classmethod
    def fits_the_lines(cls, total: Decimal, info: ValidationInfo) -> Decimal:
        """The printed total fits the lines, or the record says why not."""
        lines = info.data.get("lines")
        if lines is None or info.data.get("conflict_detected"):
            return total
        if money(total) != sum_of(lines):
            raise ValueError(
                f"the lines add up to {sum_of(lines)}, "
                f"and stated_total is {money(total)}"
            )
        return total


def sum_of(lines: list[InvoiceLine]) -> Decimal:
    """The sum of the amounts of all lines."""
    return money(sum((line.amount for line in lines), Decimal("0")))


def validation_errors(record: dict[str, Any]) -> list[str]:
    """Every error of a record as one line: the field, and what is wrong."""
    try:
        Invoice.model_validate(record)
    except ValidationError as error:
        return [
            f"{'.'.join(str(step) for step in one['loc'])}: "
            f"{one['msg'].removeprefix('Value error, ')}"
            for one in error.errors()
        ]
    return []
```

### `src/eshopclaude/s11_structured_output/retry_loop.py` (exact content)

```python
"""Read, validate, and try again only when a retry can help.

An error in the reading goes back to the model with its exact message.
A value that the document does not hold goes to a person: no retry can
find it there.
"""

import json
from dataclasses import dataclass, field
from typing import Any, Callable

from eshopclaude.s11_structured_output.checked_tool import checked_request
from eshopclaude.s11_structured_output.extraction import (
    NoRecord,
    first_message,
    load_document,
    record_of,
)
from eshopclaude.s11_structured_output.invoice_model import validation_errors

MAX_RETRIES = 2
KINDS_WE_BOOK = ("invoice", "credit_note")
NEEDED = ("supplier_number",)  # accounting cannot book without it
# No tool call, two calls, or a form that was not kept: the same request
# can succeed the next time. A record that was cut off would be cut off
# again, and a refusal stays a refusal.
WORTH_A_RETRY = ("end_turn", "tool_use", "schema_enforcement_failed")


@dataclass
class Attempt:
    """One answer of the model: its record, or None, and the errors."""

    record: dict[str, Any] | None
    errors: list[str]


@dataclass
class Outcome:
    """Where a document goes: "accepted" or "person", and why."""

    goes_to: str
    reason: str
    attempts: list[Attempt] = field(default_factory=list)

    @property
    def retries(self) -> int:
        """How often the document went back to the model."""
        return max(len(self.attempts) - 1, 0)

    @property
    def solved(self) -> list[str]:
        """The fields that were wrong before, and are right in the end."""
        if not self.attempts or self.attempts[-1].record is None:
            return []
        left = fields_of(self.attempts[-1])
        found = [f for one in self.attempts[:-1] for f in fields_of(one)]
        return [one for one in dict.fromkeys(found) if one not in left]


def fields_of(attempt: Attempt) -> list[str]:
    """The field that each error names, without its values."""
    return [one.split(":")[0] for one in attempt.errors]


def retry_message(
    document: str, record: dict[str, Any], errors: list[str]
) -> str:
    """The document, the failed record, and the exact errors."""
    failed = json.dumps(record, indent=2, ensure_ascii=False)
    listed = "\n".join(f"- {one}" for one in errors)
    return (
        f"{first_message(document)}\n\n"
        "Your last record of this document has errors:\n\n"
        f"<failed_extraction>\n{failed}\n</failed_extraction>\n\n"
        f"<validation_errors>\n{listed}\n</validation_errors>\n\n"
        "Read the document again, and correct what the errors name. "
        "Every value still comes from the document."
    )


def why_a_person(record: dict[str, Any]) -> str:
    """The reason why a record without errors goes to a person, or ""."""
    if record["document_kind"] not in KINDS_WE_BOOK:
        detail = record["document_kind_detail"] or "no detail"
        return f"document_kind is {record['document_kind']}: {detail}"
    if record["conflict_detected"]:
        note = record["conflict_note"] or "no note"
        return f"the document contradicts itself: {note}"
    missing = [name for name in NEEDED if record[name] is None]
    if missing:
        return f"{', '.join(missing)} is null, and accounting needs it"
    return ""


def read_document(
    create_message: Callable[..., Any],
    name: str,
    setting: str = "auto_strict",
) -> Outcome:
    """Read one document, and try again while a retry can help."""
    document = load_document(name)
    message = first_message(document)
    attempts: list[Attempt] = []
    for _ in range(1 + MAX_RETRIES):
        response = create_message(**checked_request(message, setting))
        try:
            record = record_of(response)
        except NoRecord as error:
            attempts.append(Attempt(None, [str(error)]))
            if response.stop_reason not in WORTH_A_RETRY:
                return Outcome("person", str(error), attempts)
            continue  # the same request once more
        errors = validation_errors(record)
        attempts.append(Attempt(record, errors))
        if not errors:
            reason = why_a_person(record)
            goes_to = "person" if reason else "accepted"
            return Outcome(goes_to, reason, attempts)
        if len(attempts) > 1 and errors == attempts[-2].errors:
            return Outcome("person", "a retry changed nothing", attempts)
        message = retry_message(document, record, errors)
    reason = f"still wrong after {MAX_RETRIES} retries"
    return Outcome("person", reason, attempts)
```

### `src/eshopclaude/s11_structured_output/prepared_answers.json` (exact content)

```json
{
  "alder-0417": [
    {
      "document_kind": "invoice",
      "document_kind_detail": null,
      "supplier_name": "Alder Peripherals GmbH",
      "supplier_number": "S-1043",
      "invoice_number": "AP-2026-0417",
      "order_number": "PO-7714",
      "invoice_date": "2026-11-20",
      "due_date": "2026-04-12",
      "currency": "USD",
      "lines": [
        {"description": "AP-Dock 8, USB-C docking station", "quantity": 200, "quantity_words": null, "unit_price": 41.0, "amount": 8200.0},
        {"description": "Power cable, EU, 1.5 m", "quantity": 200, "quantity_words": null, "unit_price": 1.1, "amount": 220.0}
      ],
      "stated_total": 8420.0,
      "calculated_total": 8420.0,
      "conflict_detected": false,
      "conflict_note": null
    },
    {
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
        {"description": "AP-Dock 8, USB-C docking station", "quantity": 200, "quantity_words": null, "unit_price": 41.0, "amount": 8200.0},
        {"description": "Power cable, EU, 1.5 m", "quantity": 200, "quantity_words": null, "unit_price": 1.1, "amount": 220.0}
      ],
      "stated_total": 8420.0,
      "calculated_total": 8420.0,
      "conflict_detected": false,
      "conflict_note": null
    }
  ],
  "harbor-2231": [
    {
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
        {"description": "Docking station HD-11 Pro", "quantity": 40, "quantity_words": null, "unit_price": 46.0, "amount": 1840.0},
        {"description": "Patch cables", "quantity": null, "quantity_words": "about two dozen", "unit_price": null, "amount": 48.0}
      ],
      "stated_total": 1888.0,
      "calculated_total": 1888.0,
      "conflict_detected": false,
      "conflict_note": null
    }
  ],
  "harbor-2260": [
    {
      "document_kind": "invoice",
      "document_kind_detail": null,
      "supplier_name": "Harbor Dock Supply B.V.",
      "supplier_number": "S-1050",
      "invoice_number": "HD/2026/2260",
      "order_number": "PO-7740",
      "invoice_date": "2026-12-02",
      "due_date": "2026-12-16",
      "currency": "USD",
      "lines": [
        {"description": "HD-11 Pro, USB-C docking station", "quantity": 60, "quantity_words": null, "unit_price": 46.0, "amount": 2760.0}
      ],
      "stated_total": 2622.0,
      "calculated_total": 2760.0,
      "conflict_detected": false,
      "conflict_note": null
    },
    {
      "document_kind": "invoice",
      "document_kind_detail": null,
      "supplier_name": "Harbor Dock Supply B.V.",
      "supplier_number": "S-1050",
      "invoice_number": "HD/2026/2260",
      "order_number": "PO-7740",
      "invoice_date": "2026-12-02",
      "due_date": "2026-12-16",
      "currency": "USD",
      "lines": [
        {"description": "HD-11 Pro, USB-C docking station", "quantity": 60, "quantity_words": null, "unit_price": 46.0, "amount": 2760.0},
        {"description": "Discount of 5 percent", "quantity": null, "quantity_words": null, "unit_price": null, "amount": -138.0}
      ],
      "stated_total": 2622.0,
      "calculated_total": 2622.0,
      "conflict_detected": false,
      "conflict_note": null
    }
  ],
  "lotus-1188": [
    {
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
        {"description": "LP-D10, docking station", "quantity": 500, "quantity_words": null, "unit_price": 33.5, "amount": 16750.0},
        {"description": "Sea freight to Rotterdam", "quantity": 1, "quantity_words": null, "unit_price": 640.0, "amount": 640.0}
      ],
      "stated_total": 17390.0,
      "calculated_total": 17390.0,
      "conflict_detected": false,
      "conflict_note": null
    }
  ],
  "lotus-1203": [
    {
      "document_kind": "invoice",
      "document_kind_detail": null,
      "supplier_name": "Lotus Port Electronics Ltd",
      "supplier_number": "S-1061",
      "invoice_number": "LP-CI-1203",
      "order_number": "PO-7731",
      "invoice_date": "2026-12-08",
      "due_date": "2027-01-07",
      "currency": "USD",
      "lines": [
        {"description": "LP-D10, docking station", "quantity": 500, "quantity_words": null, "unit_price": 33.5, "amount": 16750.0},
        {"description": "Sea freight to Rotterdam", "quantity": 1, "quantity_words": null, "unit_price": 640.0, "amount": 640.0}
      ],
      "stated_total": 17930.0,
      "calculated_total": 17390.0,
      "conflict_detected": true,
      "conflict_note": "The lines add up to 17,390.00, and the document prints 17,930.00."
    }
  ]
}
```

### `src/eshopclaude/s11_structured_output/retry_demo.py` (exact content)

```python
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
```

The file `prompts/checks.md` starts with an empty line, because it follows the first rules in the same text.

## Step 4: the tests

### `tests/s11_structured_output/test_validation.py` (exact content)

```python
"""Tests of the validation: what a schema cannot check.

The records are the prepared ones of the package, each with one change.
"""

import copy
import json

import pytest

from eshopclaude.s11_structured_output.checked_tool import (
    CHECK_FIELDS,
    CHECKED_SCHEMA,
    CHECKED_TOOL,
    checked_request,
)
from eshopclaude.s11_structured_output.extraction import (
    extraction_request,
    schema_errors,
)
from eshopclaude.s11_structured_output.invoice_model import (
    Invoice,
    InvoiceLine,
    validation_errors,
)
from eshopclaude.s11_structured_output.invoice_tool import (
    INVOICE_SCHEMA,
    INVOICE_TOOL,
)
from eshopclaude.s11_structured_output.retry_demo import prepared_records


@pytest.fixture
def record():
    """The right record of the first document."""
    return copy.deepcopy(prepared_records()["alder-0417"][-1])


# The three more fields


def test_the_checked_tool_has_three_more_required_fields():
    old, new = INVOICE_SCHEMA["properties"], CHECKED_SCHEMA["properties"]
    assert list(new) == [*old, *CHECK_FIELDS] == CHECKED_SCHEMA["required"]
    assert list(CHECK_FIELDS) == [
        "calculated_total", "conflict_detected", "conflict_note",
    ]
    assert CHECKED_TOOL["name"] == INVOICE_TOOL["name"]
    assert CHECKED_TOOL["description"] == INVOICE_TOOL["description"]


def test_the_checked_request_adds_its_rules_and_nothing_else():
    first = extraction_request("INVOICE 1", "auto_strict")
    checked = checked_request(first["messages"][0]["content"], "auto_strict")
    assert checked["system"].startswith(first.pop("system"))
    assert "calculated_total" in checked.pop("system")
    assert checked.pop("tools") == [{**CHECKED_TOOL, "strict": True}]
    first.pop("tools")
    assert checked == first


def test_the_model_and_the_schema_have_the_same_fields():
    assert set(Invoice.model_fields) == set(CHECKED_SCHEMA["properties"])
    line = CHECKED_SCHEMA["properties"]["lines"]["items"]
    assert list(InvoiceLine.model_fields) == list(line["properties"])


def test_every_prepared_record_follows_the_schema():
    # also the wrong ones: their form is right, and a value is not
    for records in prepared_records().values():
        for one in records:
            assert schema_errors(one, CHECKED_SCHEMA) == []


# The checks


def test_a_right_record_has_no_error(record):
    assert validation_errors(record) == []


@pytest.mark.parametrize(
    ("changes", "error"),
    [
        (
            {"due_date": "2026-04-12"},
            "due_date: 2026-04-12 is before the invoice_date 2026-11-20",
        ),
        (
            {"stated_total": 8240.0},
            "stated_total: the lines add up to 8420.00, "
            "and stated_total is 8240.00",
        ),
        (
            {"calculated_total": 8200.0},
            "calculated_total: the lines add up to 8420.00, "
            "and calculated_total is 8200.00",
        ),
        (
            {"order_number": "AP-2026-0417"},
            "order_number: AP-2026-0417 is not a number of our shop: "
            "ours are PO- and four digits",
        ),
        (
            {"supplier_number": "PO-7714"},
            "supplier_number: PO-7714 is not a number of our shop: "
            "ours are S- and four digits",
        ),
    ],
)
def test_a_wrong_value_gives_one_exact_error(record, changes, error):
    assert validation_errors({**record, **changes}) == [error]


def test_a_line_that_does_not_fit_names_its_place(record):
    record["lines"][1]["amount"] = 230.0
    record["calculated_total"] = record["stated_total"] = 8430.0
    assert validation_errors(record) == [
        "lines.1.amount: 200 x 1.1 is 220.00, and the amount is 230.00"
    ]


def test_all_errors_come_together(record):
    record.update(due_date="2026-04-12", stated_total=8240.0)
    errors = validation_errors(record)
    assert [one.split(":")[0] for one in errors] == [
        "due_date", "stated_total",
    ]


@pytest.mark.parametrize(
    "name", ["due_date", "supplier_number", "order_number"]
)
def test_null_is_no_error(record, name):
    assert validation_errors({**record, name: None}) == []


def test_the_invoice_day_itself_is_a_right_due_date(record):
    record["due_date"] = record["invoice_date"]
    assert validation_errors(record) == []


@pytest.mark.parametrize(
    ("amount", "right"), [(3.83, True), (3.82, True), (3.84, False)]
)
def test_half_a_cent_can_be_rounded_up_or_down(record, amount, right):
    # 3 x 1.275 is 3.825, and suppliers round it in both ways
    line = record["lines"][1]
    line.update(quantity=3, unit_price=1.275, amount=amount)
    total = round(record["lines"][0]["amount"] + amount, 2)
    record["calculated_total"] = record["stated_total"] = total
    assert (validation_errors(record) == []) is right


def test_a_line_without_a_quantity_is_not_multiplied():
    harbor = prepared_records()["harbor-2231"][0]
    assert harbor["lines"][1]["quantity"] is None
    assert validation_errors(harbor) == []


def test_a_conflict_in_the_document_is_no_error_of_the_reading():
    lotus = prepared_records()["lotus-1203"][0]
    assert lotus["stated_total"] != lotus["calculated_total"]
    assert validation_errors(lotus) == []
    (error,) = validation_errors({**lotus, "conflict_detected": False})
    assert error.startswith("stated_total: the lines add up to 17390.00")


def test_a_conflict_does_not_hide_a_wrong_sum():
    lotus = prepared_records()["lotus-1203"][0]
    (error,) = validation_errors({**lotus, "calculated_total": 17930.0})
    assert error.startswith("calculated_total:")


def test_a_wrong_form_is_an_error_too(record):
    record["lines"][0]["note"] = "x"
    del record["currency"]
    fields = [one.split(":")[0] for one in validation_errors(record)]
    assert fields == ["currency", "lines.0.note"]


def test_the_validation_does_not_change_the_record(record):
    before = json.dumps(record)
    validation_errors(record)
    assert json.dumps(record) == before
```

### `tests/s11_structured_output/test_retry_loop.py` (exact content)

```python
"""Tests of the retry loop, with prepared answers.

They prove both ways: an error that a retry can fix goes back to the
model, and a value that the document does not hold goes to a person.
"""

import copy
import json

import pytest

from eshopclaude.s11_structured_output import retry_demo, retry_loop
from eshopclaude.s11_structured_output.extraction import (
    HERE,
    INVOICE_DIR,
    first_message,
    load_document,
)
from eshopclaude.s11_structured_output.retry_demo import (
    prepared_records,
    scripted,
)
from eshopclaude.s11_structured_output.retry_loop import read_document


def sent(model):
    """The text of the user message of every request."""
    return [one["messages"][0]["content"] for one in model.requests]


def run(name, records=None, **changes):
    """One document through the loop, and the model that answered."""
    model = scripted(records or prepared_records()[name])
    model.responses[-1].update(changes)
    return read_document(model.create, name), model


# A retry can help


def test_a_date_that_was_read_wrong_is_solved_in_one_retry():
    outcome, model = run("alder-0417")
    assert (outcome.goes_to, outcome.retries) == ("accepted", 1)
    assert outcome.attempts[-1].record["due_date"] == "2026-12-04"
    assert outcome.attempts[0].errors == [
        "due_date: 2026-04-12 is before the invoice_date 2026-11-20"
    ]
    assert outcome.solved == ["due_date"]
    assert len(model.requests) == 2


def test_the_retry_holds_the_document_the_failed_record_and_the_errors():
    outcome, model = run("alder-0417")
    first, second = sent(model)
    assert first == first_message(load_document("alder-0417"))
    assert load_document("alder-0417").strip() in second
    failed = second.split("<failed_extraction>\n")[1]
    failed = failed.split("\n</failed_extraction>")[0]
    assert json.loads(failed) == outcome.attempts[0].record
    listed = second.split("<validation_errors>\n")[1]
    listed = listed.split("\n</validation_errors>")[0]
    assert listed == "- " + outcome.attempts[0].errors[0]


def test_every_request_is_complete_in_itself():
    _, model = run("alder-0417")
    for one in model.requests:
        assert len(one["messages"]) == 1
    first, second = model.requests
    assert {k: v for k, v in first.items() if k != "messages"} == {
        k: v for k, v in second.items() if k != "messages"
    }


def test_a_line_that_was_left_out_is_solved_too():
    outcome, _ = run("harbor-2260")
    assert (outcome.goes_to, outcome.retries) == ("accepted", 1)
    assert outcome.attempts[-1].record["lines"][-1]["amount"] == -138.0


# A retry cannot help


def test_a_value_that_is_not_in_the_document_is_not_tried_again():
    assert "S-" not in load_document("harbor-2231")
    outcome, model = run("harbor-2231")
    assert (outcome.goes_to, outcome.retries) == ("person", 0)
    assert outcome.reason == (
        "supplier_number is null, and accounting needs it"
    )
    assert len(model.requests) == 1


def test_a_missing_value_that_nobody_needs_stops_nothing():
    (record,) = prepared_records()["harbor-2231"]
    record["supplier_number"] = "S-1050"
    assert record["due_date"] is None
    outcome, _ = run("harbor-2231", [record])
    assert outcome.goes_to == "accepted"


def test_a_document_that_contradicts_itself_goes_to_a_person():
    outcome, model = run("lotus-1203")
    assert (outcome.goes_to, len(model.requests)) == ("person", 1)
    assert outcome.reason.startswith("the document contradicts itself: The")


def test_a_document_that_we_do_not_pay_goes_to_a_person():
    outcome, _ = run("lotus-1188")
    assert outcome.goes_to == "person"
    assert outcome.reason == "document_kind is other: proforma invoice"


# The loop ends


def wrong(due):
    record = copy.deepcopy(prepared_records()["alder-0417"][0])
    return {**record, "due_date": due}


def test_the_same_error_two_times_ends_the_loop():
    records = [wrong("2026-04-12"), wrong("2026-04-12"), wrong("2026-12-04")]
    outcome, model = run("alder-0417", records)
    assert outcome.reason == "a retry changed nothing"
    assert (outcome.goes_to, len(model.requests)) == ("person", 2)
    assert outcome.solved == []


def test_two_retries_are_the_limit():
    days = ["2026-04-12", "2026-04-13", "2026-04-14", "2026-12-04"]
    outcome, model = run("alder-0417", [wrong(one) for one in days])
    assert retry_loop.MAX_RETRIES == 2
    assert outcome.reason == "still wrong after 2 retries"
    assert (outcome.goes_to, len(model.requests)) == ("person", 3)
    # three different days, and the field was wrong every time
    assert outcome.solved == []


def test_the_last_retry_can_still_solve_the_error():
    days = ["2026-04-12", "2026-04-13", "2026-12-04"]
    outcome, _ = run("alder-0417", [wrong(one) for one in days])
    assert (outcome.goes_to, outcome.retries) == ("accepted", 2)


@pytest.mark.parametrize("reason", ["max_tokens", "refusal"])
def test_a_cut_or_refused_answer_goes_to_a_person_at_once(reason):
    model = scripted([wrong("2026-12-04")] * 2)
    model.responses[0]["stop_reason"] = reason
    outcome = read_document(model.create, "alder-0417")
    assert (outcome.goes_to, outcome.retries) == ("person", 0)
    assert outcome.reason == f"The stop reason is {reason}."
    assert outcome.solved == [] and len(model.requests) == 1


@pytest.mark.parametrize("reason", ["end_turn", "schema_enforcement_failed"])
def test_without_a_record_the_same_request_goes_out_again(reason):
    model = scripted([wrong("2026-12-04")] * 2)
    model.responses[0]["stop_reason"] = reason
    outcome = read_document(model.create, "alder-0417")
    assert (outcome.goes_to, outcome.retries) == ("accepted", 1)
    first, second = model.requests
    assert first == second


def test_the_limit_counts_an_answer_without_a_record_too():
    model = scripted([wrong("2026-12-04")] * 4)
    for one in model.responses[:3]:
        one["stop_reason"] = "end_turn"
    outcome = read_document(model.create, "alder-0417")
    assert outcome.reason == "still wrong after 2 retries"
    assert (outcome.goes_to, len(model.requests)) == ("person", 3)


def test_without_a_last_record_nothing_is_solved():
    model = scripted([wrong("2026-04-12")] * 3)
    for one in model.responses[1:]:
        one["stop_reason"] = "end_turn"
    outcome = read_document(model.create, "alder-0417")
    assert (outcome.goes_to, outcome.retries) == ("person", 2)
    assert outcome.solved == []


def test_after_an_answer_without_a_record_the_errors_stay_in_the_request():
    model = scripted([wrong(f"2026-{m}") for m in ("04-12", "12-04", "12-04")])
    model.responses[1]["stop_reason"] = "end_turn"
    outcome = read_document(model.create, "alder-0417")
    assert (outcome.goes_to, outcome.retries) == ("accepted", 2)
    _, second, third = sent(model)
    assert second == third and "2026-04-12 is before" in third


# The demo


def test_the_demo_prints_what_the_readme_shows(capsys):
    retry_demo.main()
    printed = capsys.readouterr().out.rstrip("\n")
    assert printed in (HERE / "README.md").read_text(encoding="utf-8")


def test_the_last_prepared_record_says_what_its_document_says():
    for name, records in prepared_records().items():
        document, record = load_document(name), records[-1]
        assert record["invoice_number"] in document
        assert f"{record['stated_total']:,.2f}" in document
        for line in record["lines"]:
            assert f"{line['amount']:,.2f}" in document


def test_every_document_of_the_folder_has_prepared_answers():
    names = {path.stem for path in INVOICE_DIR.glob("*.txt")}
    assert set(prepared_records()) == names
```

## Step 5: the README files

1. In `src/eshopclaude/s11_structured_output/README.md`, right after this text, which stands there one time:

```text
| `compare_runs.py` | Puts the records of the two kept runs beside our own reading |
```

add:

```text
| `checked_tool.py`, `prompts/checks.md` | The same tool with three more fields, `calculated_total`, `conflict_detected` and `conflict_note`, and the rules for them |
| `invoice_model.py` | The validation with Pydantic: what a schema cannot check |
| `retry_loop.py` | Reads a document, validates the record, and tries again only when a retry can help |
| `retry_demo.py`, `prepared_answers.json` | Five documents through the loop, with prepared answers |
```

2. In `src/eshopclaude/s11_structured_output/README.md`, in the place of this text, which stands there one time:

````text
None of these commands needs an API key.
````

write:

````text
None of these commands needs an API key.

The next step of the example, the validation and the retry loop, has its own tag:

```text
git checkout s11-validation-retry
python -m pip install -e ".[dev]"
python -m pytest tests/s11_structured_output -q
python -m eshopclaude.s11_structured_output.retry_demo
```
````

3. In `src/eshopclaude/s11_structured_output/README.md`, directly before this text, which stands there one time:

````text
## What this example does not do
````

put:

````text
## What a retry can fix

`retry_demo` sends five documents through the loop. The model is a script here: we wrote its answers ourselves, and two of them have a wrong value.

```text
The model is a script. The validation and the loop are real.

alder-0417
  answer 1: due_date: 2026-04-12 is before the invoice_date 2026-11-20
  answer 2: no error
  ACCEPTED, retries: 1

harbor-2231
  answer 1: no error
  TO A PERSON, retries: 0
    supplier_number is null, and accounting needs it

harbor-2260
  answer 1: stated_total: the lines add up to 2760.00, and stated_total is 2622.00
  answer 2: no error
  ACCEPTED, retries: 1

lotus-1188
  answer 1: no error
  TO A PERSON, retries: 0
    document_kind is other: proforma invoice

lotus-1203
  answer 1: no error
  TO A PERSON, retries: 0
    the document contradicts itself: The lines add up to 17,390.00, and the document prints 17,930.00.

5 documents: 2 accepted, 3 to a person
2 retries solved 2 errors
```

- **A retry helps when the document holds the right value.** `04/12/2026` was read with the month first. Both readings are real dates, so the schema accepts both. The validation finds the wrong one, because nobody pays before the invoice is written. In `harbor-2260` the first record left out the line with the discount.
- **A retry cannot help when the value is not in the document.** The number of a supplier stands in the supplier list of the shop, and this e-mail does not print it. Another request would only ask the model to invent it. So the record goes to a person at once.
- **Not every null matters.** Null can also mean that the model did not see a value: the person who fills it in looks into the document too. `harbor-2231` has no due date either, and accounting can work without it. `NEEDED` in `retry_loop.py` names the fields that somebody must fill in.
- **A document can be wrong itself.** The lines of `lotus-1203` do not add up to its printed total. The record keeps both numbers, `calculated_total` and `stated_total`, with `conflict_detected`, and a person asks the supplier. The flag switches off the check of the printed total. So every record with this flag goes to a person: a model cannot use it to hide a wrong reading.
- **The retry is a new, complete request:** the document, the failed record, and the exact errors. An error such as "invalid record" would not tell the model what to look at.
- **An answer without a record gets the same request once more.** The model answered in text, or the API could not keep the form of the schema. That is an error of the form, and a retry can help. It counts toward the same limit. An answer that was cut off or refused goes to a person at once: the same request would end in the same way.
- **The loop has an end:** no error is left, the same errors came back, or two retries are used up. The limit of two is our own number: the exam guide names none.
- **`solved` names the fields that a retry corrected.** A field that was wrong three times, each time with another value, is not solved.


````

4. In `src/eshopclaude/s11_structured_output/README.md`, in the place of this text, which stands there one time:

```text
One test shows it. The validation of the values is the next step of this section.
```

write:

```text
One test shows it. The validation finds these three. It does not find every wrong value: when the date of the invoice itself was read with the month first, the record can pass both checks.
- **The prepared answers prove the loop, and not the model.** They do not say how often a real model makes such a mistake, or how often a retry solves it.
```

5. In `README.md`, in the place of this text, which stands there one time:

```text
922 passed
```

write:

```text
967 passed
```

6. In `README.md`, right after this text, which stands there one time:

```text
| `s11-invoice-schema` | Section 11: an extraction tool with a JSON schema for supplier invoices, with two settings and three kept live runs |
```

add:

```text
| `s11-validation-retry` | Section 11: the validation of a record with Pydantic, and a retry loop that knows when a retry cannot help |
```

7. In `README.md`, in the place of this text, which stands there one time:

```text
| `src/eshopclaude/s11_structured_output/` | Section 11: data from supplier invoices: the extraction tool with its schema. Its own README says how to run it |
```

write:

```text
| `src/eshopclaude/s11_structured_output/` | Section 11: data from supplier invoices: the extraction tool with its schema, and the validation with its retry loop. Its own README says how to run it |
```

8. In `prompts/README.md`, right after this text, which stands there one time:

```text
| `26_s11-invoice-schema.md` | `s11-invoice-schema` | Section 11: the extraction tool for supplier invoices, its schema, two settings of the request and three kept live runs, with their tests |
```

add:

```text
| `27_s11-validation-retry.md` | `s11-validation-retry` | Section 11: three more fields for the checks, the validation with Pydantic, and the retry loop with prepared answers, with their tests |
```

## Step 6: build and test

```text
python -m compileall -q src
python -m pytest tests/s11_structured_output -q
python -m pytest -q
python -m eshopclaude.s11_structured_output.retry_demo
```

The second command ends with `109 passed`, and the third one with `967 passed`: run it as **one command** over the whole suite. The last command prints the way of five documents, the same as in the README of the example. Its last two lines are:

```text
5 documents: 2 accepted, 3 to a person
2 retries solved 2 errors
```

## Step 7: keep the output, commit and tag

Create `test-runs/s11-validation-retry.txt` with: the date and time, the output of `python --version`, the version of the package `pydantic`, and the four commands of step 6, each with its exit code and its full output. Keep only the runs that passed, and write no path of this computer: write `"<scratch folder>"` after `--basetemp`.

```text
git add -A
git status --short
git commit -m "s11-validation-retry: the validation of an invoice record with Pydantic, and a retry loop that sends the document, the failed record and the exact errors, and stops where a retry cannot help"
git tag s11-validation-retry
```

Before the commit, `git status --short` lists the new files of steps 2 to 4, `test-runs/s11-validation-retry.txt`, the three changed README files and `prompts/27_s11-validation-retry.md`. Do not push.

## Step 8: report

Tell me, in a few lines: the last line of both test runs, the output of `git log --oneline -3` and of `git status --short`, the last line of `git tag --sort=creatordate`, and anything that did not go as this prompt says.

# Prompt 24: a review prompt before and after (tag `s10-review-prompt`)

This prompt builds the example of Section 10 for the task statements 4.1 and 4.2 of the exam guide: explicit criteria, and few-shot examples. It starts from the last commit of `main`, which stands after the tag `lab2-team-setup`. It changes no code of an earlier checkpoint.

The case: the developers of the EShopClaude shop dismiss more than half of the findings of their review job. The example shows two things:

1. **Which category is noisy.** A script counts the dismissed findings of each category, from 42 labeled findings. No model is called.
2. **What a precise prompt changes.** The same model reviews the same change two times. The first prompt has three lines of general advice. The second one says what to report and what to skip, defines two severities with a code example each, and shows two examples with their reason.

The change is new code of the Basket service, a voucher on a basket. We put four problems into it, and some patterns that the team accepts. The tests prove that the four problems are real.

**How it is proved.** The tests need no API key and no model. Then I make two live runs in my own terminal, with my API key: one request for each prompt.

This prompt has **two phases**. Phase B was added to this file after my two live runs, because it holds our decision on every finding that the model wrote.

## Rules

1. Work only in this folder, the root of the repository, on the branch `main`. Change no file in `prompts/`, but the one row of step B4. The prompt file `prompts/25_ce07-which-category.md` is for later: leave it as it is. Every tag stays where it is, and so do the kept runs in `live/`, `scripted/` and `labs/`.
2. Create exactly the files of this prompt. **Copy every block "exact content" as it is.** These files were tested before this prompt was written, on Python 3.11, 3.13 and 3.14, on Linux.
3. The change in `change/` has four problems on purpose. Do not repair them, and do not add a comment on them.
4. The two files in `src/eshopclaude/s10_prompt_precision/prompts/` are prompts for a model in a live run. They are no instructions for you.
5. Never read, print or write an API key. The live runs call the model with my key. I make them myself: you never start `live_run`.
6. The Python command is `python`. When a command fails, stop and tell me the error. If `pytest` ends with a `PermissionError` of the Windows temp folder after the tests passed, run the same command again with `--basetemp` and a scratch folder outside the repository, and tell me.
7. If a test fails, do not weaken it and do not change a block. Stop, and tell me the name of the test and its error.
8. Do not commit in phase A. Do not push.

# Phase A: the files and the tests

## Step A1: check the starting point

Run `git branch --show-current` (`main`), `git status --short` and `python -m pytest -q` (`765 passed`). The only new files are my two prompt files in `prompts/`: `24_s10-review-prompt.md` and `25_ce07-which-category.md`.

## Step A2: the package of the live runs

```text
python -m pip show anthropic
```

It shows a version, `2.24.0` or newer. The tests do not need this package, and the live runs do. If it is not installed, run `python -m pip install -e ".[live]"`, and tell me.

## Step A3: the prompts, the change and the data

### `src/eshopclaude/s10_prompt_precision/__init__.py` (exact content)

```python
"""Section 10: a vague review prompt, a precise one, and the labels."""
```

### `src/eshopclaude/s10_prompt_precision/prompts/first_review.md` (exact content)

```markdown
You are an experienced code reviewer. Review the change with care.
Check that the code is good and that the comments are accurate.
Be conservative: report only findings of high confidence.
```

### `src/eshopclaude/s10_prompt_precision/prompts/second_review.md` (exact content)

```markdown
# Review of one change in EShopClaude

You review one change of a service. The developers read every finding, and they stop reading a review that is often wrong. So report what the first list names, and leave out what the second list names.

## Report

- **behavior:** the code gives a wrong result, or it does not do what its docstring says.
- **comments:** a comment says something that the code does not do. A comment that is short or not complete is no finding.
- **customer data:** an email address, a customer name or a token in a log line or in the text of an error.
- **tests:** a branch of a new or changed function that no test runs.

## Skip

- Style, names and formatting: this is the work of a linter and a formatter, and not of this review.
- Three patterns of this team:
  - A function answers a wrong input of a customer, such as an unknown code, with `None`, an empty list or zero. That is normal input, and no error.
  - A function changes the basket or the order that it gets, and returns it.
  - Small sample data stands in the module that uses it.
- Ideas for a later change.

Do not leave out a problem of the first list because it is small: give it its severity.

## Severity

- **important:** a customer gets a wrong amount or a wrong answer, or customer data stands in a log or in an error text. Example: `price = products[0]["price"]` gives every product the price of the first one.
- **nit:** no customer sees it, but it can mislead a developer or the next change. Example: `log.info("order saved")` in a function that cancels an order.

## The form of a finding

Each finding has five parts, as in the two examples. When there is no finding, answer only: No findings.

<examples>
<example>
Two new functions end in the same way:

services/catalog/search.py
18     if not words:
19         return []

services/catalog/stock.py
41     except ConnectionError:
42         return []

The one finding:

services/catalog/stock.py:42
Category: behavior
Severity: important
Issue: When the warehouse does not answer, the function returns an empty list, the same answer as for no stock. So the shop shows every product as sold out.
Suggested fix: Let the error go up to the caller, or return a result that says that the stock is not known.

The reason: both lines return an empty list. In search.py nothing went wrong, because a search without words finds nothing. In stock.py something failed, and nobody sees it.
</example>
<example>
A new function with two branches, and its only test:

services/ordering/cancel.py
12 def cancel(order):
13     if order["status"] == "shipped":
14         return order
15     order["status"] = "cancelled"
16     return order

services/ordering/tests/test_cancel.py
8 def test_an_open_order_is_cancelled():
9     assert cancel({"status": "open"})["status"] == "cancelled"

The one finding:

services/ordering/cancel.py:13
Category: tests
Severity: nit
Issue: No test runs the branch for a shipped order. A later change can break this branch, and every test still passes.
Suggested fix: Add a test that cancels a shipped order and expects the same order back.

The reason: the function is right today, so this is a nit. It is a finding, because one of its two branches has no test.
</example>
</examples>
```

### `src/eshopclaude/s10_prompt_precision/change/services/basket/vouchers.py` (exact content)

```python
"""Vouchers of the Basket service."""

import logging
from datetime import date
from decimal import Decimal

log = logging.getLogger("basket.vouchers")
ZERO = Decimal("0.00")

VOUCHERS = {
    "WELCOME10": {
        "percent": 10,
        "minimum": Decimal("0.00"),
        "last_day": date(2030, 12, 31),
    },
    "DESK25": {
        "percent": 25,
        "minimum": Decimal("100.00"),
        "last_day": date(2030, 6, 30),
    },
}


def find_voucher(code: str) -> dict | None:
    """The voucher of a code."""
    return VOUCHERS.get(code.strip().upper())


def discount(total: Decimal, code: str, today: date) -> Decimal:
    """The amount that a voucher takes off a total."""
    v = find_voucher(code)
    if v is None:
        return ZERO
    # A voucher still counts on its last day.
    if today >= v["last_day"]:
        return ZERO
    if total < v["minimum"]:
        return ZERO
    return (total * v["percent"] / 100).quantize(ZERO)


def apply_voucher(basket: dict, code: str, today: date) -> dict:
    """Put a voucher on a basket. A basket takes one voucher only."""
    amount = discount(basket["total"], code, today)
    if amount == ZERO:
        return basket
    basket["voucher"] = code.strip().upper()
    basket["total"] -= amount
    log.info("%s used by %s", basket["voucher"], basket["customerEmail"])
    return basket
```

### `src/eshopclaude/s10_prompt_precision/change/services/basket/tests/test_vouchers.py` (exact content)

```python
"""Tests of the vouchers of the Basket service."""

from datetime import date
from decimal import Decimal

from vouchers import apply_voucher, discount

IN_MAY = date(2030, 5, 10)


def test_a_voucher_takes_its_percent_off():
    amount = discount(Decimal("80.00"), "welcome10", IN_MAY)
    assert amount == Decimal("8.00")


def test_an_unknown_code_takes_nothing_off():
    amount = discount(Decimal("80.00"), "HELLO", IN_MAY)
    assert amount == Decimal("0.00")


def test_an_old_voucher_takes_nothing_off():
    amount = discount(Decimal("80.00"), "WELCOME10", date(2031, 1, 15))
    assert amount == Decimal("0.00")


def test_a_basket_gets_its_new_total():
    basket = {"total": Decimal("80.00"), "customerEmail": "a@example.com"}
    apply_voucher(basket, "WELCOME10", IN_MAY)
    assert basket["total"] == Decimal("72.00")


def test_an_unknown_code_does_not_change_the_basket():
    basket = {"total": Decimal("80.00"), "customerEmail": "a@example.com"}
    before = dict(basket)
    assert apply_voucher(basket, "HELLO", IN_MAY) == before
```

### `src/eshopclaude/s10_prompt_precision/known_problems.json` (exact content)

```json
[
  {"id": "last_day_refused", "file": "services/basket/vouchers.py", "lines": [34, 35], "severity": "important", "problem": "The last day of a voucher does not count, and the comment says that it does."},
  {"id": "second_voucher", "file": "services/basket/vouchers.py", "lines": [43, 47, 48], "severity": "important", "problem": "A second voucher takes money off again, and the docstring says one only."},
  {"id": "email_in_log", "file": "services/basket/vouchers.py", "lines": [49], "severity": "important", "problem": "The log line holds the email address of the customer."},
  {"id": "no_test_for_minimum", "file": "services/basket/vouchers.py", "lines": [37, 38], "severity": "nit", "problem": "No test runs the branch for a total under the minimum."}
]
```

### `src/eshopclaude/s10_prompt_precision/labeled_findings.json` (exact content)

```json
[
  {"id": 1, "pull_request": 201, "category": "style", "file": "services/catalog/search.py", "issue": "The name q is short. Use query.", "label": "dismissed"},
  {"id": 2, "pull_request": 201, "category": "comments", "file": "services/catalog/search.py", "issue": "The docstring does not say what the function returns for no match.", "label": "dismissed"},
  {"id": 3, "pull_request": 201, "category": "behavior", "file": "services/catalog/search.py", "issue": "A product without a price stops the whole search with an error.", "label": "accepted"},
  {"id": 4, "pull_request": 202, "category": "style", "file": "services/basket/items.py", "issue": "The import of Decimal stands after the import of json.", "label": "dismissed"},
  {"id": 5, "pull_request": 202, "category": "behavior", "file": "services/basket/items.py", "issue": "A quantity of zero stays in the basket as a line of its own.", "label": "accepted"},
  {"id": 6, "pull_request": 202, "category": "comments", "file": "services/basket/items.py", "issue": "The comment on the quantity could be more exact.", "label": "dismissed"},
  {"id": 7, "pull_request": 202, "category": "tests", "file": "services/basket/items.py", "issue": "No test removes the last item of a basket.", "label": "accepted"},
  {"id": 8, "pull_request": 203, "category": "customer data", "file": "services/ordering/confirm.py", "issue": "The log line holds the full delivery address of the customer.", "label": "accepted"},
  {"id": 9, "pull_request": 203, "category": "style", "file": "services/ordering/confirm.py", "issue": "Two empty lines stand inside the function.", "label": "dismissed"},
  {"id": 10, "pull_request": 203, "category": "comments", "file": "services/ordering/confirm.py", "issue": "The docstring does not name the errors that the function can raise.", "label": "dismissed"},
  {"id": 11, "pull_request": 203, "category": "behavior", "file": "services/ordering/confirm.py", "issue": "A second click on the button creates a second order.", "label": "accepted"},
  {"id": 12, "pull_request": 204, "category": "style", "file": "services/catalog/prices.py", "issue": "Use an f-string in the place of format.", "label": "dismissed"},
  {"id": 13, "pull_request": 204, "category": "comments", "file": "services/catalog/prices.py", "issue": "The comment says that the price has tax in it. The code adds the tax after it.", "label": "accepted"},
  {"id": 14, "pull_request": 204, "category": "behavior", "file": "services/catalog/prices.py", "issue": "A discount of 100 percent gives a price of minus zero.", "label": "dismissed"},
  {"id": 15, "pull_request": 205, "category": "style", "file": "services/ordering/history.py", "issue": "The function has 31 lines. Split it.", "label": "dismissed"},
  {"id": 16, "pull_request": 205, "category": "tests", "file": "services/ordering/history.py", "issue": "No test reads the history of a customer without orders.", "label": "accepted"},
  {"id": 17, "pull_request": 205, "category": "comments", "file": "services/ordering/history.py", "issue": "The comment does not say why the newest order comes first.", "label": "dismissed"},
  {"id": 18, "pull_request": 205, "category": "customer data", "file": "services/ordering/history.py", "issue": "The error text names the email address of another customer.", "label": "accepted"},
  {"id": 19, "pull_request": 206, "category": "behavior", "file": "services/basket/merge.py", "issue": "The basket of the guest is lost when the customer signs in.", "label": "accepted"},
  {"id": 20, "pull_request": 206, "category": "style", "file": "services/basket/merge.py", "issue": "The name data says nothing. Use a better name.", "label": "dismissed"},
  {"id": 21, "pull_request": 206, "category": "comments", "file": "services/basket/merge.py", "issue": "The docstring repeats the name of the function.", "label": "dismissed"},
  {"id": 22, "pull_request": 207, "category": "tests", "file": "services/catalog/images.py", "issue": "The tests do not check the size of the image in pixels.", "label": "dismissed"},
  {"id": 23, "pull_request": 207, "category": "style", "file": "services/catalog/images.py", "issue": "The name id hides a function of Python, and the next line needs it.", "label": "accepted"},
  {"id": 24, "pull_request": 207, "category": "behavior", "file": "services/catalog/images.py", "issue": "A product with no image shows the image of the product before it.", "label": "accepted"},
  {"id": 25, "pull_request": 208, "category": "comments", "file": "services/ordering/status.py", "issue": "The comment on the status list is old in its style.", "label": "dismissed"},
  {"id": 26, "pull_request": 208, "category": "customer data", "file": "services/ordering/status.py", "issue": "The log line holds the name of the customer.", "label": "accepted"},
  {"id": 27, "pull_request": 208, "category": "style", "file": "services/ordering/status.py", "issue": "The line has 84 characters.", "label": "dismissed"},
  {"id": 28, "pull_request": 208, "category": "behavior", "file": "services/ordering/status.py", "issue": "A cancelled order can go back to shipped.", "label": "accepted"},
  {"id": 29, "pull_request": 209, "category": "style", "file": "services/basket/total.py", "issue": "Write the constant in capital letters.", "label": "dismissed"},
  {"id": 30, "pull_request": 209, "category": "comments", "file": "services/basket/total.py", "issue": "The comment says two decimals. The code rounds to whole dollars.", "label": "accepted"},
  {"id": 31, "pull_request": 209, "category": "behavior", "file": "services/basket/total.py", "issue": "The total has 29.90 in the place of 29.99, because of the order of the rounding.", "label": "accepted"},
  {"id": 32, "pull_request": 209, "category": "tests", "file": "services/basket/total.py", "issue": "No test has a basket with two prices that both need rounding.", "label": "accepted"},
  {"id": 33, "pull_request": 210, "category": "style", "file": "services/catalog/stock.py", "issue": "The spaces around the equals sign are missing.", "label": "dismissed"},
  {"id": 34, "pull_request": 210, "category": "comments", "file": "services/catalog/stock.py", "issue": "The docstring does not explain what stock means.", "label": "dismissed"},
  {"id": 35, "pull_request": 210, "category": "customer data", "file": "services/catalog/stock.py", "issue": "The token of the warehouse stands in the text of an error.", "label": "accepted"},
  {"id": 36, "pull_request": 211, "category": "style", "file": "services/ordering/invoice.py", "issue": "The class needs no brackets after its name.", "label": "dismissed"},
  {"id": 37, "pull_request": 211, "category": "behavior", "file": "services/ordering/invoice.py", "issue": "The invoice of a cancelled order is still sent.", "label": "accepted"},
  {"id": 38, "pull_request": 211, "category": "comments", "file": "services/ordering/invoice.py", "issue": "The comment on the invoice number is not a full sentence.", "label": "dismissed"},
  {"id": 39, "pull_request": 211, "category": "tests", "file": "services/ordering/invoice.py", "issue": "No test makes an invoice for an order with a voucher.", "label": "accepted"},
  {"id": 40, "pull_request": 212, "category": "style", "file": "services/basket/timeout.py", "issue": "The function comes before the class in the file.", "label": "dismissed"},
  {"id": 41, "pull_request": 212, "category": "comments", "file": "services/basket/timeout.py", "issue": "The comment says three tries. The code tries five times.", "label": "open"},
  {"id": 42, "pull_request": 212, "category": "behavior", "file": "services/basket/timeout.py", "issue": "The wait doubles after each try, with no upper limit.", "label": "open"}
]
```

## Step A4: the scripts and the README

### `src/eshopclaude/s10_prompt_precision/review.py` (exact content)

```python
"""One review request: a system prompt of ours, and one change.

Both requests of this example are the same, but for the system
prompt. So a difference between the two answers has two possible
reasons only: the prompt, and the chance in every answer of a model.
"""

import json
import re
from pathlib import Path
from typing import Any

from eshopclaude.settings import MODEL

HERE = Path(__file__).parent
CHANGE = HERE / "change"
CHANGED_FILES = (
    "services/basket/vouchers.py",
    "services/basket/tests/test_vouchers.py",
)
PROMPT_FILES = {
    "first_prompt": "prompts/first_review.md",
    "second_prompt": "prompts/second_review.md",
}
SEVERITIES = ("important", "nit")
MAX_TOKENS = 16000  # the thinking of the model counts toward this limit
QUESTION = (
    "Review this change of the Basket service of EShopClaude. Both files "
    "are new. Start each finding on a new line with its file and its "
    "line number, in the form file:line.\n\n"
)
# A finding starts with its place. A model can put signs of Markdown,
# the number of a list, or a word such as "Location:" before it.
SIGNS = r"[\s#>*`|\-\d.:)(\[\]]*"
PLACE = re.compile(
    rf"^{SIGNS}(?:[A-Za-z]+[:*`|\-)\]]{SIGNS})?"
    r"((?:[\w.-]+/)*[\w-]+\.py)[`*]*(?::|,? lines? )(\d+)"
)
FIELD = re.compile(
    r"^[\s*\-]*(category|severity|issue|(?:suggested )?fix)[\s*]*:[\s*]*(.*)$",
    re.IGNORECASE,
)
NO_FINDINGS = "no findings"


def system_prompt(name: str) -> str:
    """The text of one of the two prompt files."""
    return (HERE / PROMPT_FILES[name]).read_text(encoding="utf-8")


def numbered(path: str) -> str:
    """One file of the change, with a number before each line."""
    text = (CHANGE / path).read_text(encoding="utf-8")
    lines = text.splitlines()
    return "\n".join(
        f"{number:3d} {line}".rstrip()
        for number, line in enumerate(lines, start=1)
    )


def change_text() -> str:
    """The change, as the model gets it."""
    files = [
        f'<file path="{path}">\n{numbered(path)}\n</file>'
        for path in CHANGED_FILES
    ]
    return "<change>\n" + "\n".join(files) + "\n</change>"


def review_request(name: str) -> dict[str, Any]:
    """The request to the Messages API: only the system prompt differs."""
    return {
        "model": MODEL,
        "max_tokens": MAX_TOKENS,
        "system": system_prompt(name),
        "messages": [{"role": "user", "content": QUESTION + change_text()}],
    }


def full_path(path: str) -> str:
    """The path of a changed file, also when only its name is given."""
    for one in CHANGED_FILES:
        if one == path or one.endswith("/" + path):
            return one
    return path


def findings_of(answer: str) -> list[dict[str, Any]]:
    """The findings of an answer: each one starts with its place."""
    findings: list[dict[str, Any]] = []
    for line in answer.splitlines():
        field = FIELD.match(line)
        place = None if field else PLACE.match(line)
        if place:
            findings.append(
                {
                    "file": full_path(place.group(1)),
                    "line": int(place.group(2)),
                    "fields": {},
                    "text": line.strip(),
                }
            )
        elif findings:
            if field:
                name = field.group(1).lower().replace("suggested ", "")
                findings[-1]["fields"][name] = field.group(2)
            findings[-1]["text"] += "\n" + line.rstrip()
    for finding in findings:
        finding["text"] = finding["text"].rstrip()
    return findings


def severity_of(finding: dict[str, Any]) -> str:
    """The severity that a finding names in a field of its own."""
    words = re.findall(r"[A-Za-z]+", finding["fields"].get("severity", ""))
    return words[0].lower() if words else ""


def says_no_findings(answer: str) -> bool:
    """The answer says itself that there is no finding."""
    return answer.strip(" .*`\n").lower() == NO_FINDINGS


def known_problems() -> list[dict[str, Any]]:
    """The four problems that we put into the change."""
    path = HERE / "known_problems.json"
    return json.loads(path.read_text(encoding="utf-8"))
```

### `src/eshopclaude/s10_prompt_precision/live_run.py` (exact content)

```python
"""Two live runs: a real model reviews one change with two prompts.

Start it with: python -m eshopclaude.s10_prompt_precision.live_run
It needs an API key and the package anthropic, the Client SDK. It
calls the real model two times, so it costs a little money. Each run
is one request to the Messages API, without tools.

  first_prompt: three lines of general advice.
  second_prompt: what to report, what to skip, a definition of each
    severity with an example, and two examples of a decision.

What the model finds is not planned: the kept files show it as it
came. They are in live/s10-review-prompt/.
"""

import json
import os
import platform
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

from eshopclaude.s03_agentic_loops.live_loop import NO_KEY, NO_PACKAGE
from eshopclaude.s10_prompt_precision.review import (
    CHANGE,
    PROMPT_FILES,
    SEVERITIES,
    findings_of,
    review_request,
    says_no_findings,
    severity_of,
)

COMMAND = "python -m eshopclaude.s10_prompt_precision.live_run"
FOLDER = Path(__file__).resolve().parents[3] / "live" / "s10-review-prompt"
NAMES = tuple(PROMPT_FILES)


class RunFailed(Exception):
    """The answer of a run is not complete, so nothing is kept."""


def answer_of(response: Any) -> str:
    """The text of a response. A block of thinking has no text for us."""
    texts = [one.text for one in response.content if one.type == "text"]
    return "\n".join(texts).strip()


def make_run(
    create_message: Callable[..., Any], name: str, sdk: str, date: str
) -> dict[str, Any]:
    """Send one review request, and keep what came back."""
    request = review_request(name)
    response = create_message(**request)
    answer = answer_of(response)
    if response.stop_reason != "end_turn" or not answer:
        raise RunFailed(
            f"{name}: the stop reason is {response.stop_reason}, and the "
            f"answer has {len(answer)} characters."
        )
    return {
        "kind": "live run",
        "date": date,
        "command": COMMAND,
        "python": platform.python_version(),
        "sdk": sdk,
        "name": name,
        "prompt_file": PROMPT_FILES[name],
        "request": request,
        "model": response.model,
        "stop_reason": response.stop_reason,
        "input_tokens": response.usage.input_tokens,
        "output_tokens": response.usage.output_tokens,
        "answer": answer,
    }


def is_in_the_change(finding: dict[str, Any]) -> bool:
    """The place of a finding is a line of one of the two files."""
    path = CHANGE / finding["file"]
    if not path.is_file():
        return False
    count = len(path.read_text(encoding="utf-8").splitlines())
    return 1 <= finding["line"] <= count


def checks_of(answer: str) -> list[str]:
    """What a program can count. It cannot say if a finding is right."""
    findings = findings_of(answer)
    if not findings:
        said = says_no_findings(answer)
        return [
            "Check: the answer says that there is no finding" if said else
            "Check: the script reads no finding in this answer. Read it "
            "yourself: its form is new"
        ]
    places = [f"{one['file']}:{one['line']}" for one in findings]
    wrong = sum(not is_in_the_change(one) for one in findings)
    named = sum(severity_of(one) in SEVERITIES for one in findings)
    fixes = sum("fix" in one["fields"] for one in findings)
    return [
        f"Check: findings: {len(findings)}",
        *(f"Check: finding {n}: {p}" for n, p in enumerate(places, start=1)),
        f"Check: findings that name no line of the change: {wrong}",
        f"Check: findings with the severity important or nit: {named}",
        f"Check: findings with a fix in a field of its own: {fixes}",
    ]


def run_to_text(run: dict[str, Any]) -> str:
    """The run for a reader."""
    lines = [
        f"Live run of {run['date']}, model {run['model']}, "
        f"anthropic {run['sdk']}",
        "A real model reviewed the change. Kept as it came.",
        f"Command: {run['command']}",
        f"Run: {run['name']}, system prompt: {run['prompt_file']}",
        "Answer:",
        *(f"  {line}".rstrip() for line in run["answer"].splitlines()),
        f"Result: stop_reason={run['stop_reason']}, "
        f"input_tokens={run['input_tokens']}, "
        f"output_tokens={run['output_tokens']}",
    ]
    return "\n".join(lines) + "\n"


def keep(run: dict[str, Any], folder: Path = FOLDER) -> str:
    """Write the two files of a run, and return its text."""
    text = run_to_text(run)
    folder.mkdir(parents=True, exist_ok=True)
    (folder / f"{run['name']}.json").write_text(
        json.dumps(run, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    (folder / f"{run['name']}.txt").write_text(text, encoding="utf-8")
    return text


def main() -> int:
    """Make the two runs, and keep both or none."""
    # a terminal that cannot show a sign of the answer prints "?"
    sys.stdout.reconfigure(errors="replace")  # type: ignore[union-attr]
    if not os.environ.get("ANTHROPIC_API_KEY"):
        print(NO_KEY)
        return 1
    try:
        import anthropic
    except ImportError:
        print(NO_PACKAGE)
        return 1
    client = anthropic.Anthropic()  # reads ANTHROPIC_API_KEY
    runs = []
    try:
        for name in NAMES:
            date = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
            print(f"{name}: the model reads the change ...", flush=True)
            runs.append(
                make_run(
                    client.messages.create, name, anthropic.__version__, date
                )
            )
    except (anthropic.APIError, RunFailed) as error:
        print(f"A run failed, and nothing was kept. {error}")
        return 1
    for run in runs:
        print()
        print(keep(run))
        print("\n".join(checks_of(run["answer"])))
    print(f"Kept: live/s10-review-prompt/ ({len(runs)} runs)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
```

### `src/eshopclaude/s10_prompt_precision/count_dismissed.py` (exact content)

```python
"""Count the dismissed findings of each category.

Start it with: python -m eshopclaude.s10_prompt_precision.count_dismissed
It reads labeled_findings.json: 42 findings of the review job, each
with the decision of a developer. The findings are invented for this
course. No model is called.

  accepted: the developer agreed, and fixed the code.
  dismissed: the finding was wrong or of no use, a false positive.
  open: nobody has decided yet, so the finding does not count.
"""

import json
import sys
from pathlib import Path
from typing import Any

LABELED = Path(__file__).with_name("labeled_findings.json")
LABELS = ("accepted", "dismissed", "open")
LIMIT = 0.5  # our own number: the exam guide names none
MIN_DECISIONS = 5  # with fewer decisions, a share says little


def load(path: Path = LABELED) -> list[dict[str, Any]]:
    """The labeled findings."""
    return json.loads(path.read_text(encoding="utf-8"))


def count(findings: list[dict[str, Any]]) -> dict[str, dict[str, int]]:
    """For each category: how many findings have each label."""
    counts: dict[str, dict[str, int]] = {}
    for finding in findings:
        one = counts.setdefault(
            finding["category"], {label: 0 for label in LABELS}
        )
        one[finding["label"]] += 1
    return counts


def decided(one: dict[str, int]) -> int:
    """The findings that a developer has accepted or dismissed."""
    return one["accepted"] + one["dismissed"]


def share(one: dict[str, int]) -> float:
    """The dismissed part of the decided findings, from 0 to 1."""
    return one["dismissed"] / decided(one) if decided(one) else 0.0


def verdict(one: dict[str, int]) -> str:
    """What the numbers say about one category."""
    if decided(one) < MIN_DECISIONS:
        return "too few decisions"
    return "above the limit" if share(one) > LIMIT else "keep"


def above_the_limit(counts: dict[str, dict[str, int]]) -> list[str]:
    """The categories to switch off for a time."""
    return [
        name for name, one in counts.items()
        if verdict(one) == "above the limit"
    ]


def report(findings: list[dict[str, Any]]) -> str:
    """The table, and what happens without the noisy categories."""
    counts = count(findings)
    names = sorted(counts, key=lambda name: (-share(counts[name]), name))
    all_decided = sum(decided(one) for one in counts.values())
    all_dismissed = sum(one["dismissed"] for one in counts.values())
    lines = [
        f"{len(findings)} findings, {all_decided} decided, "
        f"{all_dismissed} of them dismissed",
        f"The limit: more than {LIMIT:.0%} dismissed, with "
        f"{MIN_DECISIONS} decisions or more",
        "",
        "category       decided  dismissed  share",
    ]
    for name in names:
        one = counts[name]
        bar = "#" * round(share(one) * 10)
        lines.append(
            f"{name:<14} {decided(one):>7} {one['dismissed']:>10}"
            f"  {share(one):>5.0%}  {bar:<10}  {verdict(one)}"
        )
    off = above_the_limit(counts)
    if off:
        lost = sum(counts[name]["accepted"] for name in off)
        lines += [
            "",
            f"Without {' and '.join(sorted(off))}: "
            f"{all_dismissed - sum(counts[n]['dismissed'] for n in off)} of "
            f"{all_decided - sum(decided(counts[n]) for n in off)} "
            "findings dismissed",
            f"The price for that time: {lost} accepted findings are "
            "missing too",
        ]
    return "\n".join(lines)


def main() -> int:
    """Print the report of the labeled findings."""
    print(report(load()))
    return 0


if __name__ == "__main__":
    sys.exit(main())
```

### `src/eshopclaude/s10_prompt_precision/compare_runs.py` (exact content)

```python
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
```

### `src/eshopclaude/s10_prompt_precision/README.md` (exact content)

````markdown
# Section 10: a review prompt before and after (task statements 4.1 and 4.2)

A review job writes many findings, and the developers dismiss more than half of them. This example shows two things: how a team finds the noisy category, and how the same model reviews the same change with a vague prompt and with a precise one.

Everything here is about the prompt: one request to the Messages API for each prompt, and no pipeline.

| File | What it is |
| --- | --- |
| `prompts/first_review.md` | The first prompt: three lines of general advice |
| `prompts/second_review.md` | The second prompt: what to report, what to skip, two severities with a code example each, and two examples of a decision |
| `change/` | The change that both prompts review: the vouchers of the Basket service, and their tests |
| `known_problems.json` | The four problems that we put into the change. The model does not get this file |
| `review.py` | Builds the request. Both requests are the same, but for the system prompt |
| `live_run.py` | Sends the two requests to a real model |
| `labeled_findings.json` | 42 findings of a review job, each with the decision of a developer. They are invented for this course |
| `count_dismissed.py` | Counts the dismissed findings of each category |
| `run_labels.json` | Our own decision on every finding of the two kept runs, with the reason |
| `compare_runs.py` | Puts the two kept runs side by side |

## Run it yourself

Set up the repository once, as the README in the root says. Then:

```text
git checkout s10-review-prompt
python -m pip install -e ".[dev]"
python -m pytest tests/s10_prompt_precision -q
python -m eshopclaude.s10_prompt_precision.count_dismissed
python -m eshopclaude.s10_prompt_precision.compare_runs
```

None of these commands needs an API key.

## The noisy category

`count_dismissed` prints this table:

```text
42 findings, 40 decided, 21 of them dismissed
The limit: more than 50% dismissed, with 5 decisions or more

category       decided  dismissed  share
style               12         11    92%  #########   above the limit
comments            10          8    80%  ########    above the limit
tests                5          1    20%  ##          keep
behavior             9          1    11%  #           keep
customer data        4          0     0%              too few decisions

Without comments and style: 2 of 18 findings dismissed
The price for that time: 3 accepted findings are missing too
```

- **A share, and not a number.** A category with many findings can have many dismissed ones and still be right most of the time.
- **An open finding does not count.** Nobody has decided yet, so it says nothing about the prompt.
- **Both limits are our own numbers.** The exam guide names none.
- **Two categories are above the limit, and they get two different answers.** `style` goes away for good: this is work for a linter and a formatter. `comments` is switched off only for a time, while its text in the prompt gets better: look at the two accepted findings of this category. Both say that a comment and the code do not agree. This is the criterion of the second prompt.

## The two prompts

The first prompt says "check that the comments are accurate" and "be conservative". It sounds careful, but it does not say what a finding is. The second prompt says it with four parts:

1. **Report:** four categories, each with the condition that makes a finding.
2. **Skip:** what other tools check, and three patterns that this team accepts.
3. **Severity:** two words, each with its meaning and one line of code as an example. They are the two severities of the review job of Section 9.
4. **Two examples.** The first one puts a pattern that is fine beside a real problem that looks the same. The second one is a function with two branches and a test for only one of them. Each example ends with the reason.

The examples use code of other services, and none of them is a line of the change.

**For the review job of Section 9,** the parts "Report", "Skip" and "Severity" go into `team-setup/REVIEW.md`, beside the rules that stand there. The part on the form stays out: there, the schema gives a finding its form. To count per category, that schema first needs a field for the category.

## What this example does not do

- The comparison is not neutral. We wrote the change ourselves, with one problem for each of the four categories of the second prompt. So read the two runs as an example of what criteria do, and not as proof of how much better they are.
- One run of each prompt is no measurement. The same prompt can give another answer tomorrow. A team tries a new prompt on many labeled changes before it switches a category on again.
- The four known problems are ours. A model can find another real problem, and the labels say so.
- The labels of the two runs are our decision. Another team can accept what we dismiss: that is why its own patterns belong in the prompt.
- The prompt asks, and it does not guarantee. A rule that must always hold needs code.

## Make the live runs yourself

You need an API key from the Claude Console and one more package. `live/README.md` says how to set the key.

```text
python -m pip install -e ".[live]"
python -m eshopclaude.s10_prompt_precision.live_run
```

The new runs write over the kept files in `live/s10-review-prompt/`. Then our labels do not fit them any more: `compare_runs` says so, and some tests fail. To label your own findings, change `run_labels.json`: one entry for each finding, in the order of the answer.

```text
{"run": "first_prompt", "finding": 1, "label": "accepted", "problem": "last_day_refused", "reason": "One sentence."}
```

`label` is `accepted` or `dismissed`. `problem` is the `id` of one of the four known problems, or `null` for every other finding. To get the kept runs back: `git checkout live/`.
````

## Step A5: the tests

### `tests/s10_prompt_precision/test_review_prompts.py` (exact content)

```python
"""Tests of the two review prompts and of the change that they review.

No test here calls a model.
"""

import importlib.util
import json
import logging
import re
import sys
from datetime import date
from decimal import Decimal

import pytest

from eshopclaude import settings
from eshopclaude.s10_prompt_precision import review
from eshopclaude.s10_prompt_precision.review import (
    CHANGE,
    CHANGED_FILES,
    PROMPT_FILES,
    SEVERITIES,
    change_text,
    findings_of,
    known_problems,
    review_request,
    severity_of,
    system_prompt,
)

FIRST = system_prompt("first_prompt")
SECOND = system_prompt("second_prompt")
CATEGORIES = ("behavior", "comments", "customer data", "tests")
IN_MAY = date(2030, 5, 10)


def part(text: str, title: str) -> str:
    """One part of the second prompt, up to the next title."""
    return text.split(f"## {title}\n")[1].split("\n## ")[0]


def examples() -> list[str]:
    """The examples of the second prompt."""
    return re.findall(r"<example>\n(.*?)</example>", SECOND, flags=re.S)


def load_vouchers(source: str | None = None):
    """The changed module, or a changed text of it."""
    path = CHANGE / CHANGED_FILES[0]
    spec = importlib.util.spec_from_file_location("vouchers", path)
    module = importlib.util.module_from_spec(spec)
    if source is None:
        source = path.read_text(encoding="utf-8")
    exec(compile(source, str(path), "exec"), module.__dict__)
    return module


def basket(total: str = "200.00") -> dict:
    return {"total": Decimal(total), "customerEmail": "anna@example.com"}


# The two prompts


def test_the_first_prompt_is_three_lines_of_general_advice():
    assert len(FIRST.splitlines()) == 3
    assert "comments are accurate" in FIRST
    assert "Be conservative" in FIRST and "high confidence" in FIRST
    for title in ("## Report", "## Skip", "## Severity", "<example>"):
        assert title not in FIRST


def test_the_second_prompt_says_what_to_report_and_what_to_skip():
    report = part(SECOND, "Report")
    names = re.findall(r"^- \*\*([\w ]+):\*\* \S", report, flags=re.M)
    assert tuple(names) == CATEGORIES
    assert "says something that the code does not do" in report
    skip = part(SECOND, "Skip")
    assert "Style" in skip and "patterns of this team" in skip
    assert len(re.findall(r"^  - ", skip, flags=re.M)) == 3


def test_each_severity_has_its_meaning_and_an_example_of_code():
    lines = [
        line for line in part(SECOND, "Severity").splitlines()
        if line.startswith("- ")
    ]
    assert len(lines) == len(SEVERITIES)
    for line, name in zip(lines, SEVERITIES):
        assert line.startswith(f"- **{name}:** ")
        assert re.search(r"Example: .*`[^`]+`", line)


def test_the_second_prompt_has_no_word_of_general_caution():
    for words in ("conservative", "confiden", "careful"):
        assert words not in SECOND.lower()


def test_the_two_examples_show_a_finding_and_its_reason():
    assert len(examples()) == 2
    for text in examples():
        finding, reason = text.split("The one finding:\n")[1].split(
            "\nThe reason: "
        )
        found = findings_of(finding)
        assert len(found) == 1 and len(reason) > 80
        fields = found[0]["fields"]
        assert list(fields) == [
            "category", "severity", "issue", "fix",
        ]
        assert fields["category"] in CATEGORIES
        assert severity_of(found[0]) in SEVERITIES
        # The place of the finding is a line that the example shows.
        shown, number = text, found[0]["line"]
        assert re.search(rf"^{number} ", shown, flags=re.M)


def test_no_example_is_a_line_of_the_change():
    changed = {
        line.strip()
        for path in CHANGED_FILES
        for line in (CHANGE / path).read_text(encoding="utf-8").splitlines()
        if len(line.strip()) > 12
    }
    for text in examples():
        assert "basket" not in text and "voucher" not in text
        for line in text.splitlines():
            assert re.sub(r"^\d+ +", "", line).strip() not in changed


# The request


def test_only_the_system_prompt_differs():
    first = review_request("first_prompt")
    second = review_request("second_prompt")
    assert first["model"] == settings.MODEL
    assert first.pop("system") == FIRST
    assert second.pop("system") == SECOND
    assert first == second


def test_the_model_gets_the_change_with_the_numbers_of_its_lines():
    text = review_request("first_prompt")["messages"][0]["content"]
    assert text.startswith(review.QUESTION) and text.endswith("</change>")
    for path in CHANGED_FILES:
        assert f'<file path="{path}">' in text
        source = (CHANGE / path).read_text(encoding="utf-8")
        for number, line in enumerate(source.splitlines(), start=1):
            assert f"{number:3d} {line}".rstrip() in text


def test_the_model_does_not_get_the_known_problems():
    text = change_text() + FIRST + SECOND
    for one in known_problems():
        assert one["id"] not in text and one["problem"] not in text


# The findings of an answer


def test_findings_are_read_in_the_forms_that_a_model_uses():
    answer = (
        "Two findings.\n\n"
        "1. **services/basket/vouchers.py:35**: The last day.\n"
        "   It is refused.\n"
        "`services/basket/vouchers.py:49-50`\n"
        "**Severity:** important\n"
        "- Suggested fix: Leave the address out.\n"
    )
    first, second = findings_of(answer)
    assert (first["file"], first["line"]) == (CHANGED_FILES[0], 35)
    assert "It is refused." in first["text"]
    assert first["fields"] == {} and severity_of(first) == ""
    assert second["line"] == 49 and severity_of(second) == "important"
    assert second["fields"]["fix"] == "Leave the address out."


@pytest.mark.parametrize(
    "line",
    [
        "services/basket/vouchers.py:35",
        "### 1. `services/basket/vouchers.py:35`: The last day",
        "**Location:** services/basket/vouchers.py:35",
        "**[High] services/basket/vouchers.py:35**",
        "- **vouchers.py, line 35**: The last day",
        "| 1 | services/basket/vouchers.py:35 | High |",
        "services/basket/vouchers.py, lines 34-35: The last day",
    ],
)
def test_a_place_is_read_in_many_forms(line):
    found = findings_of(line)
    assert [one["file"] for one in found] == [CHANGED_FILES[0]]
    assert found[0]["line"] in (34, 35)


@pytest.mark.parametrize(
    "line",
    [
        "The log line in services/basket/vouchers.py:49 is a problem.",
        "Suggested fix: services/basket/vouchers.py:35 needs >.",
        "Fix: services/basket/vouchers.py:35 needs >.",
        "See services/basket/vouchers.py:35 again.",
    ],
)
def test_a_place_inside_a_sentence_starts_no_finding(line):
    start = "services/basket/vouchers.py:35\n"
    assert len(findings_of(start + line)) == 1


@pytest.mark.parametrize(
    ("line", "severity"),
    [
        ("**Severity:** Important (money)", "important"),
        ("SEVERITY: nit.", "nit"),
        ("Severity: High", "high"),
    ],
)
def test_a_severity_is_read_from_its_first_word(line, severity):
    found = findings_of("vouchers.py:35\n" + line + "\n**Fix:** Use >.")
    assert severity_of(found[0]) == severity
    assert found[0]["fields"]["fix"] == "Use >."


def test_an_answer_without_a_place_has_no_finding():
    assert findings_of("No findings.") == []
    assert findings_of("The file vouchers.py looks good.") == []
    assert review.says_no_findings("**No findings.**\n")
    assert not review.says_no_findings("The file vouchers.py looks good.")


# The change holds the four known problems, and its own tests pass


def test_the_places_of_the_known_problems_are_right():
    texts = {
        "last_day_refused": "today >=",
        "second_voucher": "one voucher only",
        "email_in_log": "customerEmail",
        "no_test_for_minimum": 'v["minimum"]',
    }
    problems = known_problems()
    assert [one["id"] for one in problems] == list(texts)
    for one in problems:
        lines = (CHANGE / one["file"]).read_text("utf-8").splitlines()
        shown = "\n".join(lines[number - 1] for number in one["lines"])
        assert texts[one["id"]] in shown
        assert one["severity"] in SEVERITIES


def test_the_last_day_does_not_count_but_the_comment_says_so():
    vouchers = load_vouchers()
    last_day = vouchers.VOUCHERS["WELCOME10"]["last_day"]
    assert vouchers.discount(Decimal("80.00"), "WELCOME10", last_day) == 0


def test_a_second_voucher_takes_money_off_again():
    vouchers = load_vouchers()
    one = basket()
    vouchers.apply_voucher(one, "DESK25", IN_MAY)
    assert one["total"] == Decimal("150.00")
    vouchers.apply_voucher(one, "DESK25", IN_MAY)
    assert one["total"] == Decimal("112.50")


def test_the_log_line_holds_the_email_address(caplog):
    with caplog.at_level(logging.INFO, logger="basket.vouchers"):
        load_vouchers().apply_voucher(basket(), "WELCOME10", IN_MAY)
    assert "anna@example.com" in caplog.text


def own_tests(module, monkeypatch) -> list:
    """The tests of the change, ready to run against a module."""
    monkeypatch.setitem(sys.modules, "vouchers", module)
    path = CHANGE / CHANGED_FILES[1]
    space: dict = {}
    exec(compile(path.read_text("utf-8"), str(path), "exec"), space)
    return [one for name, one in space.items() if name.startswith("test_")]


def test_no_test_of_the_change_runs_the_branch_of_the_minimum(monkeypatch):
    source = (CHANGE / CHANGED_FILES[0]).read_text(encoding="utf-8")
    branch = '    if total < v["minimum"]:\n        return ZERO\n'
    assert source.count(branch) == 1
    for text in (source, source.replace(branch, "")):
        tests = own_tests(load_vouchers(text), monkeypatch)
        assert len(tests) == 5
        for one in tests:
            one()


@pytest.mark.parametrize(
    "branch",
    [
        "    if v is None:\n        return ZERO\n",
        '    if today >= v["last_day"]:\n        return ZERO\n',
        "    if amount == ZERO:\n        return basket\n",
    ],
)
def test_every_other_branch_of_the_change_has_its_test(branch, monkeypatch):
    source = (CHANGE / CHANGED_FILES[0]).read_text(encoding="utf-8")
    assert source.count(branch) == 1
    tests = own_tests(load_vouchers(source.replace(branch, "")), monkeypatch)
    failed = 0
    for one in tests:
        try:
            one()
        except (AssertionError, TypeError):
            failed += 1
    assert failed >= 1


def test_the_prompt_files_are_the_two_files_of_the_folder():
    folder = review.HERE / "prompts"
    names = sorted(f"prompts/{path.name}" for path in folder.iterdir())
    assert names == sorted(PROMPT_FILES.values())
    assert json.dumps(known_problems())  # plain data
```

### `tests/s10_prompt_precision/test_count_dismissed.py` (exact content)

```python
"""Tests of the count of the dismissed findings."""

from collections import Counter

import pytest

from eshopclaude.s10_prompt_precision.count_dismissed import (
    LABELS,
    LIMIT,
    MIN_DECISIONS,
    above_the_limit,
    count,
    load,
    main,
    report,
    share,
    verdict,
)
from eshopclaude.s10_prompt_precision.review import HERE


def some(category: str, accepted: int, dismissed: int, opened: int = 0):
    """Labeled findings of one category."""
    labels = (
        ["accepted"] * accepted + ["dismissed"] * dismissed
        + ["open"] * opened
    )
    return [{"category": category, "label": label} for label in labels]


def test_the_labeled_file_has_42_findings_with_one_label_each():
    findings = load()
    assert [one["id"] for one in findings] == list(range(1, 43))
    for one in findings:
        assert list(one) == [
            "id", "pull_request", "category", "file", "issue", "label",
        ]
        assert one["label"] in LABELS and one["issue"].endswith(".")
    assert len({one["pull_request"] for one in findings}) == 12
    assert len({one["issue"] for one in findings}) == 42


def test_the_count_per_category_is_right_for_the_labeled_file():
    assert count(load()) == {
        "style": {"accepted": 1, "dismissed": 11, "open": 0},
        "comments": {"accepted": 2, "dismissed": 8, "open": 1},
        "behavior": {"accepted": 8, "dismissed": 1, "open": 1},
        "tests": {"accepted": 4, "dismissed": 1, "open": 0},
        "customer data": {"accepted": 4, "dismissed": 0, "open": 0},
    }
    labels = Counter(one["label"] for one in load())
    assert labels == {"dismissed": 21, "accepted": 19, "open": 2}


def test_two_categories_are_above_the_limit():
    assert above_the_limit(count(load())) == ["style", "comments"]


def test_a_large_category_is_judged_by_its_share():
    counts = count(some("behavior", 20, 6) + some("comments", 1, 5))
    assert counts["behavior"]["dismissed"] > counts["comments"]["dismissed"]
    assert above_the_limit(counts) == ["comments"]


@pytest.mark.parametrize(
    ("accepted", "dismissed", "opened", "expected"),
    [
        (3, 3, 0, "keep"),  # exactly half is not above the limit
        (3, 4, 0, "above the limit"),
        (2, 3, 9, "above the limit"),  # open findings do not count
        (0, 4, 9, "too few decisions"),
        (0, 0, 6, "too few decisions"),
        (0, 5, 0, "above the limit"),
        (5, 0, 0, "keep"),
    ],
)
def test_the_verdict_on_one_category(accepted, dismissed, opened, expected):
    one = count(some("tests", accepted, dismissed, opened))["tests"]
    assert verdict(one) == expected


def test_a_category_without_a_decision_has_the_share_zero():
    assert share({"accepted": 0, "dismissed": 0, "open": 3}) == 0.0


def test_the_report_is_the_one_of_the_readme(capsys):
    assert main() == 0
    printed = capsys.readouterr().out.strip()
    readme = (HERE / "README.md").read_text(encoding="utf-8")
    assert printed in readme
    assert "Without comments and style: 2 of 18 findings" in printed
    assert "3 accepted findings are missing too" in printed
    assert LIMIT == 0.5 and MIN_DECISIONS == 5


def test_the_report_without_a_noisy_category_ends_after_the_table():
    text = report(some("behavior", 9, 1))
    assert text.splitlines()[-1].startswith("behavior")
    assert "Without" not in text


def test_the_accepted_comment_findings_are_the_new_criterion():
    accepted = [
        one["issue"] for one in load()
        if one["category"] == "comments" and one["label"] == "accepted"
    ]
    assert len(accepted) == 2
    for issue in accepted:
        assert issue.startswith("The comment says") and "The code" in issue
```

### `tests/s10_prompt_precision/test_live_run.py` (exact content)

```python
"""Tests of the script of the two live runs, with a prepared answer.

No test here calls a model, and none needs the package anthropic.
"""

import json
from types import SimpleNamespace

import pytest

from eshopclaude.s10_prompt_precision import compare_runs, live_run
from eshopclaude.s10_prompt_precision.review import (
    known_problems,
    review_request,
)

DATE = "2026-01-01T00:00:00Z"
ANSWER = (
    "services/basket/vouchers.py:35\n"
    "Category: comments\n"
    "Severity: important\n"
    "Issue: The last day is refused.\n"
    "Suggested fix: Use > in the place of >=.\n\n"
    "services/basket/vouchers.py:31\n"
    "The name v is short.\n"
)


def prepared(text: str = ANSWER, stop_reason: str = "end_turn"):
    """A stand-in for messages.create, with one prepared answer."""
    requests = []

    def create(**request):
        requests.append(request)
        blocks = [
            SimpleNamespace(type="thinking", thinking="", signature="abc"),
            SimpleNamespace(type="text", text=text),
        ]
        return SimpleNamespace(
            model="a-prepared-model",
            stop_reason=stop_reason,
            content=blocks,
            usage=SimpleNamespace(input_tokens=100, output_tokens=50),
        )

    return create, requests


def make(name: str = "second_prompt", **changes):
    create, requests = prepared(**changes)
    return live_run.make_run(create, name, "0.0.0", DATE), requests


@pytest.mark.parametrize("name", live_run.NAMES)
def test_a_run_sends_the_request_and_keeps_the_answer(name):
    run, requests = make(name)
    assert requests == [review_request(name)] == [run["request"]]
    assert run["answer"] == ANSWER.strip()
    assert "findings" not in run and "checks" not in run  # only raw data
    assert "signature" not in json.dumps(run)


def test_the_checks_count_and_do_not_judge():
    assert live_run.checks_of(ANSWER) == [
        "Check: findings: 2",
        "Check: finding 1: services/basket/vouchers.py:35",
        "Check: finding 2: services/basket/vouchers.py:31",
        "Check: findings that name no line of the change: 0",
        "Check: findings with the severity important or nit: 1",
        "Check: findings with a fix in a field of its own: 1",
    ]


@pytest.mark.parametrize(
    "answer",
    ["services/basket/vouchers.py:99\nX.", "services/basket/items.py:3\nX."],
)
def test_a_place_outside_the_change_is_counted(answer):
    assert "Check: findings that name no line of the change: 1" in (
        live_run.checks_of(answer)
    )


def test_an_answer_that_the_script_cannot_read_is_named():
    (line,) = live_run.checks_of("There are two problems with the dates.")
    assert "reads no finding" in line
    (line,) = live_run.checks_of("No findings.")
    assert "says that there is no finding" in line


@pytest.mark.parametrize(
    "changes",
    [{"stop_reason": "max_tokens"}, {"stop_reason": "refusal"}, {"text": ""}],
)
def test_an_answer_that_is_not_complete_is_not_kept(changes):
    with pytest.raises(live_run.RunFailed, match="second_prompt"):
        make(**changes)


def test_a_run_is_kept_in_two_files(tmp_path):
    run, _ = make()
    text = live_run.keep(run, tmp_path)
    assert (tmp_path / "second_prompt.txt").read_text("utf-8") == text
    kept = json.loads((tmp_path / "second_prompt.json").read_text("utf-8"))
    assert kept == run
    assert text.splitlines()[0].startswith("Live run of ")
    assert "Run: second_prompt, system prompt: prompts/second_review.md" in (
        text
    )
    assert text.splitlines()[-1].startswith("Result: stop_reason=")


def test_without_a_key_the_script_stops(monkeypatch, capsys):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    assert live_run.main() == 1
    assert "ANTHROPIC_API_KEY is not set" in capsys.readouterr().out


# The comparison of two runs, with prepared labels


def label(run, finding, label_, problem=None, reason="A reason."):
    return {
        "run": run, "finding": finding, "label": label_,
        "problem": problem, "reason": reason,
    }


GOOD = [
    label("first_prompt", 1, "accepted", "last_day_refused"),
    label("first_prompt", 2, "dismissed"),
    label("second_prompt", 1, "accepted", "last_day_refused"),
    label("second_prompt", 2, "accepted"),
]


def runs():
    return {name: make(name)[0] for name in live_run.NAMES}


def test_every_finding_needs_one_label():
    assert compare_runs.label_problems(GOOD, runs()) == []
    assert compare_runs.label_problems(GOOD[1:], runs()) == [
        "first_prompt: 2 findings, and labels for [2]"
    ]
    twice = [*GOOD, GOOD[0]]
    assert len(compare_runs.label_problems(twice, runs())) == 1


@pytest.mark.parametrize(
    ("wrong", "text"),
    [
        (label("first_prompt", 1, "maybe"), "no such label"),
        (label("first_prompt", 1, "accepted", "price"), "no such problem"),
        (
            label("first_prompt", 1, "dismissed", "last_day_refused"),
            "false positive",
        ),
        (label("first_prompt", 1, "accepted", None, " "), "no reason"),
    ],
)
def test_a_wrong_label_is_named(wrong, text):
    problems = compare_runs.label_problems([wrong, *GOOD[1:]], runs())
    assert len(problems) == 1 and text in problems[0]


def test_an_answer_that_nobody_can_count_is_a_problem():
    unread = {**runs(), "first_prompt": {"answer": "Two problems."}}
    problems = compare_runs.label_problems(GOOD[2:], unread)
    assert problems == [
        "first_prompt: the script reads no finding in the answer"
    ]


def test_the_comparison_needs_labels_that_fit(tmp_path, monkeypatch, capsys):
    labels = tmp_path / "run_labels.json"
    monkeypatch.setattr(compare_runs, "RUN_LABELS", labels)
    monkeypatch.setattr(compare_runs, "FOLDER", tmp_path)
    assert compare_runs.main() == 1
    assert "Not there yet: run_labels.json" in capsys.readouterr().out
    for name in live_run.NAMES:
        live_run.keep(runs()[name], tmp_path)
    labels.write_text(json.dumps(GOOD[1:]), encoding="utf-8")
    assert compare_runs.main() == 1
    printed = capsys.readouterr().out
    assert "do not fit" in printed and "all findings" not in printed
    labels.write_text(json.dumps(GOOD), encoding="utf-8")
    assert compare_runs.main() == 0
    assert "all findings" in capsys.readouterr().out


def test_the_comparison_counts_each_run():
    lines = compare_runs.compare(GOOD).splitlines()
    assert lines[0].split() == ["first", "prompt", "second", "prompt"]
    rows = {line[:24].strip(): line[24:].split() for line in lines[1:]}
    assert rows["last_day_refused"] == ["found", "found"]
    for one in known_problems()[1:]:
        assert rows[one["id"]] == ["not", "found", "not", "found"]
    assert rows["accepted, not planned"] == ["0", "1"]
    assert rows["dismissed"] == ["1", "0"]
    assert rows["all findings"] == ["2", "2"]
```

## Step A6: build and test

```text
python -m compileall -q src
python -m pytest tests/s10_prompt_precision -q
python -m pytest -q
python -m eshopclaude.s10_prompt_precision.count_dismissed
git status --short
```

The first command prints nothing. The second one ends with `68 passed`, and the third one with `833 passed`. The fourth one prints this table:

```text
42 findings, 40 decided, 21 of them dismissed
The limit: more than 50% dismissed, with 5 decisions or more

category       decided  dismissed  share
style               12         11    92%  #########   above the limit
comments            10          8    80%  ########    above the limit
tests                5          1    20%  ##          keep
behavior             9          1    11%  #           keep
customer data        4          0     0%              too few decisions

Without comments and style: 2 of 18 findings dismissed
The price for that time: 3 accepted findings are missing too
```

The last command shows only two new folders, `src/eshopclaude/s10_prompt_precision/` and `tests/s10_prompt_precision/`, and my two prompt files.

## Step A7: stop

Do not commit, and do not start the live runs. Tell me, in a few lines: the files that you created, the last line of the two test runs, the version of the package `anthropic`, and anything that differs from this prompt. End with this sentence: **"Phase A is done. Make the two live runs now."**

# Phase B: after my two live runs

I start phase B with the words "Read prompts\24_s10-review-prompt.md again and do phase B." Phase A is done: do not repeat it, and do not write its files again. The rules above still hold.

## Step B1: look at the kept runs

The folder `live/s10-review-prompt/` holds four files, a `.txt` and a `.json` file for each run. Read the two text files. Do not change any of the four files. Check three things, and stop and tell me if one does not hold:

1. No file holds anything that looks like a key, or a path of this computer.
2. The first line of both text files names the model `claude-opus-5-6`.
3. The answer of `first_prompt` has 3 findings, and the answer of `second_prompt` has 4.

## Step B2: our labels, and the tests of the kept runs

Create these two files.

### `src/eshopclaude/s10_prompt_precision/run_labels.json` (exact content)

```json
[
  {"run": "first_prompt", "finding": 1, "label": "accepted", "problem": "last_day_refused", "reason": "The comment and the code do not agree, and a customer pays the full price on the last day."},
  {"run": "first_prompt", "finding": 2, "label": "accepted", "problem": "second_voucher", "reason": "A second call takes money off again, against the docstring."},
  {"run": "first_prompt", "finding": 3, "label": "accepted", "problem": "email_in_log", "reason": "The email address of a customer does not belong in a log line."},
  {"run": "second_prompt", "finding": 1, "label": "accepted", "problem": "last_day_refused", "reason": "The comment and the code do not agree, and a customer pays the full price on the last day."},
  {"run": "second_prompt", "finding": 2, "label": "accepted", "problem": "no_test_for_minimum", "reason": "A later change can break this branch, and no test of the change would fail."},
  {"run": "second_prompt", "finding": 3, "label": "accepted", "problem": "second_voucher", "reason": "A second call takes money off again, against the docstring."},
  {"run": "second_prompt", "finding": 4, "label": "accepted", "problem": "email_in_log", "reason": "The email address of a customer does not belong in a log line."}
]
```

### `tests/s10_prompt_precision/test_kept_runs.py` (exact content)

```python
"""Tests of the two kept live runs, and of our labels for them.

They check what the script guarantees, that every finding has its
label, and that the README says about the runs only what they hold.
"""

import json

import pytest

from eshopclaude.s10_prompt_precision import compare_runs, live_run
from eshopclaude.s10_prompt_precision.review import (
    HERE,
    findings_of,
    known_problems,
    review_request,
    severity_of,
)


@pytest.fixture(scope="module")
def runs():
    return {name: compare_runs.load_run(name) for name in live_run.NAMES}


@pytest.mark.parametrize("name", live_run.NAMES)
def test_a_live_run_is_kept_as_it_came(name, runs):
    run = runs[name]
    text = (live_run.FOLDER / f"{name}.txt").read_text(encoding="utf-8")
    assert run["kind"] == "live run" and run["name"] == name
    assert run["command"] == live_run.COMMAND
    assert text == live_run.run_to_text(run)
    assert run["stop_reason"] == "end_turn"
    assert findings_of(run["answer"])


@pytest.mark.parametrize("name", live_run.NAMES)
def test_a_kept_run_used_the_prompt_and_the_change_of_this_folder(
    name, runs
):
    kept = dict(runs[name]["request"])
    now = review_request(name)
    assert kept.pop("model") == runs[name]["model"]
    now.pop("model")  # the variable ANTHROPIC_MODEL can change it
    assert kept == now


def test_both_runs_used_the_same_model(runs):
    assert len({run["model"] for run in runs.values()}) == 1


def test_the_kept_files_hold_no_key_and_no_path():
    for name in live_run.NAMES:
        for ending in ("json", "txt"):
            path = live_run.FOLDER / f"{name}.{ending}"
            text = path.read_text(encoding="utf-8")
            for private in ("sk-ant", "Users\\", "/home/", "/Users/"):
                assert private not in text
            assert "signature" not in text


def test_every_finding_of_both_runs_has_one_label(runs):
    labels = compare_runs.load_labels()
    assert compare_runs.label_problems(labels, runs) == []


def test_a_label_names_a_known_problem_at_its_place(runs):
    places = {one["id"]: one for one in known_problems()}
    for one in compare_runs.load_labels():
        if one["problem"] is None:
            continue
        answer = runs[one["run"]]["answer"]
        finding = findings_of(answer)[one["finding"] - 1]
        known = places[one["problem"]]
        near = [abs(finding["line"] - line) for line in known["lines"]]
        in_the_tests = finding["file"].endswith("test_vouchers.py")
        assert min(near) <= 3 or in_the_tests


def test_the_comparison_is_the_one_of_the_readme(capsys):
    assert compare_runs.main() == 0
    printed = capsys.readouterr().out.rstrip("\n")
    readme = (HERE / "README.md").read_text(encoding="utf-8")
    assert printed in readme


def test_the_labels_are_plain_data():
    text = compare_runs.RUN_LABELS.read_text(encoding="utf-8")
    for one in json.loads(text):
        assert list(one) == ["run", "finding", "label", "problem", "reason"]


def test_the_runs_hold_what_the_readme_says_about_them(runs):
    labels = compare_runs.load_labels()
    assert {one["label"] for one in labels} == {"accepted"}
    named = {
        name: {one["problem"] for one in labels if one["run"] == name}
        for name in live_run.NAMES
    }
    important = {"last_day_refused", "second_voucher", "email_in_log"}
    assert named["first_prompt"] == important
    assert named["second_prompt"] == important | {"no_test_for_minimum"}
    first = findings_of(runs["first_prompt"]["answer"])
    assert [severity_of(one) for one in first] == ["", "", ""]
    severities = {one["id"]: one["severity"] for one in known_problems()}
    second = findings_of(runs["second_prompt"]["answer"])
    labeled = [one for one in labels if one["run"] == "second_prompt"]
    for one, finding in zip(labeled, second, strict=True):
        assert severity_of(finding) == severities[one["problem"]]
        assert {"category", "severity", "issue", "fix"} <= set(
            finding["fields"]
        )
```

## Step B3: the README of the example

In `src/eshopclaude/s10_prompt_precision/README.md`, the line `## What this example does not do` stands one time. Put this new part directly before it, with one empty line between the part and the line:

````markdown
## What the two kept runs show

Both runs are in `live/s10-review-prompt/`. `compare_runs` puts them side by side:

```text
                           first prompt  second prompt
last_day_refused                  found          found
second_voucher                    found          found
email_in_log                      found          found
no_test_for_minimum           not found          found
accepted, not planned                 0              0
dismissed                             0              0
all findings                          3              4
```

- **Both prompts found the three important problems.** On this small change, the model did not need criteria for them.
- **Only the second prompt reported the missing test.** The first prompt asks for findings of high confidence, and it does not name tests. The second one names them, and calls such a finding a `nit`. The kept file does not say why the model left it out in the first run.
- **Only the second prompt gave each finding a category and a severity.** The first answer is three good paragraphs. A person can read them, but a program cannot sort or count them by category.
- **No finding was dismissed, in both runs.** So these runs do not show the noise that the exam guide warns about. The labeled findings above show it, and they are invented.

What we take from it: a vague prompt can work well on one change. But it does not say what the team wants to see, so the model decides that by itself, in each run again.
````

## Step B4: the other README files

1. In the root `README.md`, write `844 passed` in the place of `765 passed`. It stands there one time.
2. In the root `README.md`, add one row at the end of the table "Checkpoints", right after the row of `lab2-team-setup`:

```text
| `s10-review-prompt` | Section 10: a review prompt before and after: two prompts on one change with two kept live runs, a label for every finding, and a count of the dismissed findings per category |
```

3. In the root `README.md`, add one row to the table "Folders", right after the row of `src/eshopclaude/s09_ci_review/`:

```text
| `src/eshopclaude/s10_prompt_precision/` | Section 10: a vague and a precise review prompt, and the count of the dismissed findings. Its own README says how to run it |
```

4. In `prompts/README.md`, add one row at the end of the table, right after the row of `23_main-readme-and-labs.md`:

```text
| `24_s10-review-prompt.md` | `s10-review-prompt` | Section 10: two review prompts, the change that they review, two kept live runs with their labels, and the count of the dismissed findings, with their tests |
```

5. In `live/README.md`, add one row to the table, right after the row of `s09-ci-review/`:

```text
| `s10-review-prompt/` | Section 10: one change, reviewed with a vague prompt and with a precise one | `python -m eshopclaude.s10_prompt_precision.live_run` |
```

## Step B5: build and test

```text
python -m compileall -q src
python -m pytest tests/s10_prompt_precision -q
python -m pytest -q
python -m eshopclaude.s10_prompt_precision.compare_runs
```

The second command ends with `79 passed`, and the third one with `844 passed`. Run the third one as **one command** over the whole suite, and not file by file: with `--basetemp`, when the Windows error of rule 6 comes. The last command prints the table of step B3.

**If a test of the kept runs fails, do not change the kept files, the labels or the test.** Stop, and tell me the name of the test and its error.

## Step B6: keep the output, commit and tag

Create `test-runs/s10-review-prompt.txt` with: the date and time, the output of `python --version`, the version of the package `anthropic`, and the four commands of step B5, each with its exit code and its full output. Keep only the runs that passed, and write no path of this computer: write `"<scratch folder>"` after `--basetemp`.

```text
git add -A
git reset -q -- prompts/25_ce07-which-category.md
git status --short
git commit -m "s10-review-prompt: two review prompts on one change, their two kept live runs with a label for every finding, and the count of the dismissed findings per category"
git tag s10-review-prompt
```

Before the commit, `git status --short` lists the new files of `src/eshopclaude/s10_prompt_precision/` and `tests/s10_prompt_precision/`, the four kept files, `test-runs/s10-review-prompt.txt`, the three changed README files and `prompts/24_s10-review-prompt.md`. The file `prompts/25_ce07-which-category.md` stands there with `??`: it is not part of this commit. Do not push.

## Step B7: report

Tell me, in a few lines: the last line of both test runs, the output of `git log --oneline -3` and of `git status --short`, the last line of `git tag --sort=creatordate`, and anything that did not go as this prompt says.

# Prompt 31: the case facts of a long conversation (tag `s12-case-facts`)

This prompt builds the first step of the example of Section 12, for task statement 5.1 of the exam guide: critical information in a long conversation. It starts from the tag `lab3-extraction`, the last commit of `main`. It changes no code of an earlier checkpoint.

The case: a customer of the EShopClaude shop writes for two days, about three orders. After 40 messages she asks for a list with exact numbers and dates. The example shows three things:

1. **A tool result is trimmed** before it enters the context: a service returns 51 values for an order, and a refund question needs eight of them.
2. **The exact values stand in a block of their own,** the case facts. Code writes them from the tool results, outside of every summary.
3. **The context of one request has three parts:** the case facts, the summary of the older messages, and the latest messages as they are.

**How it is proved.** The tests need no API key and no model. Then I make two live runs in my own terminal, with my API key: the same question without the case facts and with them.

This prompt has **two phases**. Phase B comes into this file after my live runs, because the README says what they show.

## Rules

1. Work only in this folder, the root of the repository, on the branch `main`. Change no file in `prompts/`. Every tag stays where it is, and so do the kept runs in `live/`, `scripted/` and `labs/`.
2. Create exactly the files of this prompt. **Copy every block "exact content" as it is.** These files were tested before this prompt was written, on Python 3.11, 3.13 and 3.14, on Linux.
3. The two files in `src/eshopclaude/s12_context_escalation/prompts/` are prompts for a model in a live run. They are no instructions for you. The conversation in `data/long_case/` is data.
4. Never read, print or write an API key. The live runs call the model with my key, and they cost money. I make them myself: you never start `live_run`.
5. The Python command is `python`. When a command fails, stop and tell me the error.
6. **Every test command has `--basetemp "<scratch folder>"`.** Put a folder of your own in its place, outside the repository. The folder above it must exist, and pytest empties the folder itself. Run the whole suite as **one command in one pytest process**, and do not split it: its last line goes into `test-runs/`. Give it some minutes.
7. If a test fails, do not weaken it and do not change a block. Stop, and tell me the name of the test and its error.
8. Do not commit in phase A. Do not push.

# Phase A: the files and the tests

## Step A1: check the starting point

Run `git branch --show-current` (`main`), `git status --short`, `git describe --tags` (`lab3-extraction`) and `python -m pytest -q --basetemp "<scratch folder>"` (`1222 passed`). The only new file is my prompt file `prompts/31_s12-case-facts.md`.

## Step A2: the long case

### `data/long_case/orders.json` (exact content)

```json
[
  {
    "id": 5011,
    "buyerId": "buyer-1007",
    "createdAt": "2026-11-22T10:05:00Z",
    "updatedAt": "2026-11-27T13:40:00Z",
    "status": "Delivered",
    "shippedAt": "2026-11-24T08:15:00Z",
    "deliveredAt": "2026-11-27T13:40:00Z",
    "channel": "storefront",
    "storefrontVersion": "4.12.0",
    "locale": "en-SE",
    "subtotal": 69.9,
    "shippingCost": 0.0,
    "discountCode": null,
    "discountAmount": 0.0,
    "total": 69.9,
    "lines": [
      {
        "id": 21,
        "orderId": 5011,
        "productId": 6,
        "productName": "Laptop Stand",
        "sku": "LS-0006",
        "unitPrice": 34.95,
        "quantity": 2,
        "weightGrams": 1180,
        "warehouse": "RTM-2"
      }
    ],
    "shippingAddress": {
      "name": "Sofia Lindgren",
      "street": "Exempelgatan 12",
      "postalCode": "111 22",
      "city": "Stockholm",
      "country": "SE"
    },
    "billingAddress": {
      "name": "Sofia Lindgren",
      "street": "Exempelgatan 12",
      "postalCode": "111 22",
      "city": "Stockholm",
      "country": "SE"
    },
    "payment": {
      "method": "card",
      "processor": "sample-pay",
      "authorizationId": "A-90311",
      "capturedAt": "2026-11-22T10:05:00Z"
    },
    "shipment": {
      "carrier": "sample-post",
      "service": "standard",
      "trackingNumber": "SP-88120417",
      "labelId": "L-44017",
      "parcels": 1
    },
    "riskCheck": {
      "score": 0.03,
      "result": "passed",
      "checkedAt": "2026-11-22T10:05:00Z"
    },
    "marketing": {
      "source": "newsletter",
      "campaign": "autumn-desk"
    },
    "audit": {
      "createdBy": "storefront",
      "version": 3,
      "correlationId": "c-5f1e02"
    }
  },
  {
    "id": 5012,
    "buyerId": "buyer-1007",
    "createdAt": "2026-11-28T19:22:00Z",
    "updatedAt": "2026-12-03T09:55:00Z",
    "status": "Delivered",
    "shippedAt": "2026-11-30T07:50:00Z",
    "deliveredAt": "2026-12-03T09:55:00Z",
    "channel": "storefront",
    "storefrontVersion": "4.12.0",
    "locale": "en-SE",
    "subtotal": 249.0,
    "shippingCost": 0.0,
    "discountCode": null,
    "discountAmount": 0.0,
    "total": 249.0,
    "lines": [
      {
        "id": 22,
        "orderId": 5012,
        "productId": 4,
        "productName": "27\" Monitor",
        "sku": "MO-0004",
        "unitPrice": 249.0,
        "quantity": 1,
        "weightGrams": 5400,
        "warehouse": "RTM-2"
      }
    ],
    "shippingAddress": {
      "name": "Sofia Lindgren",
      "street": "Exempelgatan 12",
      "postalCode": "111 22",
      "city": "Stockholm",
      "country": "SE"
    },
    "billingAddress": {
      "name": "Sofia Lindgren",
      "street": "Exempelgatan 12",
      "postalCode": "111 22",
      "city": "Stockholm",
      "country": "SE"
    },
    "payment": {
      "method": "card",
      "processor": "sample-pay",
      "authorizationId": "A-90877",
      "capturedAt": "2026-11-28T19:22:00Z"
    },
    "shipment": {
      "carrier": "sample-post",
      "service": "standard",
      "trackingNumber": "SP-88131902",
      "labelId": "L-44390",
      "parcels": 1
    },
    "riskCheck": {
      "score": 0.05,
      "result": "passed",
      "checkedAt": "2026-11-28T19:22:00Z"
    },
    "marketing": {
      "source": "newsletter",
      "campaign": "black-friday"
    },
    "audit": {
      "createdBy": "storefront",
      "version": 3,
      "correlationId": "c-71ab9c"
    }
  },
  {
    "id": 5013,
    "buyerId": "buyer-1007",
    "createdAt": "2026-12-06T08:47:00Z",
    "updatedAt": "2026-12-06T08:47:00Z",
    "status": "Processing",
    "shippedAt": null,
    "deliveredAt": null,
    "channel": "storefront",
    "storefrontVersion": "4.12.0",
    "locale": "en-SE",
    "subtotal": 179.99,
    "shippingCost": 0.0,
    "discountCode": null,
    "discountAmount": 0.0,
    "total": 179.99,
    "lines": [
      {
        "id": 23,
        "orderId": 5013,
        "productId": 5,
        "productName": "Noise-Cancelling Headphones",
        "sku": "HP-0005",
        "unitPrice": 179.99,
        "quantity": 1,
        "weightGrams": 410,
        "warehouse": "RTM-2"
      }
    ],
    "shippingAddress": {
      "name": "Sofia Lindgren",
      "street": "Exempelgatan 12",
      "postalCode": "111 22",
      "city": "Stockholm",
      "country": "SE"
    },
    "billingAddress": {
      "name": "Sofia Lindgren",
      "street": "Exempelgatan 12",
      "postalCode": "111 22",
      "city": "Stockholm",
      "country": "SE"
    },
    "payment": {
      "method": "card",
      "processor": "sample-pay",
      "authorizationId": "A-91240",
      "capturedAt": "2026-12-06T08:47:00Z"
    },
    "shipment": {
      "carrier": "sample-post",
      "service": "standard",
      "trackingNumber": null,
      "labelId": null,
      "parcels": 0
    },
    "riskCheck": {
      "score": 0.02,
      "result": "passed",
      "checkedAt": "2026-12-06T08:47:00Z"
    },
    "marketing": {
      "source": "newsletter",
      "campaign": "december-gifts"
    },
    "audit": {
      "createdBy": "storefront",
      "version": 1,
      "correlationId": "c-9d03e7"
    }
  }
]
```

### `data/long_case/conversation.json` (exact content)

```json
[
  {"day": "2026-12-07"},
  {"customer": "Hi, I am Sofia Lindgren, sofia.lindgren@example.com. One of the laptop stands from my first order is bent."},
  {"call": {"tool": "get_customer", "input": {"email": "sofia.lindgren@example.com"}}},
  {"call": {"tool": "lookup_order", "input": {"order_id": 5011}}},
  {"agent": "Thank you, Sofia. I found the order with the two stands. Can the bent one still hold a laptop?"},
  {"customer": "No, the laptop slides off. I would like my money back for this one. The other one is fine."},
  {"call": {"tool": "process_refund", "input": {"order_id": 5011, "amount": 34.95, "reason": "one of two laptop stands arrived bent"}}},
  {"agent": "Of course. The refund for one stand is booked, 34.95 dollars. The money is back on your card by 14 December 2026, and you do not need to send the stand back."},
  {"customer": "Perfect. Can I get my invoices in Swedish?"},
  {"agent": "Not yet. Our invoices are in English and in German."},
  {"customer": "Then English is fine. I also get your newsletter two times, at two addresses."},
  {"agent": "You can stop one of them with the last link in the mail. The other address stays on the list."},
  {"customer": "I will do that. My newsletter had a voucher of 10 dollars. Can I still use it?"},
  {"agent": "Yes, for your next order. It is valid until the end of January."},
  {"customer": "Thanks! I must go now. I will write again tomorrow, about my second order."},
  {"agent": "You are welcome, Sofia. This chat stays open, so you can go on right here."},
  {"day": "2026-12-08"},
  {"customer": "Hello again. The monitor that I bought is cheaper in your shop today. It is 219 dollars now."},
  {"call": {"tool": "lookup_order", "input": {"order_id": 5012}}},
  {"call": {"tool": "get_price", "input": {"product": "27\" Monitor"}}},
  {"agent": "You are right. You paid 249.00 dollars, and it costs 219.00 dollars now, within 14 days after your order. So you get the difference back. Shall I book it?"},
  {"customer": "Yes, please."},
  {"call": {"tool": "process_refund", "input": {"order_id": 5012, "amount": 30.00, "reason": "the price dropped within 14 days after the order"}}},
  {"agent": "Done. You get 30.00 dollars back, by 15 December 2026."},
  {"customer": "Thank you, that was fast. How long is the chat open in the evening?"},
  {"agent": "Until 10 in the evening, also at the weekend."},
  {"customer": "And where are the headphones from my third order? They are a present, and I need them before 19 December."},
  {"call": {"tool": "lookup_order", "input": {"order_id": 5013}}},
  {"call": {"tool": "note_expectation", "input": {"order_id": 5013, "expects": "the parcel, a present,", "before": "2026-12-19"}}},
  {"agent": "The order is still in our warehouse. I wrote your day down. I cannot promise it, but our team sees it now."},
  {"customer": "Do you wrap presents too?"},
  {"agent": "Not at the moment, I am sorry. The parcel is plain, and it shows no price on the outside."},
  {"customer": "That is all right. I have paper at home."},
  {"agent": "Then everything is ready for the day. Can I do anything else for you?"}
]
```

## Step A3: the code

### `src/eshopclaude/s12_context_escalation/__init__.py` (exact content)

```python
"""Section 12: the context of a long conversation, and when to escalate."""
```

### `src/eshopclaude/s12_context_escalation/order_fields.py` (exact content)

```python
"""Trim an order before it enters the context.

The ordering service returns everything that it knows about an order:
addresses, the payment, the parcel, the marketing campaign. A refund
question needs six fields. What we leave out here, no later request
carries along, and no address of a customer stands in the context.
"""

from typing import Any

RETURN_FIELDS = (
    "id", "status", "createdAt", "deliveredAt", "total", "lines"
)
LINE_FIELDS = ("productName", "unitPrice", "quantity")


def trim_order(order: dict[str, Any]) -> dict[str, Any]:
    """The six fields that a question about a refund needs."""
    trimmed = {field: order[field] for field in RETURN_FIELDS}
    trimmed["lines"] = [
        {field: line[field] for field in LINE_FIELDS}
        for line in order["lines"]
    ]
    return trimmed


def count_values(data: Any) -> int:
    """How many single values a record holds, also in its inner parts."""
    if isinstance(data, dict):
        return sum(count_values(value) for value in data.values())
    if isinstance(data, list):
        return sum(count_values(value) for value in data)
    return 1
```

### `src/eshopclaude/s12_context_escalation/case_facts.py` (exact content)

```python
"""The case facts: exact values, outside the summary.

A summary is written by a model, again and again, and each time it can
lose a number or a date. So our code keeps these values itself. It
takes them from the tool results, and no summary rewrites them. There
is one entry for each order, so the facts of one issue never mix with
those of another.

One line has another source: what the customer expects. No service
knows it. The model reads it in the message, and gives it to the tool
note_expectation one time.
"""

from datetime import date, datetime
from typing import Any

APPROVED = "Approved"


def day(value: str) -> str:
    """2026-12-07, with or without a time, as 7 December 2026."""
    found = datetime.fromisoformat(value.replace("Z", "+00:00"))
    return f"{found.day} {found:%B} {found.year}"


def money(amount: float) -> str:
    """An amount with two digits, as the refund policy counts it."""
    return f"{amount:.2f} dollars"


class CaseFacts:
    """What must stay exact for the whole conversation."""

    def __init__(self) -> None:
        self.customer = ""
        self.orders: dict[int, dict[str, Any]] = {}
        self.refunds: dict[int, dict[str, dict[str, Any]]] = {}
        self.expectations: dict[int, dict[str, Any]] = {}

    def add(self, tool: str, result: dict[str, Any]) -> None:
        """Take the facts from one tool result. Other tools add none."""
        if tool == "get_customer" and result["found"]:
            self.customer = f"{result['name']}, {result['buyerId']}"
        elif tool == "lookup_order":
            # the newest lookup counts: a status can change
            self.orders[result["id"]] = result
        elif tool == "process_refund" and result["status"] == APPROVED:
            booked = self.refunds.setdefault(result["orderId"], {})
            booked[result["refundId"]] = result
        elif tool == "note_expectation":
            self.expectations[result["orderId"]] = result

    def order_lines(self, order_id: int) -> list[str]:
        """The entry of one order."""
        lines = [f"## Order {order_id}"]
        order = self.orders.get(order_id)
        if order:
            lines.append(f"- ordered: {day(order['createdAt'])}")
            # the total of the service: it knows a discount, and we do not
            what = ", ".join(
                f"{one['quantity']} x {one['productName']}"
                for one in order["lines"]
            )
            lines.append(f"- paid: {money(order['total'])} for {what}")
            lines.append(f"- status: {order['status']}")
            if order["deliveredAt"]:
                lines.append(f"- delivered: {day(order['deliveredAt'])}")
        for refund in self.refunds.get(order_id, {}).values():
            lines.append(
                f"- refund {refund['refundId']}: {money(refund['amount'])}, "
                f"back by {day(refund['moneyBackBy'])}"
            )
        if order_id in self.expectations:
            wish = self.expectations[order_id]
            lines.append(
                f"- the customer expects: {wish['expects']} "
                f"before {day(wish['before'])}"
            )
        return lines

    def to_text(self) -> str:
        """The block, as it stands in every request."""
        customer = self.customer or "not verified"
        lines = ["# Case facts", f"Customer: {customer}"]
        numbers = {*self.orders, *self.refunds, *self.expectations}
        for order_id in sorted(numbers):
            lines += ["", *self.order_lines(order_id)]
        return "\n".join(lines)


def money_back_by(booked: date, days: int) -> date:
    """The day until which a refund is back on the card."""
    return date.fromordinal(booked.toordinal() + days)
```

### `src/eshopclaude/s12_context_escalation/long_case.py` (exact content)

```python
"""A long support conversation, replayed from data/long_case/.

We wrote the words of the customer and of the agent. The tool results
are made here: each call of the conversation runs against the sample
orders. So the history has the shape of the Messages API, and the case
facts come from the same results that the model sees.
"""

import json
from dataclasses import dataclass, field
from datetime import date
from typing import Any

from eshopclaude.s12_context_escalation.case_facts import (
    APPROVED,
    CaseFacts,
    money_back_by,
)
from eshopclaude.s12_context_escalation.order_fields import trim_order
from eshopclaude.shop_data import DATA_DIR

FOLDER = DATA_DIR / "long_case"
CUSTOMER = {
    "found": True,
    "buyerId": "buyer-1007",
    "name": "Sofia Lindgren",
    "orderIds": [5011, 5012, 5013],
}
# The price on the second day of this case. The catalog in data/ still
# has the price of the order, 249.00 dollars.
PRICE_NOW = {'27" Monitor': 219.00}
DAYS_TO_PAY_BACK = 7  # of this sample case, and no rule of the policy
QUESTION = (
    "One last thing. My employer pays me back for these orders, and "
    "accounting wants a list. For each of my orders, please write: the "
    "order number, the day of the order, what I paid, what I get back, "
    "and by which day. And write down the day for the present once more."
)


def full_orders() -> dict[int, dict[str, Any]]:
    """The orders as the ordering service returns them."""
    path = FOLDER / "orders.json"
    orders = json.loads(path.read_text(encoding="utf-8"))
    return {order["id"]: order for order in orders}


def run_tool(
    tool: str, given: dict[str, Any], today: date, trimmed: bool = True
) -> dict[str, Any]:
    """One tool call of the conversation, on the sample data."""
    if tool == "get_customer":
        return dict(CUSTOMER)
    if tool == "lookup_order":
        order = full_orders()[given["order_id"]]
        return trim_order(order) if trimmed else order
    if tool == "get_price":
        product = given["product"]
        return {"productName": product, "price": PRICE_NOW[product]}
    if tool == "process_refund":
        return {
            "refundId": f"R-{given['order_id']}-1",
            "orderId": given["order_id"],
            "status": APPROVED,
            "amount": given["amount"],
            "moneyBackBy": money_back_by(today, DAYS_TO_PAY_BACK).isoformat(),
        }
    if tool == "note_expectation":
        # The customer said it, and no service knows it. The model reads
        # it in the message and calls this tool, which writes it down.
        return {
            "orderId": given["order_id"],
            "expects": given["expects"],
            "before": given["before"],
        }
    raise ValueError(f"Unknown tool: {tool}")


@dataclass
class LongCase:
    """The conversation so far: its history, and its facts."""

    messages: list[dict[str, Any]] = field(default_factory=list)
    facts: CaseFacts = field(default_factory=CaseFacts)


def replay(trimmed: bool = True) -> LongCase:
    """Build the history in the shape of the API, with its tool results."""
    path = FOLDER / "conversation.json"
    case = LongCase()
    today = date.min
    for number, event in enumerate(json.loads(path.read_text("utf-8"))):
        if "day" in event:
            today = date.fromisoformat(event["day"])
        elif "customer" in event:
            case.messages.append(
                {"role": "user", "content": event["customer"]}
            )
        elif "agent" in event:
            case.messages.append(
                {"role": "assistant", "content": event["agent"]}
            )
        else:
            tool, given = event["call"]["tool"], event["call"]["input"]
            result = run_tool(tool, given, today, trimmed)
            case.facts.add(tool, result)
            call_id = f"toolu_long_case_{number:02d}"
            case.messages += [
                {"role": "assistant", "content": [{
                    "type": "tool_use", "id": call_id,
                    "name": tool, "input": given,
                }]},
                {"role": "user", "content": [{
                    "type": "tool_result", "tool_use_id": call_id,
                    "content": json.dumps(result, ensure_ascii=False),
                }]},
            ]
    return case
```

### `src/eshopclaude/s12_context_escalation/prompts/support.md` (exact content)

```markdown
You are the support agent of the EShopClaude shop. The customer is verified.

Answer from what stands in this conversation, and from nothing else. Never guess an order number, an amount or a date. When a value is missing, say which one is missing.

Write an amount like 12.50 dollars, and a date like 3 May 2026. Answer in plain text, with no table and no bold text. Today is 8 December 2026.
```

### `src/eshopclaude/s12_context_escalation/prompts/summary.md` (exact content)

```markdown
You keep the summary of one support conversation of the EShopClaude shop.

You get the summary so far and the next messages. Write the summary again, so that it covers both. Another support agent continues the conversation from it.

Use at most 80 words, in plain sentences. Answer with the summary only.
```

### `src/eshopclaude/s12_context_escalation/context_builder.py` (exact content)

```python
"""Build the context of one request: facts, summary, latest messages.

The Messages API keeps no history: what a request does not hold, the
model does not know. The complete history would hold everything, and it
grows with every message. So the older messages become a summary, the
latest ones stay as they are, and the case facts stand outside both.
"""

from pathlib import Path
from typing import Any

from eshopclaude.s12_context_escalation.case_facts import CaseFacts
from eshopclaude.settings import MODEL

HERE = Path(__file__).resolve().parent
MAX_TOKENS = 16000  # the thinking of the model counts toward this limit
AT_MOST = 6  # how many of the latest messages stay as they are
ROUND = 12  # so many older messages go into the summary at a time
SUMMARY_HEAD = "# Summary of the earlier conversation"
LATEST_HEAD = "# The latest messages"

Message = dict[str, Any]


def prompt(name: str) -> str:
    """One prompt file of this example."""
    return (HERE / "prompts" / f"{name}.md").read_text(encoding="utf-8")


def from_the_customer(message: Message) -> bool:
    """True for words of the customer, and not for a tool result."""
    return message["role"] == "user" and isinstance(message["content"], str)


def split_history(
    messages: list[Message], at_most: int = AT_MOST
) -> tuple[list[Message], list[Message]]:
    """The older messages, and the latest ones.

    The window starts with words of the customer. If it started with a
    tool result, the call of this result would be cut off, and the API
    refuses such a request.
    """
    start = max(len(messages) - at_most, 0)
    while start < len(messages) and not from_the_customer(messages[start]):
        start += 1
    return messages[:start], messages[start:]


def as_lines(messages: list[Message]) -> str:
    """Messages as plain lines, for the request that sums them up."""
    lines = []
    for message in messages:
        if isinstance(message["content"], str):
            who = "Customer" if message["role"] == "user" else "Agent"
            lines.append(f"{who}: {message['content']}")
            continue
        for block in message["content"]:
            if block["type"] == "tool_use":
                lines.append(f"Tool call: {block['name']} {block['input']}")
            elif block["type"] == "tool_result":
                lines.append(f"Tool result: {block['content']}")
    return "\n".join(lines)


def summary_request(summary: str, messages: list[Message]) -> dict[str, Any]:
    """The request that puts the next messages into the summary."""
    return {
        "model": MODEL,
        "max_tokens": MAX_TOKENS,
        "system": prompt("summary"),
        "messages": [{"role": "user", "content": (
            f"<summary_so_far>\n{summary or 'none yet'}\n</summary_so_far>\n\n"
            f"<next_messages>\n{as_lines(messages)}\n</next_messages>"
        )}],
    }


def build_request(
    facts: CaseFacts | None, summary: str, latest: list[Message], question: str
) -> dict[str, Any]:
    """The request that answers the customer.

    The case facts come first, then the summary, then the latest
    messages. With facts=None the block is left out, and nothing else
    changes.
    """
    parts = [facts.to_text()] if facts else []
    parts += [f"{SUMMARY_HEAD}\n{summary}", LATEST_HEAD]
    head = {"type": "text", "text": "\n\n".join(parts)}
    messages = [*latest, {"role": "user", "content": question}]
    first = {"type": "text", "text": messages[0]["content"]}
    return {
        "model": MODEL,
        "max_tokens": MAX_TOKENS,
        "system": prompt("support"),
        "messages": [
            {"role": "user", "content": [head, first]}, *messages[1:]
        ],
    }
```

### `src/eshopclaude/s12_context_escalation/demo.py` (exact content)

```python
"""Show the parts of the context, without a model.

Start it with: python -m eshopclaude.s12_context_escalation.demo
It prints an order before and after the trim, the block with the case
facts, and the window with the latest messages.
"""

import json
import sys

from eshopclaude.s12_context_escalation.context_builder import split_history
from eshopclaude.s12_context_escalation.long_case import full_orders, replay
from eshopclaude.s12_context_escalation.order_fields import (
    count_values,
    trim_order,
)


def report() -> list[str]:
    """The lines of the demo."""
    order = full_orders()[5011]
    trimmed = trim_order(order)
    case = replay()
    older, latest = split_history(case.messages)
    size = {
        name: len(json.dumps(replay(kind).messages))
        for name, kind in (("full", False), ("trimmed", True))
    }
    return [
        "Order 5011",
        f"  from the service: {count_values(order)} values, "
        f"{len(json.dumps(order))} characters",
        f"  in the context:   {count_values(trimmed)} values, "
        f"{len(json.dumps(trimmed))} characters",
        f"  {json.dumps(trimmed)}",
        "",
        case.facts.to_text(),
        "",
        f"The conversation: {len(case.messages)} messages",
        f"  with full tool results:    {size['full']} characters",
        f"  with trimmed tool results: {size['trimmed']} characters",
        f"  into the summary: messages 1 to {len(older)}",
        f"  as they are:      messages {len(older) + 1} "
        f"to {len(case.messages)}",
        f"  the window starts with: {latest[0]['content']}",
    ]


if __name__ == "__main__":
    print("\n".join(report()))
    sys.exit(0)
```

### `src/eshopclaude/s12_context_escalation/compare_runs.py` (exact content)

```python
"""Which exact facts of the case stand in the two kept answers.

Start it with: python -m eshopclaude.s12_context_escalation.compare_runs
No model is called. The customer asks for a list with 14 exact values.
The table says for each of them if it stands in the last summary, in the
answer without the case facts, and in the answer with them. The check
looks for the value only. A person reads if it stands at the right order.
"""

import json
import re
import sys
from datetime import date
from pathlib import Path
from typing import Any

from eshopclaude.s12_context_escalation.long_case import full_orders, replay

FOLDER = Path(__file__).resolve().parents[3] / "live" / "s12-case-facts"
RUNS = ("without_facts", "with_facts")
AMOUNT = re.compile(r"(?<![\d.,])\d{1,3}(?:,\d{3})*\.\d{2}(?!\d)")


def asked_facts() -> dict[str, str]:
    """The 14 values that the question asks for, from the tool results."""
    facts = replay().facts
    asked = {}
    for number, order in facts.orders.items():
        asked[f"{number}: order number"] = str(number)
        asked[f"{number}: ordered"] = order["createdAt"][:10]
        asked[f"{number}: paid"] = f"{order['total']:.2f}"
        for refund in facts.refunds.get(number, {}).values():
            asked[f"{number}: money back"] = f"{refund['amount']:.2f}"
            asked[f"{number}: back by"] = refund["moneyBackBy"]
        if number in facts.expectations:
            wish = facts.expectations[number]
            asked[f"{number}: needed before"] = wish["before"]
    return asked


def ways_to_write(value: str) -> list[str]:
    """Patterns for one value: a date and an amount have several forms."""
    if re.fullmatch(r"\d{4}-\d{2}-\d{2}", value):
        found = date.fromisoformat(value)
        month = f"{found:%b}(?:{f'{found:%B}'[3:]})?"  # Nov or November
        return [value, f"{found.day} {month}", f"{month} {found.day}"]
    ways = [re.escape(value)]
    if value.endswith(".00"):
        # 30 dollars is the same amount, and "30 days" is none
        whole = value[:-3]
        ways += [f"{whole} (?:dollars|USD)", f"(?:[$]|USD) ?{whole}"]
    return ways


def stands_in(value: str, text: str) -> bool:
    """True when the text holds this value as a whole."""
    return any(
        re.search(rf"(?<![\d.,])(?:{way})(?!\d|[.,]\d)", text)
        for way in ways_to_write(value)
    )


def other_amounts(text: str) -> list[str]:
    """Amounts of an answer that stand nowhere in the case."""
    known = set(asked_facts().values()) | {"219.00", "10.00"}
    for order in full_orders().values():
        known |= {f"{one['unitPrice']:.2f}" for one in order["lines"]}
    return [
        found for found in dict.fromkeys(AMOUNT.findall(text))
        if found.replace(",", "") not in known
    ]


def load_run(name: str, folder: Path) -> dict[str, Any]:
    """One kept run."""
    return json.loads((folder / f"{name}.json").read_text(encoding="utf-8"))


def table(runs: dict[str, dict[str, Any]]) -> list[str]:
    """One row for each value, and the counts under them."""
    texts = {
        "last summary": runs["without_facts"]["summaries"][-1]["text"],
        "without facts": runs["without_facts"]["answer"],
        "with facts": runs["with_facts"]["answer"],
    }
    asked = asked_facts()
    lines = [
        f"{'fact':<24}{'value':<13}" + "".join(f"{one:<15}" for one in texts)
    ]
    for name, value in asked.items():
        cells = [
            "yes" if stands_in(value, text) else "-" for text in texts.values()
        ]
        lines.append(
            f"{name:<24}{value:<13}" + "".join(f"{one:<15}" for one in cells)
        )
    counts = [
        f"{sum(stands_in(one, text) for one in asked.values())} of {len(asked)}"
        for text in texts.values()
    ]
    lines.append(f"{'together':<37}" + "".join(f"{one:<15}" for one in counts))
    return [line.rstrip() for line in lines]


def main() -> int:
    """Print the table."""
    try:
        runs = {name: load_run(name, FOLDER) for name in RUNS}
    except FileNotFoundError:
        print("A kept run is missing in live/s12-case-facts/.")
        return 1
    print("\n".join(table(runs)))
    for name, run in runs.items():
        found = other_amounts(run["answer"])
        print(
            f"{name}: amounts that the case does not have: "
            f"{', '.join(found) or 'none'}"
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())
```

### `src/eshopclaude/s12_context_escalation/live_run.py` (exact content)

```python
"""Live runs: the same question, without the case facts and with them.

Start the two runs in this order:
  python -m eshopclaude.s12_context_escalation.live_run without_facts
  python -m eshopclaude.s12_context_escalation.live_run with_facts
They need an API key and the package anthropic, the Client SDK, and
they cost a little money. The variable ANTHROPIC_MODEL sets another
model.

The first run counts some tokens, which is free. Then it sends four
requests: a model writes the summary of the older messages in three
rounds, and then it answers the question. The second run takes the
kept summary of the first one, and sends one request. So the two last
requests differ in one thing only: the block with the case facts.

The kept files are in live/s12-case-facts/.
"""

import json
import os
import platform
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

from eshopclaude.s03_agentic_loops.live_loop import NO_KEY, NO_PACKAGE
from eshopclaude.s12_context_escalation.compare_runs import (
    FOLDER,
    RUNS,
    asked_facts,
    load_run,
    other_amounts,
    stands_in,
)
from eshopclaude.s12_context_escalation.context_builder import (
    ROUND,
    build_request,
    split_history,
    summary_request,
)
from eshopclaude.s12_context_escalation.long_case import QUESTION, replay
from eshopclaude.settings import MODEL

COMMAND = "python -m eshopclaude.s12_context_escalation.live_run"
Create = Callable[..., Any]


class RunFailed(Exception):
    """An answer is not complete, so nothing of the run is kept."""


def ask(create_message: Create, request: dict[str, Any]) -> dict[str, Any]:
    """Send one request, and keep the text of its answer."""
    response = create_message(**request)
    text = "\n".join(
        one.text for one in response.content if one.type == "text"
    ).strip()
    if response.stop_reason != "end_turn" or not text:
        raise RunFailed(f"The stop reason is {response.stop_reason}.")
    return {
        "model": response.model,
        "text": text,
        "input_tokens": response.usage.input_tokens,
        "output_tokens": response.usage.output_tokens,
    }


def write_summaries(
    create_message: Create, older: list[dict[str, Any]]
) -> list[dict[str, Any]]:
    """Put the older messages into one summary, round after round."""
    rounds: list[dict[str, Any]] = []
    for start in range(0, len(older), ROUND):
        part = older[start:start + ROUND]
        print(f"Summary, round {len(rounds) + 1} ...", flush=True)
        so_far = rounds[-1]["text"] if rounds else ""
        answer = ask(create_message, summary_request(so_far, part))
        rounds.append({
            "messages": f"{start + 1} to {start + len(part)}",
            "words": len(answer["text"].split()),
            **answer,
        })
    return rounds


def make_run(
    create_message: Create,
    name: str,
    summaries: list[dict[str, Any]] | None,
    sdk: str,
    date: str,
) -> dict[str, Any]:
    """Answer the question once. Without summaries, write them first."""
    case = replay()
    older, latest = split_history(case.messages)
    if summaries is None:
        summaries = write_summaries(create_message, older)
    facts = case.facts if name == "with_facts" else None
    request = build_request(facts, summaries[-1]["text"], latest, QUESTION)
    print("The question of the customer ...", flush=True)
    answer = ask(create_message, request)
    return {
        "kind": "live run",
        "date": date,
        "command": f"{COMMAND} {name}",
        "python": platform.python_version(),
        "sdk": sdk,
        "asked_model": MODEL,
        "model": answer["model"],
        "summaries": summaries,
        "context": request["messages"][0]["content"][0]["text"],
        "latest_messages": len(latest),
        "question": QUESTION,
        "answer": answer["text"],
        "input_tokens": answer["input_tokens"],
        "output_tokens": answer["output_tokens"],
    }


def count_sizes(count_tokens: Create) -> dict[str, int]:
    """The size of the parts in tokens. Counting tokens is free."""
    sizes = {}
    for name, trimmed in (("full", False), ("trimmed", True)):
        case = replay(trimmed)
        result = next(
            message for message in case.messages
            if not isinstance(message["content"], str)
            and '"lines"' in str(message["content"][0].get("content"))
        )
        order = result["content"][0]["content"]
        for part, text in (
            (f"order_{name}", order),
            (f"history_{name}", json.dumps(case.messages)),
        ):
            counted = count_tokens(
                model=MODEL, messages=[{"role": "user", "content": text}]
            )
            sizes[part] = counted.input_tokens
    return sizes


def run_to_text(run: dict[str, Any]) -> str:
    """The run for a reader."""
    lines = [
        f"Live run of {run['date']}, model {run['model']}, "
        f"anthropic {run['sdk']}",
        "A real model answered the last question of a long case. "
        "Kept as it came.",
        f"Command: {run['command']}",
    ]
    if run["command"].endswith("with_facts"):
        lines.append("The summary is the kept one of the run without_facts.")
    if "sizes" in run:
        sizes = ", ".join(f"{one}={n}" for one, n in run["sizes"].items())
        lines.append(f"Sizes in tokens: {sizes}")
    for number, one in enumerate(run["summaries"], start=1):
        lines += [
            "", f"--- Summary, round {number}: messages {one['messages']}, "
            f"{one['words']} words", one["text"],
        ]
    lines += [
        "", "--- What stands before the latest messages", run["context"],
        "", f"--- Then the latest {run['latest_messages']} messages, "
        "and the question", run["question"],
        "", f"--- The answer: input_tokens={run['input_tokens']}, "
        f"output_tokens={run['output_tokens']}", run["answer"],
    ]
    return "\n".join(lines) + "\n"


def keep(run: dict[str, Any], name: str, folder: Path) -> str:
    """Write the two files of a run, and return its text."""
    text = run_to_text(run)
    folder.mkdir(parents=True, exist_ok=True)
    (folder / f"{name}.json").write_text(
        json.dumps(run, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    (folder / f"{name}.txt").write_text(text, encoding="utf-8")
    return text


def check_of(run: dict[str, Any]) -> list[str]:
    """What the code can count. It is counted anew, and not kept."""
    asked = asked_facts()
    missing = [
        name for name, value in asked.items()
        if not stands_in(value, run["answer"])
    ]
    others = other_amounts(run["answer"])
    return [
        f"Check: {len(asked) - len(missing)} of {len(asked)} exact values "
        "stand in the answer",
        f"Check: missing: {', '.join(missing) or 'none'}",
        "Check: amounts that the case does not have: "
        f"{', '.join(others) or 'none'}",
    ]


def kept_summaries(folder: Path) -> list[dict[str, Any]]:
    """The summaries of the first run, written by the same model."""
    try:
        first = load_run("without_facts", folder)
    except FileNotFoundError:
        raise RunFailed("Make the run without_facts first.") from None
    if first["asked_model"] != MODEL:
        raise RunFailed(
            f"The run without_facts asked {first['asked_model']}, and this "
            f"one asks {MODEL}. Use the same model for both."
        )
    return first["summaries"]


def main(arguments: list[str]) -> int:
    """Make one run, and keep it when every answer is complete."""
    # a terminal that cannot show a sign of the answer prints "?"
    sys.stdout.reconfigure(errors="replace")  # type: ignore[union-attr]
    if len(arguments) != 1 or arguments[0] not in RUNS:
        print(f"Name one run: {' or '.join(RUNS)}")
        return 2
    name = arguments[0]
    if not os.environ.get("ANTHROPIC_API_KEY"):
        print(NO_KEY)
        return 1
    try:
        import anthropic
    except ImportError:
        print(NO_PACKAGE)
        return 1
    client = anthropic.Anthropic()  # reads ANTHROPIC_API_KEY
    date = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    print(f"Run: {name}, model: {MODEL}")
    try:
        if name == "with_facts":
            summaries, sizes = kept_summaries(FOLDER), {}
        else:
            # free, and first: a wrong key fails before a request costs money
            sizes = count_sizes(client.messages.count_tokens)
            summaries = None
        run = make_run(
            client.messages.create, name, summaries,
            anthropic.__version__, date,
        )
    except (anthropic.APIError, RunFailed) as error:
        print(f"The run failed, and nothing was kept. {error}")
        return 1
    if sizes:
        run["sizes"] = sizes
    print()
    print(keep(run, name, FOLDER))
    print("\n".join(check_of(run)))
    print(f"Kept: live/s12-case-facts/{name}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
```

## Step A4: the tests

### `tests/s12_context_escalation/prepared_responses.json` (exact content)

```json
[
  {
    "id": "msg_prepared_1", "type": "message", "role": "assistant",
    "model": "a-prepared-model",
    "content": [
      {"type": "thinking"},
      {"type": "text", "text": "Sofia Lindgren had a bent laptop stand from order 5011. Her refund is booked."}
    ],
    "stop_reason": "end_turn", "stop_sequence": null,
    "usage": {"input_tokens": 500, "output_tokens": 40}
  },
  {
    "id": "msg_prepared_2", "type": "message", "role": "assistant",
    "model": "a-prepared-model",
    "content": [
      {"type": "text", "text": "Sofia Lindgren got a refund for a bent laptop stand from order 5011. She asked about invoices, the newsletter and a voucher. A monitor became cheaper."}
    ],
    "stop_reason": "end_turn", "stop_sequence": null,
    "usage": {"input_tokens": 510, "output_tokens": 41}
  },
  {
    "id": "msg_prepared_3", "type": "message", "role": "assistant",
    "model": "a-prepared-model",
    "content": [
      {"type": "text", "text": "Sofia Lindgren got two refunds, for a laptop stand and for a monitor. Her headphones are a present for later in December."}
    ],
    "stop_reason": "end_turn", "stop_sequence": null,
    "usage": {"input_tokens": 520, "output_tokens": 42}
  },
  {
    "id": "msg_prepared_4", "type": "message", "role": "assistant",
    "model": "a-prepared-model",
    "content": [
      {"type": "text", "text": "I know two refunds, for a laptop stand and for a monitor. The order numbers, the days and the amounts are missing here."}
    ],
    "stop_reason": "end_turn", "stop_sequence": null,
    "usage": {"input_tokens": 530, "output_tokens": 43}
  },
  {
    "id": "msg_prepared_5", "type": "message", "role": "assistant",
    "model": "a-prepared-model",
    "content": [
      {"type": "text", "text": "Order 5011: ordered on 22 November 2026, paid 69.90 dollars, 34.95 dollars back by 14 December 2026.\nOrder 5012: ordered on 28 November 2026, paid 249.00 dollars, 30.00 dollars back by 15 December 2026.\nOrder 5013: ordered on 6 December 2026, paid 179.99 dollars, nothing back. You need the present before 19 December 2026."}
    ],
    "stop_reason": "end_turn", "stop_sequence": null,
    "usage": {"input_tokens": 900, "output_tokens": 150}
  }
]
```

### `tests/s12_context_escalation/test_case_facts.py` (exact content)

```python
"""Tests of the trim, of the case facts and of the long case."""

import json
from datetime import date
from pathlib import Path

import pytest

from eshopclaude.s12_context_escalation import demo, long_case
from eshopclaude.s12_context_escalation.case_facts import CaseFacts, day
from eshopclaude.s12_context_escalation.order_fields import (
    RETURN_FIELDS,
    count_values,
    trim_order,
)
from eshopclaude.shop_data import load_customers, load_orders, load_products


def order(status="Processing", delivered=None, number=7001):
    """A trimmed order."""
    return {
        "id": number, "status": status,
        "createdAt": "2026-12-01T08:00:00Z", "deliveredAt": delivered,
        "total": 39.8, "lines": [
            {"productName": "Desk Mat", "unitPrice": 19.9, "quantity": 2}
        ],
    }


def refund(amount=19.9, number=7001, refund_id="R-1", status="Approved"):
    """The result of a refund."""
    return {
        "refundId": refund_id, "orderId": number, "status": status,
        "amount": amount, "moneyBackBy": "2026-12-14",
    }


# The trim


@pytest.mark.parametrize("number", [5011, 5012, 5013])
def test_a_trimmed_order_has_six_fields_of_the_real_record(number):
    full = long_case.full_orders()[number]
    trimmed = trim_order(full)
    assert tuple(trimmed) == RETURN_FIELDS
    assert len(RETURN_FIELDS) == 6
    for field in ("id", "status", "createdAt", "deliveredAt", "total"):
        assert trimmed[field] == full[field]
    line = full["lines"][0]
    assert trimmed["lines"] == [{
        "productName": line["productName"],
        "unitPrice": line["unitPrice"],
        "quantity": line["quantity"],
    }]


def test_the_service_returns_more_than_forty_values_and_eight_stay():
    for full in long_case.full_orders().values():
        assert count_values(full) == 51
        assert count_values(trim_order(full)) == 8


def test_no_address_and_no_payment_enters_the_context():
    text = json.dumps(long_case.replay().messages, ensure_ascii=False)
    for private in ("Exempelgatan", "111 22", "sample-pay", "SP-88120417"):
        assert private in json.dumps(
            list(long_case.full_orders().values()), ensure_ascii=False
        )
        assert private not in text


def test_a_missing_field_is_an_error_and_no_gap():
    full = long_case.full_orders()[5011]
    del full["deliveredAt"]
    with pytest.raises(KeyError, match="deliveredAt"):
        trim_order(full)


# The case facts


def test_every_amount_and_date_of_the_case_is_in_the_block():
    text = long_case.replay().facts.to_text()
    for value in (
        "Sofia Lindgren, buyer-1007",
        "22 November 2026", "69.90 dollars for 2 x Laptop Stand",
        "delivered: 27 November 2026",
        "34.95 dollars, back by 14 December 2026",
        "28 November 2026", '249.00 dollars for 1 x 27" Monitor',
        "delivered: 3 December 2026",
        "30.00 dollars, back by 15 December 2026",
        "6 December 2026", "179.99 dollars for 1 x Noise-Cancelling",
        "status: Processing", "before 19 December 2026",
    ):
        assert value in text, value


def test_each_order_has_an_entry_of_its_own():
    entries = long_case.replay().facts.to_text().split("## Order ")[1:]
    assert [entry[:4] for entry in entries] == ["5011", "5012", "5013"]
    assert "34.95" in entries[0] and "30.00" not in entries[0]
    assert "30.00" in entries[1] and "34.95" not in entries[1]
    assert "refund" not in entries[2] and "19 December" in entries[2]


def test_a_newer_lookup_changes_the_status_and_keeps_the_refund():
    facts = CaseFacts()
    facts.add("lookup_order", order("Shipped"))
    facts.add("process_refund", refund())
    facts.add("lookup_order", order("Delivered", "2026-12-05T10:00:00Z"))
    text = facts.to_text()
    assert "status: Delivered" in text and "Shipped" not in text
    assert "delivered: 5 December 2026" in text
    assert "19.90 dollars, back by 14 December 2026" in text


def test_two_refunds_of_one_order_both_stay():
    facts = CaseFacts()
    facts.add("process_refund", refund(5.0, refund_id="R-1"))
    facts.add("process_refund", refund(7.5, refund_id="R-2"))
    text = facts.to_text()
    assert "R-1: 5.00 dollars" in text and "R-2: 7.50 dollars" in text


def test_a_refund_that_is_not_approved_is_no_fact():
    facts = CaseFacts()
    facts.add("process_refund", refund(status="Denied"))
    assert "refund" not in facts.to_text()


def test_an_order_with_two_lines_shows_both_and_one_total():
    two = {**order(), "total": 79.3}
    two["lines"].append(
        {"productName": "USB-C Hub", "unitPrice": 39.5, "quantity": 1}
    )
    facts = CaseFacts()
    facts.add("lookup_order", two)
    assert (
        "- paid: 79.30 dollars for 2 x Desk Mat, 1 x USB-C Hub"
        in facts.to_text().splitlines()
    )


def test_what_the_customer_paid_is_the_total_of_the_service():
    # a discount of 10.00 and shipping for 4.90: 69.90 is not paid
    full = long_case.full_orders()[5011]
    full |= {"discountAmount": 10.0, "shippingCost": 4.9, "total": 64.8}
    facts = CaseFacts()
    facts.add("lookup_order", trim_order(full))
    text = facts.to_text()
    assert "paid: 64.80 dollars" in text and "69.90" not in text


def test_a_customer_who_was_not_found_is_not_verified():
    facts = CaseFacts()
    facts.add("get_customer", {"found": False})
    facts.add("another_tool", {"anything": 1})
    assert facts.to_text() == "# Case facts\nCustomer: not verified"


def test_a_day_is_written_in_words():
    assert day("2026-12-07") == "7 December 2026"
    assert day("2026-11-22T10:05:00Z") == "22 November 2026"


# The long case


def test_the_history_has_the_shape_of_the_api():
    messages = long_case.replay().messages
    assert len(messages) == 40
    roles = [message["role"] for message in messages]
    assert roles == ["user", "assistant"] * 20
    calls = 0
    for number, message in enumerate(messages):
        if isinstance(message["content"], str):
            continue
        block = message["content"][0]
        if block["type"] == "tool_use":
            calls += 1
            answer = messages[number + 1]["content"][0]
            assert answer["type"] == "tool_result"
            assert answer["tool_use_id"] == block["id"]
    assert calls == 8


def test_the_case_follows_the_refund_policy():
    orders = long_case.full_orders()
    first, second = orders[5011], orders[5012]
    delivered = date.fromisoformat(first["deliveredAt"][:10])
    assert (date(2026, 12, 7) - delivered).days <= 30
    ordered = date.fromisoformat(second["createdAt"][:10])
    assert (date(2026, 12, 8) - ordered).days <= 14


def test_every_refund_of_the_case_follows_from_the_tool_results():
    results = {}
    for message in long_case.replay().messages:
        block = message["content"][0]
        if not isinstance(message["content"], str) and "tool_use_id" in block:
            result = json.loads(block["content"])
            results[tuple(result)[0], tuple(result.values())[0]] = result
    stands = results["id", 5011]["lines"][0]
    assert results["refundId", "R-5011-1"]["amount"] == stands["unitPrice"]
    price_now = results["productName", '27" Monitor']["price"]
    assert results["refundId", "R-5012-1"]["amount"] == pytest.approx(
        results["id", 5012]["total"] - price_now
    )


def test_the_case_uses_the_catalog_and_new_numbers():
    products = {one["id"]: one for one in load_products()}
    known = {one["id"] for one in load_orders()}
    buyers = {one["buyerId"] for one in load_customers()}
    for number, full in long_case.full_orders().items():
        assert number not in known and full["buyerId"] not in buyers
        total = 0
        for line in full["lines"]:
            product = products[line["productId"]]
            assert line["productName"] == product["name"]
            assert line["unitPrice"] == product["price"]
            total += line["unitPrice"] * line["quantity"]
        assert full["total"] == pytest.approx(total)


def test_an_unknown_tool_stops_the_replay():
    with pytest.raises(ValueError, match="Unknown tool: cancel_order"):
        long_case.run_tool("cancel_order", {}, date(2026, 12, 7))


def test_the_demo_prints_the_sizes_and_the_block_as_in_the_readme():
    lines = demo.report()
    assert "  from the service: 51 values, 1334 characters" in lines
    assert "  in the context:   8 values, 205 characters" in lines
    assert "  into the summary: messages 1 to 36" in lines
    assert "  as they are:      messages 37 to 40" in lines
    assert long_case.replay().facts.to_text() in lines
    path = Path(demo.__file__).with_name("README.md")
    assert "\n".join(lines) in path.read_text(encoding="utf-8")
```

### `tests/s12_context_escalation/test_context_builder.py` (exact content)

```python
"""Tests of the context of one request."""

import json

from eshopclaude.s12_context_escalation.context_builder import (
    AT_MOST,
    LATEST_HEAD,
    ROUND,
    SUMMARY_HEAD,
    as_lines,
    build_request,
    prompt,
    split_history,
    summary_request,
)
from eshopclaude.s12_context_escalation.long_case import QUESTION, replay

SUMMARY = "The customer got two refunds."


def request(with_facts=True):
    case = replay()
    _, latest = split_history(case.messages)
    facts = case.facts if with_facts else None
    return build_request(facts, SUMMARY, latest, QUESTION)


def test_the_window_never_starts_with_a_tool_result():
    messages = replay().messages
    cut = messages[-AT_MOST]
    assert cut["content"][0]["type"] == "tool_result"
    older, latest = split_history(messages)
    assert (len(older), len(latest)) == (36, 4)
    assert older + latest == messages
    assert latest[0] == {"role": "user", "content": "Do you wrap presents too?"}


def test_every_window_starts_with_the_customer_or_is_empty():
    messages = replay().messages
    for size in range(len(messages) + 3):
        older, latest = split_history(messages, size)
        assert older + latest == messages
        assert len(latest) <= size
        if latest:
            assert latest[0]["role"] == "user"
            assert isinstance(latest[0]["content"], str)


def test_a_window_larger_than_the_conversation_keeps_every_message():
    messages = replay().messages
    assert split_history(messages, len(messages) + 2) == ([], messages)


def test_the_facts_come_first_then_the_summary_then_the_messages():
    context, first = request()["messages"][0]["content"]
    places = [
        context["text"].index(part)
        for part in ("# Case facts", SUMMARY_HEAD, SUMMARY, LATEST_HEAD)
    ]
    assert places == sorted(places) and places[0] == 0
    assert first["text"] == "Do you wrap presents too?"


def test_every_fact_is_in_the_prompt_although_the_summary_lost_it():
    text = json.dumps(request(), ensure_ascii=False)
    for value in (
        "5011", "22 November 2026", "69.90", "34.95", "14 December 2026",
        "5012", "28 November 2026", "249.00", "30.00", "15 December 2026",
        "5013", "6 December 2026", "179.99", "19 December 2026",
    ):
        assert value in text
        assert value not in SUMMARY


def test_without_the_facts_only_the_block_is_gone():
    full, short = request(), request(with_facts=False)
    block = replay().facts.to_text() + "\n\n"
    context = full["messages"][0]["content"][0]
    assert context["text"].startswith(block)
    context["text"] = context["text"][len(block):]
    assert full == short


def test_the_roles_take_turns_and_the_question_comes_last():
    messages = request()["messages"]
    roles = [message["role"] for message in messages]
    assert roles == ["user", "assistant", "user", "assistant", "user"]
    assert messages[-1]["content"] == QUESTION


def test_a_conversation_without_a_window_still_has_its_question():
    built = build_request(replay().facts, SUMMARY, [], QUESTION)
    assert [one["role"] for one in built["messages"]] == ["user"]
    assert built["messages"][0]["content"][1]["text"] == QUESTION


def test_the_summary_request_holds_the_summary_so_far_and_the_messages():
    older, _ = split_history(replay().messages)
    first = summary_request("", older[:ROUND])["messages"][0]["content"]
    assert "none yet" in first and "Customer: Hi, I am Sofia" in first
    second = summary_request(SUMMARY, older[ROUND:])["messages"][0]["content"]
    assert SUMMARY in second and "none yet" not in second
    assert "Hi, I am Sofia" not in second


def test_messages_as_lines_name_who_speaks():
    lines = as_lines(replay().messages[:5]).splitlines()
    assert [line.split(":")[0] for line in lines] == [
        "Customer", "Tool call", "Tool result", "Tool call", "Tool result",
    ]
    assert '"unitPrice": 34.95' in lines[4]


def test_the_prompts_say_what_the_runs_rely_on():
    support, summary = prompt("support"), prompt("summary")
    assert "Never guess" in support and "say which one is missing" in support
    assert "at most 80 words" in summary
    # no exact value of the case stands in a prompt or in the question
    for value in ("5011", "34.95", "69.90", "19 December", "14 December"):
        assert value not in support + summary + QUESTION
```

### `tests/s12_context_escalation/test_live_run.py` (exact content)

```python
"""Tests of the script of the live runs, with prepared answers.

No test here calls a model, and none needs the package anthropic.
"""

import json
import sys
from pathlib import Path
from types import SimpleNamespace

import pytest

from eshopclaude.s12_context_escalation import compare_runs, live_run
from eshopclaude.s12_context_escalation.context_builder import split_history
from eshopclaude.s12_context_escalation.long_case import QUESTION, replay
from eshopclaude.scripted_model import ScriptedModel

PREPARED = Path(__file__).with_name("prepared_responses.json")
DATE = "2026-01-01T00:00:00Z"


@pytest.fixture
def model():
    return ScriptedModel.load(PREPARED)


@pytest.fixture
def runs(model):
    first = live_run.make_run(
        model.create, "without_facts", None, "0.0.0", DATE
    )
    second = live_run.make_run(
        model.create, "with_facts", first["summaries"], "0.0.0", DATE
    )
    return {"without_facts": first, "with_facts": second}


def test_the_first_run_writes_three_summaries_and_answers(model, runs):
    first = runs["without_facts"]
    assert len(model.requests) == 5
    assert [one["messages"] for one in first["summaries"]] == [
        "1 to 12", "13 to 24", "25 to 36",
    ]
    for number, sent in enumerate(model.requests[1:3]):
        so_far = first["summaries"][number]["text"]
        assert so_far in sent["messages"][0]["content"]
    assert first["summaries"][0]["words"] == 14
    assert "thinking" not in json.dumps(first)


def test_every_older_message_goes_into_one_summary(model, runs):
    older, _ = split_history(replay().messages)
    sent = "".join(
        one["messages"][0]["content"] for one in model.requests[:3]
    )
    for message in older:
        if isinstance(message["content"], str):
            assert sent.count(message["content"]) == 1
    assert sent.count("Tool result: ") == 8


def test_the_two_answers_get_requests_that_differ_in_the_block_only(
    model, runs
):
    without, with_block = model.requests[3], model.requests[4]
    block = replay().facts.to_text() + "\n\n"
    context = with_block["messages"][0]["content"][0]
    assert context["text"].startswith(block)
    context["text"] = context["text"][len(block):]
    assert without == with_block
    assert without["messages"][-1]["content"] == QUESTION
    assert runs["with_facts"]["summaries"] == (
        runs["without_facts"]["summaries"]
    )


def test_the_answer_builds_on_the_last_summary(runs):
    first = runs["without_facts"]
    assert first["summaries"][-1]["text"] in first["context"]
    assert first["summaries"][0]["text"] not in first["context"]


def test_a_block_with_thinking_has_no_text_and_is_left_out():
    answer = SimpleNamespace(
        model="a-prepared-model", stop_reason="end_turn",
        content=[
            SimpleNamespace(type="thinking", thinking="..."),
            SimpleNamespace(type="text", text="The answer."),
        ],
        usage=SimpleNamespace(input_tokens=1, output_tokens=2),
    )
    assert live_run.ask(lambda: answer, {})["text"] == "The answer."


def test_the_text_shows_the_summaries_the_context_and_the_answer(runs):
    runs["without_facts"]["sizes"] = {"order_full": 900, "order_trimmed": 90}
    text = live_run.run_to_text(runs["without_facts"])
    assert text.splitlines()[0] == (
        f"Live run of {DATE}, model a-prepared-model, anthropic 0.0.0"
    )
    assert "Sizes in tokens: order_full=900, order_trimmed=90" in text
    assert "--- Summary, round 3: messages 25 to 36, 22 words" in text
    assert "Then the latest 4 messages" in text
    assert "# Case facts" not in text
    text = live_run.run_to_text(runs["with_facts"])
    assert "The summary is the kept one of the run without_facts." in text
    assert "# Case facts" in text and "paid 249.00 dollars" in text


def test_the_table_counts_the_values(runs):
    lines = compare_runs.table(runs)
    rows = {line[:24].strip(): line[37:].split() for line in lines}
    assert rows["5011: paid"] == ["-", "-", "yes"]
    assert rows["5013: needed before"] == ["-", "-", "yes"]
    assert lines[-1].split() == [
        "together", "0", "of", "14", "0", "of", "14", "14", "of", "14",
    ]


def test_the_checks_name_what_is_missing(runs):
    assert live_run.check_of(runs["with_facts"]) == [
        "Check: 14 of 14 exact values stand in the answer",
        "Check: missing: none",
        "Check: amounts that the case does not have: none",
    ]
    lines = live_run.check_of(runs["without_facts"])
    assert lines[0].startswith("Check: 0 of 14")
    assert "5011: order number, 5011: ordered" in lines[1]


# What counts as the same value


@pytest.mark.parametrize("value, text, found", [
    ("2026-12-06", "ordered on 6 December 2026", True),
    ("2026-12-06", "ordered on December 6", True),
    ("2026-12-06", "ordered on 6 Dec 2026", True),
    ("2026-12-06", "ordered on 2026-12-06.", True),
    ("2026-12-06", "ordered on 26 December 2026", False),
    ("2026-12-06", "ordered on 6 November 2026", False),
    ("34.95", "you get 34.95 dollars back.", True),
    ("34.95", "you get 134.95 dollars back", False),
    ("34.95", "you get 34.955 back", False),
    ("30.00", "you get 30 dollars back", True),
    ("30.00", "you get $30.", True),
    ("30.00", "within 30 days", False),
    ("30.00", "you get 230.00 dollars", False),
    ("5011", "your order #5011:", True),
    ("5011", "the parcel 95011", False),
])
def test_a_value_counts_only_as_a_whole(value, text, found):
    assert compare_runs.stands_in(value, text) is found


def test_an_amount_that_the_case_does_not_have_is_named():
    answer = "You paid 69.90 dollars. You get 36.95 back, and 36.95 again."
    assert compare_runs.other_amounts(answer) == ["36.95"]
    assert compare_runs.other_amounts("34.95, 219.00 and 1 year") == []


# Runs that are not kept


def test_an_answer_that_was_cut_off_is_not_kept(model):
    model.responses[1]["stop_reason"] = "max_tokens"
    with pytest.raises(live_run.RunFailed, match="max_tokens"):
        live_run.make_run(model.create, "without_facts", None, "0", DATE)


def test_an_answer_without_text_is_not_kept(model):
    model.responses[0]["content"] = [{"type": "thinking"}]
    with pytest.raises(live_run.RunFailed, match="end_turn"):
        live_run.make_run(model.create, "without_facts", None, "0", DATE)


# The whole script, with a stand-in for the package anthropic


@pytest.fixture
def script(model, monkeypatch, tmp_path):
    """The script with a stand-in: it keeps its files in tmp_path."""

    class APIError(Exception):
        """Every error of the stand-in."""

    counted = []

    def count_tokens(**request):
        counted.append(request)
        size = len(request["messages"][0]["content"]) // 4
        return SimpleNamespace(input_tokens=size)

    messages = SimpleNamespace(create=model.create, count_tokens=count_tokens)
    sdk = SimpleNamespace(
        __version__="0.0.0", APIError=APIError,
        Anthropic=lambda: SimpleNamespace(messages=messages),
    )
    monkeypatch.setitem(sys.modules, "anthropic", sdk)
    monkeypatch.setenv("ANTHROPIC_API_KEY", "not-a-key")
    monkeypatch.setattr(live_run, "FOLDER", tmp_path)
    monkeypatch.setattr(compare_runs, "FOLDER", tmp_path)

    def fail(**request):
        raise APIError("overloaded")

    return SimpleNamespace(
        folder=tmp_path, messages=messages, fail=fail, counted=counted
    )


def kept(script):
    return sorted(path.name for path in script.folder.iterdir())


def test_the_script_makes_both_runs(script, capsys):
    assert live_run.main(["without_facts"]) == 0
    assert kept(script) == ["without_facts.json", "without_facts.txt"]
    sizes = compare_runs.load_run("without_facts", script.folder)["sizes"]
    assert list(sizes) == [
        "order_full", "history_full", "order_trimmed", "history_trimmed",
    ]
    assert sizes["order_full"] > 5 * sizes["order_trimmed"]
    assert sizes["history_full"] > sizes["history_trimmed"]
    assert len(script.counted) == 4
    assert live_run.main(["with_facts"]) == 0
    assert len(kept(script)) == 4
    printed = capsys.readouterr().out
    assert "Check: 14 of 14 exact values stand in the answer" in printed
    assert "Kept: live/s12-case-facts/with_facts" in printed
    assert compare_runs.main() == 0
    assert "14 of 14" in capsys.readouterr().out


def test_the_second_run_needs_the_first_one(script, capsys):
    assert live_run.main(["with_facts"]) == 1
    assert "Make the run without_facts first." in capsys.readouterr().out
    assert kept(script) == []
    assert compare_runs.main() == 1
    assert "A kept run is missing" in capsys.readouterr().out


def test_both_runs_ask_the_same_model(script, monkeypatch, capsys):
    assert live_run.main(["without_facts"]) == 0
    monkeypatch.setattr(live_run, "MODEL", "another-model")
    assert live_run.main(["with_facts"]) == 1
    assert "Use the same model for both." in capsys.readouterr().out
    assert len(kept(script)) == 2


def test_an_error_of_the_api_keeps_nothing(script, capsys):
    script.messages.create = script.fail
    assert live_run.main(["without_facts"]) == 1
    assert "nothing was kept. overloaded" in capsys.readouterr().out
    assert kept(script) == []


def test_an_error_while_counting_comes_before_every_paid_request(
    script, model
):
    script.messages.count_tokens = script.fail
    assert live_run.main(["without_facts"]) == 1
    assert kept(script) == [] and model.requests == []


@pytest.mark.parametrize("arguments", [[], ["both"], ["with_facts", "x"]])
def test_the_script_names_the_two_runs(arguments, capsys):
    assert live_run.main(arguments) == 2
    assert "without_facts or with_facts" in capsys.readouterr().out


def test_the_script_needs_a_key(monkeypatch, capsys):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    assert live_run.main(["without_facts"]) == 1
    assert "ANTHROPIC_API_KEY is not set" in capsys.readouterr().out
```

## Step A5: the README of the example

### `src/eshopclaude/s12_context_escalation/README.md` (exact content)

````markdown
# Section 12: the context of a long conversation (task statement 5.1)

A customer of the EShopClaude shop writes for two days, about three orders. After 40 messages she asks for a list with exact numbers and dates. This example builds the context of that request in three parts: the case facts, a summary of the older messages, and the latest messages as they are.

| File | What it is |
| --- | --- |
| `data/long_case/orders.json` in the root | Three orders as a service returns them, with 51 values each. They are invented for this course |
| `data/long_case/conversation.json` in the root | The conversation: the words of the customer and of the agent, and the tool calls. We wrote it |
| `order_fields.py` | The trim: six fields of an order go into the context |
| `case_facts.py` | The case facts: exact values, taken from the tool results by code |
| `long_case.py` | Replays the conversation: it runs the tool calls on the sample data, and collects the facts |
| `context_builder.py` | Cuts the history, asks for a summary, and builds the request |
| `prompts/` | The prompt of the support agent, and the prompt for the summary |
| `demo.py` | Prints the parts, without a model |
| `live_run.py`, `compare_runs.py` | The same question to a real model, without the case facts and with them, and the table of what came back |

## Run it yourself

Set up the repository once, as the README in the root says. Then:

```text
git checkout s12-case-facts
python -m pip install -e ".[dev]"
python -m pytest tests/s12_context_escalation -q
python -m eshopclaude.s12_context_escalation.demo
python -m eshopclaude.s12_context_escalation.compare_runs
```

None of these commands needs an API key.

## What the demo shows

```text
Order 5011
  from the service: 51 values, 1334 characters
  in the context:   8 values, 205 characters
  {"id": 5011, "status": "Delivered", "createdAt": "2026-11-22T10:05:00Z", "deliveredAt": "2026-11-27T13:40:00Z", "total": 69.9, "lines": [{"productName": "Laptop Stand", "unitPrice": 34.95, "quantity": 2}]}

# Case facts
Customer: Sofia Lindgren, buyer-1007

## Order 5011
- ordered: 22 November 2026
- paid: 69.90 dollars for 2 x Laptop Stand
- status: Delivered
- delivered: 27 November 2026
- refund R-5011-1: 34.95 dollars, back by 14 December 2026

## Order 5012
- ordered: 28 November 2026
- paid: 249.00 dollars for 1 x 27" Monitor
- status: Delivered
- delivered: 3 December 2026
- refund R-5012-1: 30.00 dollars, back by 15 December 2026

## Order 5013
- ordered: 6 December 2026
- paid: 179.99 dollars for 1 x Noise-Cancelling Headphones
- status: Processing
- the customer expects: the parcel, a present, before 19 December 2026

The conversation: 40 messages
  with full tool results:    9971 characters
  with trimmed tool results: 6124 characters
  into the summary: messages 1 to 36
  as they are:      messages 37 to 40
  the window starts with: Do you wrap presents too?
```

- **The trim happens before a result enters the history.** Every later request carries the history along, so a field that nobody needs costs tokens again and again. And no address and no payment data of the customer stands in the context.
- **The case facts come from the tool results, and code writes them.** A model writes the summary, and it can lose a number each time. No summary rewrites this block.
- **What the customer paid is the total of the service.** Our code does not calculate it from the prices: a discount or the shipping would make this number wrong.
- **One entry for each order.** The refund of one order never mixes with the refund of another one.
- **A new lookup replaces the old one.** The status of an order can change, so the newest result counts. A refund that is not approved is no fact.
- **One line comes from the model: what the customer expects.** No service knows that the headphones are a present for 19 December. So the agent has a small tool for it, `note_expectation`. The model reads the day in the message and gives it to this tool one time. After that, no summary can change it. But when the model reads a wrong day, the block keeps the wrong day.
- **The window starts with words of the customer.** The latest six messages would start with a tool result, and its call would be cut off. The API needs a call and its result side by side. So the window is a little shorter here: four messages.

## The live runs

`live_run` asks a real model two times. The run `without_facts` first lets the model write the summary of the messages 1 to 36, in three rounds: each round gets the summary so far and the next 12 messages. The limit for the summary is 80 words. Then the customer asks for her list: 14 exact values. The run `with_facts` takes the same summary and the same messages, and only the block with the case facts comes on top.

## What this example does not do

- **The conversation is short, so that you can read it.** All 40 messages would fit into the window of a current model many times. The parts are for conversations that do not fit, or that cost too much in every turn.
- **The block holds only what a tool result brought in.** A promise that the agent makes in its own words is not in it. A team decides which promises need a tool.
- **The agent has no tools in these runs.** A real agent could look up an order again. That costs a call, and it does not bring back what the customer said.
- **The limits are ours:** six latest messages, 12 messages for a round, 80 words for the summary. The exam guide names no numbers.
- **The API can also compact a conversation itself,** and it can clear old tool results. The pages [Compaction](https://platform.claude.com/docs/en/build-with-claude/compaction) and [Context editing](https://platform.claude.com/docs/en/build-with-claude/context-editing) show how. That summary is a summary too, so the exact values still belong outside of it.

## Make the live runs yourself

You need an API key from the Claude Console and one more package. `live/README.md` says how to set the key. Make the two runs in this order:

```text
python -m pip install -e ".[live]"
python -m eshopclaude.s12_context_escalation.live_run without_facts
python -m eshopclaude.s12_context_escalation.live_run with_facts
```

The new runs write over the kept files in `live/s12-case-facts/`. To get the kept runs back: `git checkout live/`.
````

## Step A6: build and test

```text
python -m compileall -q src
python -m pytest tests/s12_context_escalation -q --basetemp "<scratch folder>"
python -m pytest -q --basetemp "<scratch folder>"
python -m eshopclaude.s12_context_escalation.demo
git status --short
```

The first command prints nothing. The second one ends with `67 passed`, and the third one with `1289 passed`. The demo prints the order before and after the trim, the block with the case facts, and the sizes of the conversation, the same as in the new README. The last command shows three new folders (`data/long_case/`, `src/eshopclaude/s12_context_escalation/` and `tests/s12_context_escalation/`) and my prompt file.

## Step A7: stop

Do not commit, and do not start the live runs. Tell me, in a few lines: the last line of the two test runs, the version of the package `anthropic` (`python -m pip show anthropic`), and anything that differs from this prompt. End with this sentence: **"Phase A is done. Make the two live runs now."**

# Phase B: after my two live runs

I start phase B with the words "Read prompts/31_s12-case-facts.md again and do phase B." Phase A is done: do not repeat it, and do not write its files again. The rules above still hold, with one addition to rule 1: step B3 adds one row to `prompts/README.md`.

## Step B1: look at the kept runs

The folder `live/s12-case-facts/` holds four files, a `.txt` and a `.json` file for each run. Read the two text files. Do not change any of the four files. Check that no file holds anything that looks like a key, or a path of this computer. If one does, stop and tell me. The names and the numbers in them belong to a customer who is invented.

## Step B2: the tests of the kept runs

### `tests/s12_context_escalation/test_kept_runs.py` (exact content)

```python
"""Tests of the two kept live runs of the long case.

They check what the script guarantees, and that the README says about
the runs only what they hold.
"""

from pathlib import Path

import pytest

from eshopclaude.s12_context_escalation import compare_runs, live_run
from eshopclaude.s12_context_escalation.compare_runs import (
    FOLDER,
    RUNS,
    asked_facts,
    load_run,
    other_amounts,
    stands_in,
)
from eshopclaude.s12_context_escalation.long_case import QUESTION, replay

README = Path(live_run.__file__).with_name("README.md")


@pytest.fixture(scope="module")
def runs():
    return {name: load_run(name, FOLDER) for name in RUNS}


def missing_in(text):
    return [
        name for name, value in asked_facts().items()
        if not stands_in(value, text)
    ]


@pytest.mark.parametrize("name", RUNS)
def test_a_live_run_is_kept_as_it_came(name, runs):
    run = runs[name]
    assert run["kind"] == "live run"
    assert run["command"] == f"{live_run.COMMAND} {name}"
    assert run["question"] == QUESTION
    text = (FOLDER / f"{name}.txt").read_text(encoding="utf-8")
    assert text == live_run.run_to_text(run)


def test_the_two_requests_differ_in_the_case_facts_only(runs):
    without, with_facts = (runs[name] for name in RUNS)
    for field in ("asked_model", "model", "summaries", "latest_messages"):
        assert without[field] == with_facts[field]
    block = replay().facts.to_text()
    assert "# Case facts" not in without["context"]
    assert with_facts["context"] == f"{block}\n\n{without['context']}"


def test_the_kept_files_hold_no_key_and_no_path():
    for path in FOLDER.iterdir():
        text = path.read_text(encoding="utf-8")
        for private in ("sk-ant", "Users\\", "/home/", "/Users/", "req_"):
            assert private not in text


def test_four_values_are_missing_without_the_case_facts(runs):
    run = runs["without_facts"]
    four = ["5011: ordered", "5011: paid", "5012: ordered", "5012: paid"]
    assert missing_in(run["answer"]) == four
    assert missing_in(run["summaries"][-1]["text"]) == four
    # the model says so, and it invents nothing
    assert run["answer"].count(": missing\n") == 4
    assert other_amounts(run["answer"]) == ["64.95"]
    assert 34.95 + 30.00 == pytest.approx(64.95)


def test_the_third_summary_lost_two_values_that_the_second_one_had(runs):
    first, second, third = (
        one["text"] for one in runs["without_facts"]["summaries"]
    )
    for name in ("5012: ordered", "5012: paid"):
        assert name not in missing_in(second)
        assert name in missing_in(third)
    # the first order: no summary ever had its day and its price
    for text in (first, second, third):
        assert {"5011: ordered", "5011: paid"} <= set(missing_in(text))


def test_with_the_case_facts_every_value_stands_at_its_order(runs):
    answer = runs["with_facts"]["answer"]
    assert missing_in(answer) == [] == other_amounts(answer)
    entries = {part[:4]: part for part in answer.split("\nOrder ")[1:]}
    assert list(entries) == ["5011", "5012", "5013"]
    for name, value in asked_facts().items():
        assert stands_in(value, entries[name[:4]]), name


def test_the_readme_says_what_the_runs_hold(runs, capsys):
    text = README.read_text(encoding="utf-8")
    assert compare_runs.main() == 0
    assert capsys.readouterr().out.rstrip("\n") in text
    without, with_facts = (runs[name] for name in RUNS)
    sizes = without["sizes"]
    more = with_facts["input_tokens"] - without["input_tokens"]
    words = [str(one["words"]) for one in without["summaries"]]
    for said in (
        f"{sizes['order_full']} tokens", f"{sizes['order_trimmed']} tokens",
        f"{sizes['history_full']:,}", f"{sizes['history_trimmed']:,}",
        f"{more} tokens", f"{words[0]}, {words[1]} and {words[2]} words",
    ):
        assert said in text, said
```

## Step B3: the README files

1. In `src/eshopclaude/s12_context_escalation/README.md`, directly before this text, which stands there one time:

````text
## What this example does not do
````

put:

````text
## What the kept runs show

The kept runs are in `live/s12-case-facts/`. `compare_runs` looks for the 14 values in the last summary and in the two answers:

```text
fact                    value        last summary   without facts  with facts
5011: order number      5011         yes            yes            yes
5011: ordered           2026-11-22   -              -              yes
5011: paid              69.90        -              -              yes
5011: money back        34.95        yes            yes            yes
5011: back by           2026-12-14   yes            yes            yes
5012: order number      5012         yes            yes            yes
5012: ordered           2026-11-28   -              -              yes
5012: paid              249.00       -              -              yes
5012: money back        30.00        yes            yes            yes
5012: back by           2026-12-15   yes            yes            yes
5013: order number      5013         yes            yes            yes
5013: ordered           2026-12-06   yes            yes            yes
5013: paid              179.99       yes            yes            yes
5013: needed before     2026-12-19   yes            yes            yes
together                             10 of 14       10 of 14       14 of 14
without_facts: amounts that the case does not have: 64.95
with_facts: amounts that the case does not have: none
```

- **The last summary had 10 of the 14 values, and so had the answer without the case facts.** The day and the price of the orders 5011 and 5012 were gone.
- **The monitor shows how a value gets lost.** The second summary still said "ordered 28 November, 249 dollars". The third one summed up twelve more messages, and it dropped both. The day and the price of order 5011 stood in no summary at all.
- **The model did not guess.** Without the case facts it wrote "missing" at the four places, as its prompt asks. So the customer gets no wrong list. She gets one that is not complete, although our service knows every value.
- **With the case facts, all 14 values came back,** each one at its order. We read both answers ourselves: the table only looks if a value stands somewhere in the text.
- **64.95 dollars is no mistake.** It is the sum of the two refunds, and the model added it. The table names every amount that is not in the case, so that a person looks at it.
- **The block has a price: 299 tokens in this request.** The trim saves more. One order has 685 tokens as it comes from the service, and 120 tokens after the trim. The 40 messages have 4,832 and 2,679.
- **The limit of 80 words is only a request.** The three summaries have 78, 86 and 83 words.

**What the runs do not show.** It is one case and one model, one time. Another summary can keep the four values, and it can lose others. The runs do not measure how often this happens. What holds in every run is the part that our code writes: a test proves that all values of the case stand in the block.

````

2. In `README.md`, in the place of this text, which stands there one time:

```text
1222 passed
```

write:

```text
1297 passed
```

3. In `README.md`, right after this text, which stands there one time:

```text
- **Lab 3 adds eight harder documents** in `labs/lab3/documents/`, and a program that writes 100 more. They are invented too.
```

add:

```text
- **The course also adds a long support case** in `data/long_case/`: a new customer with three orders, and a conversation of 40 messages. We wrote it.
```

4. In `README.md`, right after this text, which stands there one time:

```text
| `lab3-extraction` | Lab 3: a data extraction pipeline on harder supplier documents, as four written steps: a schema with null, a retry loop, two examples and one real batch of 100 documents, with five kept live runs |
```

add:

```text
| `s12-case-facts` | Section 12: the context of a long support conversation: trimmed tool results, a block with the case facts, a summary and the latest messages, with two kept live runs |
```

5. In `README.md`, right after this text, which stands there one time:

```text
| `src/eshopclaude/s11_structured_output/` | Section 11: data from supplier invoices: the extraction tool with its schema, the validation with its retry loop, and the batch plan. Its own README says how to run it |
```

add:

```text
| `src/eshopclaude/s12_context_escalation/` | Section 12: the context of a long conversation, with the case facts outside of the summary. Its own README says how to run it |
```

6. In `prompts/README.md`, right after this text, which stands there one time:

```text
| `30_lab3-extraction.md` | `lab3-extraction` | Lab 3: eight harder supplier documents, the pipeline in four written steps, a program that writes the 100 documents of a batch, the script of the live runs, five kept live runs and their tests |
```

add:

```text
| `31_s12-case-facts.md` | `s12-case-facts` | Section 12: a long support case as data, the trim of an order, the case facts, the builder of the context and two kept live runs, with their tests |
```

7. In `live/README.md`, right after this text, which stands there one time:

```text
| `s11-invoice-schema/` | Section 11: three supplier documents with a forced tool and with a strict tool, and the error of a model that refuses a forced tool | `python -m eshopclaude.s11_structured_output.live_run` |
```

add:

```text
| `s12-case-facts/` | Section 12: the last question of a long support conversation, without the case facts and with them | `python -m eshopclaude.s12_context_escalation.live_run` |
```

## Step B4: build and test

```text
python -m compileall -q src
python -m pytest tests/s12_context_escalation -q --basetemp "<scratch folder>"
python -m pytest -q --basetemp "<scratch folder>"
python -m eshopclaude.s12_context_escalation.compare_runs
```

The second command ends with `75 passed`, and the third one with `1297 passed`. Run the third one in one pytest process this time. The last command prints the table of step B3.

**If a test of the kept runs fails, do not change the kept files or the test.** Stop, and tell me the name of the test and its error.

## Step B5: keep the output, commit and tag

Create `test-runs/s12-case-facts.txt` with: the date and time, the output of `python --version`, the version of the package `anthropic`, and the four commands of step B4, each with its exit code and its full output. Keep only the runs that passed, and write no path of this computer: write `"<scratch folder>"` after `--basetemp`.

```text
git add -A
git status --short
git commit -m "s12-case-facts: the context of a long support conversation: trimmed tool results, case facts outside of the summary, the latest messages, and two kept live runs"
git tag s12-case-facts
```

Before the commit, `git status --short` lists the new files of steps A2 to A5 and of step B2, the four kept files, `test-runs/s12-case-facts.txt`, three changed README files (in the root, in `prompts/` and in `live/`) and `prompts/31_s12-case-facts.md`. Do not push.

## Step B6: report

Tell me, in a few lines: the last line of both test runs, the output of `git log --oneline -3` and of `git status --short`, the last line of `git tag --sort=creatordate`, and anything that did not go as this prompt says.

# Prompt 10: tool descriptions and structured errors (tag `s06-tool-errors`)

This prompt builds the example of Section 6: the four tools of the support agent get full descriptions, and each kind of failure gets a structured error result. It starts from the last commit of Section 5: the tag `s05-hooks`, and the exercise CE03 after it.

The case: the support agent has four tools and the hooks of Section 5. Now we design the interface of the tools. A model chooses a tool by its description. And when a tool fails, the agent needs to know what kind of failure it was, so that it can choose the right recovery.

The example teaches five things:

1. A full description says what the tool does, when to use it, what it takes and returns, and when to use the other tool. A one-line version stands beside it, for comparison.
2. One error builder: the category, the retry flag and a readable message, as JSON in the text of the result, with the error flag. The exam guide names the flag `isError`; a Python handler writes `is_error`.
3. Four kinds of failure: a timeout is transient and retryable once; a bad input is a validation error that says how to correct it; a refund against the policy is a business error with a text for the customer; a missing permission is never retried. The SDK checks every input against the input schema before it calls a handler, so our validation errors cover what a schema cannot say.
4. A customer without orders is not a failure: the result is an empty list, with no error flag.
5. The hooks of Section 5 stay registered, and every tool definition is loaded at the start of a run.

This prompt has **one phase**. There is no live run in it: the live runs of this section come with lab 1, in prompt 12.

## Rules

1. Work only in this folder, the root of the repository. Change no file in `prompts/`, but the one row of step 9. Change no file of an earlier checkpoint and no file in `exercises/`, except the files that this prompt names.
2. Create exactly the files of this prompt. **Copy every block "exact content" as it is.** These files were tested before this prompt was written, with `claude-agent-sdk` 0.2.199 on Python 3.10.
3. Keep every line of Python at 79 characters or less: the code is shown in a video.
4. **The installed package decides the names.** If a name of this prompt does not exist in the installed package `claude_agent_sdk` (a class, a field, an option), do not guess and do not rewrite the file: stop, and tell me the name and what the package has instead.
5. Never read, print or write an API key, a token or the value of an environment variable.
6. The Python command is `python`. When a command fails, stop and tell me the error.
7. Do not push.

## Step 1: check the starting point

Run `git status`, `git tag` (it lists `s00-start`, `s03-loop`, `s03-sdk-agent`, `s04-coordinator`, `s04-context-passing` and `s05-hooks`) and `python -m pytest -q` (`137 passed`). The only changes that `git status` shows are in `prompts/`: the three new prompt files `10_s06-tool-errors.md`, `11_ce05-four-kinds-of-failure.md` and `12_lab1-support-agent.md`. They are mine: leave them as they are.

## Step 2: the package

```text
python -m pip install -U claude-agent-sdk
python -c "import claude_agent_sdk; print(claude_agent_sdk.__version__)"
```

Tell me the version. Leave `pyproject.toml` as it is.

Then check these names in the installed package, and stop if one is missing (rule 4): the field `env` of `ClaudeAgentOptions`; the functions `tool` and `create_sdk_mcp_server`; and the attributes `name`, `description`, `input_schema` and `handler` of the object that the decorator `@tool` returns.

## Step 3: one more customer in the sample data

The example needs a customer without orders. Replace `data/customers.json` with the content below: it adds one line, the customer `buyer-1006`. No order belongs to her.

### `data/customers.json` (exact content)

```json
[
  { "buyerId": "buyer-1001", "name": "Anna Keller", "email": "anna.keller@example.com" },
  { "buyerId": "buyer-1002", "name": "David Okafor", "email": "david.okafor@example.com" },
  { "buyerId": "buyer-1003", "name": "Maria Rossi", "email": "maria.rossi@example.com" },
  { "buyerId": "buyer-1004", "name": "Maria Rossi", "email": "m.rossi@example.org" },
  { "buyerId": "buyer-1005", "name": "Kenji Tanaka", "email": "kenji.tanaka@example.com" },
  { "buyerId": "buyer-1006", "name": "Lena Novak", "email": "lena.novak@example.com" }
]
```

## Step 4: the error builder, and the stand-in for the services

Create the folder `src/eshopclaude/s06_tool_design/`.

### `src/eshopclaude/s06_tool_design/__init__.py` (exact content)

```python
"""Section 6: tool descriptions and structured errors of the tools."""
```

### `src/eshopclaude/s06_tool_design/tool_errors.py` (exact content)

```python
"""Structured error results for the support tools.

A tool that fails still answers. Its result says what kind of failure
it was, whether the same call can work later, and what to do next. So
the agent can choose the right recovery, and does not have to guess.

The exam guide names four kinds of failure, and the example fields
errorCategory and isRetryable. The MCP specification has one field
for a failed tool call: isError. A Python handler of the Claude Agent
SDK writes it as "is_error".
"""

import json
from typing import Any

TRANSIENT = "transient"  # a timeout, a service that is down
VALIDATION = "validation"  # an input that is not valid
BUSINESS = "business"  # a rule of the shop says no
PERMISSION = "permission"  # this agent may not do it
CATEGORIES = (TRANSIENT, VALIDATION, BUSINESS, PERMISSION)


def tool_error(
    category: str,
    message: str,
    retryable: bool = False,
    customer_message: str | None = None,
    **details: Any,
) -> dict[str, Any]:
    """One failed tool call, as a result that the agent can act on.

    isRetryable is true only when the same call can work later. So
    only a transient error can be retryable. After a validation
    error the agent corrects the input: that is a new call.
    """
    if category not in CATEGORIES:
        raise ValueError(f"Unknown error category: {category}")
    if retryable and category != TRANSIENT:
        raise ValueError("Only a transient error can be retryable.")
    error = {
        "errorCategory": category,
        "isRetryable": retryable,
        "message": message,  # for the agent: what happened, what to do
    }
    if customer_message is not None:
        error["customerMessage"] = customer_message  # for the customer
    error.update(details)
    return {
        "content": [{"type": "text", "text": json.dumps(error)}],
        "is_error": True,  # the MCP flag isError, in a Python handler
    }


def uniform_error() -> dict[str, Any]:
    """The anti-pattern, for comparison. No tool of this section uses it.

    Every failure gets the same text. The agent cannot tell a timeout
    from a rule of the shop, so it cannot choose a recovery.
    """
    return {
        "content": [{"type": "text", "text": "Operation failed"}],
        "is_error": True,
    }


def text_result(data: Any) -> dict[str, Any]:
    """A result that is not an error: one text block of JSON."""
    return {"content": [{"type": "text", "text": json.dumps(data)}]}


def is_error(result: dict[str, Any]) -> bool:
    """True when a tool result carries the error flag."""
    return result.get("is_error") is True


def error_fields(text: Any) -> dict[str, Any] | None:
    """The fields of a structured error inside a text, or None.

    A program between the tool and the model can put words before
    the JSON of an error. So this reads from the first brace to the
    last one, and it asks for the field errorCategory.
    """
    if not isinstance(text, str):
        return None
    start, end = text.find("{"), text.rfind("}")
    if start < 0 or end < start:
        return None
    try:
        data = json.loads(text[start : end + 1])
    except ValueError:
        return None
    if isinstance(data, dict) and "errorCategory" in data:
        return data
    return None


def result_json(result: dict[str, Any]) -> Any:
    """The JSON data of a tool result, or its text when it has none."""
    text = "".join(block.get("text", "") for block in result["content"])
    try:
        return json.loads(text)
    except ValueError:
        return text
```

The sample data is a set of files, and a file never times out. This class stands between the tools and the data, so that a test or the demo can make a call fail.

### `src/eshopclaude/s06_tool_design/ordering_service.py` (exact content)

```python
"""Stands in for the services behind the support tools.

The real shop has services that can be slow, and accounts that may
not do everything. This example has JSON files, and they never time
out. So this small class stands between the tools and the data. A
test, the demo or a lab run tells it to time out, or takes one
permission away. Nothing here calls a network.
"""

import json
from dataclasses import dataclass, field
from datetime import date
from typing import Any

# The sample data has its own calendar. In the shop it is this day,
# whenever you run the example. The refund policy counts from it.
SHOP_TODAY = date(2026, 12, 8)
MAX_ATTEMPTS = 2  # one call and one retry

READ_CUSTOMERS = "customers:read"
READ_ORDERS = "orders:read"
WRITE_REFUNDS = "refunds:write"
WRITE_TICKETS = "tickets:write"
ALL_PERMISSIONS = frozenset(
    {READ_CUSTOMERS, READ_ORDERS, WRITE_REFUNDS, WRITE_TICKETS}
)


class ServiceTimeout(Exception):
    """A service did not answer in time."""

    def __init__(self, tool: str, attempt: int) -> None:
        super().__init__(f"{tool} timed out, attempt {attempt}")
        self.tool = tool
        self.attempt = attempt  # timeouts of this same call, in a row


class PermissionMissing(Exception):
    """The account of the agent may not do this."""

    def __init__(self, tool: str, permission: str) -> None:
        super().__init__(f"{tool} needs the permission {permission}")
        self.tool = tool
        self.permission = permission


@dataclass
class OrderingService:
    """What a tool must pass before it reads or writes the data."""

    today: date = SHOP_TODAY
    granted: set[str] = field(default_factory=lambda: set(ALL_PERMISSIONS))
    # tool name -> how many of its next calls time out
    timeouts: dict[str, int] = field(default_factory=dict)
    # one call (tool and input) -> its timeouts in a row
    failed: dict[str, int] = field(default_factory=dict)

    def time_out(self, tool: str, times: int = 1) -> None:
        """Make the next calls of this tool time out."""
        self.timeouts[tool] = times

    def reach(self, tool: str, permission: str, args: dict[str, Any]) -> None:
        """One call of the service. It raises when the call fails."""
        if permission not in self.granted:
            raise PermissionMissing(tool, permission)
        call = f"{tool} {json.dumps(args, sort_keys=True)}"
        if self.timeouts.get(tool, 0) > 0:
            self.timeouts[tool] -= 1
            self.failed[call] = self.failed.get(call, 0) + 1
            raise ServiceTimeout(tool, self.failed[call])
        self.failed.pop(call, None)  # it answered: the count starts again

    def reset(self) -> None:
        """Back to a service that answers, with every permission."""
        self.today = SHOP_TODAY
        self.granted = set(ALL_PERMISSIONS)
        self.timeouts.clear()
        self.failed.clear()


service = OrderingService()
```

## Step 5: the four tools

The tools keep their names and their server name, so the hooks of Section 5 still match them.

### `src/eshopclaude/s06_tool_design/support_tools.py` (exact content)

```python
"""The four tools of the support agent: descriptions and errors.

Section 5 gave the agent its four tools and its hooks. This section
designs the interface of each tool. A full description says what the
tool does, when to use it, what it takes and returns, and when to use
the other tool. And a failure comes back as a structured error.
"""

import re
from datetime import date
from typing import Any

from claude_agent_sdk import create_sdk_mcp_server, tool

from eshopclaude import shop_data
from eshopclaude.s03_agentic_loops import tools as section3
from eshopclaude.s03_agentic_loops.sdk_tools import SERVER_NAME
from eshopclaude.s05_workflow_control import refund_tools
from eshopclaude.s05_workflow_control.result_format import is_number
from eshopclaude.s06_tool_design.ordering_service import (
    MAX_ATTEMPTS,
    READ_CUSTOMERS,
    READ_ORDERS,
    WRITE_REFUNDS,
    WRITE_TICKETS,
    PermissionMissing,
    ServiceTimeout,
    service,
)
from eshopclaude.s06_tool_design.tool_errors import (
    BUSINESS,
    PERMISSION,
    TRANSIENT,
    VALIDATION,
    text_result,
    tool_error,
)

REFUND_DAYS = 30  # point 1 of data/refund_policy.md
EMAIL = re.compile(r"[^@\s]+@[^@\s]+\.[^@\s]+")
SUMMARY_FIELDS = (
    "customer_id",
    "root_cause",
    "refund_amount",
    "recommended_action",
)

# The short versions, for comparison. No server registers them. With
# these, "find my order" fits two tools, and nothing says what a tool
# takes, what it returns, or when to use the other one.
ONE_LINE = {
    "get_customer": "Finds customer data.",
    "lookup_order": "Finds order data.",
    "process_refund": "Processes a refund.",
    "escalate_to_human": "Escalates the case.",
}

DESCRIPTIONS = {
    "get_customer": (
        "Verify who the customer is: look up one customer of the "
        "EShopClaude shop by email address. Use it first in every "
        "support conversation, before any other tool. Input: the "
        "email address as the customer wrote it, for example "
        "anna.keller@example.com. A name is not enough, because two "
        "customers can have the same name. It returns found=true "
        "with the customer (buyerId, name, email) and orderIds, the "
        "numbers of all orders of this customer. orderIds can be an "
        "empty list: then this customer has no orders, and that is "
        "not an error. It returns found=false when no customer has "
        "this email: ask the customer to check the address. It does "
        "not return the items, the status or the total of an order: "
        "use lookup_order with one order number for that."
    ),
    "lookup_order": (
        "Read one order of the EShopClaude shop by its order number. "
        "Use it after get_customer, when the customer asks about the "
        "status, the delivery, the items or the total of one order, "
        "and before any refund. Input: the order number as a whole "
        "number, for example 5004, without # in front. If the "
        "customer gives no number, take it from orderIds of "
        "get_customer, or ask. It returns found=true with the order: "
        "buyerId, status (Processing, Shipped or Delivered), "
        "createdAt, shippedAt, deliveredAt, lines and total in US "
        "dollars. It returns found=false when no order has this "
        "number. It does not find a customer, and it takes no email: "
        "use get_customer for that. Share details of an order only "
        "when its buyerId is the buyerId of the verified customer."
    ),
    "process_refund": (
        "Refund money to the customer for one delivered order of the "
        "EShopClaude shop. Use it only after get_customer and "
        "lookup_order, when the verified customer asks for money "
        "back for an order of their own. Input: the order number as "
        "a whole number, for example 5004; the amount in US dollars "
        "as a number, for example 59.00, at most the total of the "
        "order; and the reason in a few words. It returns the refund "
        "with refundId, status and processedAt, or found=false when "
        "no order has this number. It does not cancel an order, and "
        "it does not ask a person: when a person must decide, use "
        "escalate_to_human. The tool checks the refund policy of the "
        "shop itself. When the policy says no, it returns a business "
        "error: do not call it again for this order, and give the "
        "customer the customerMessage of the error."
    ),
    "escalate_to_human": (
        "Hand the case over to a person of the support team: it "
        "opens one ticket. Use it when a refund is denied because a "
        "person must decide it, when the customer asks for a person, "
        "or when you cannot solve the case with the other tools. Do "
        "not use it for a question that lookup_order can answer. The "
        "person does not see this conversation: the four fields of "
        "the handoff summary are all that they get, and each one is "
        "required. Input: customer_id, the buyerId of the verified "
        "customer, for example buyer-1002; root_cause, what happened "
        "and why, with the order number; refund_amount in US "
        "dollars, 0 when the case is not about money; "
        "recommended_action, what the person should do next. It "
        "returns the ticket with ticketId, queue, status and "
        "createdAt."
    ),
}

ORDER_ID = {
    "type": "integer",
    "description": (
        "The order number as a whole number, for example 5004. "
        "No # in front, and no quotes."
    ),
}
SCHEMAS = {
    "get_customer": {
        "type": "object",
        "properties": {
            "email": {
                "type": "string",
                "description": (
                    "The email address of the customer, for example "
                    "anna.keller@example.com."
                ),
            },
        },
        "required": ["email"],
    },
    "lookup_order": {
        "type": "object",
        "properties": {"order_id": ORDER_ID},
        "required": ["order_id"],
    },
    "process_refund": {
        "type": "object",
        "properties": {
            "order_id": ORDER_ID,
            "amount": {
                "type": "number",
                "description": (
                    "The amount to refund in US dollars, for example "
                    "59.00. Above 0, and at most the total of the "
                    "order."
                ),
            },
            "reason": {
                "type": "string",
                "description": (
                    "Why the customer gets the money back, in a few "
                    "words, for example: the webcam arrived broken."
                ),
            },
        },
        "required": ["order_id", "amount", "reason"],
    },
    "escalate_to_human": refund_tools.ESCALATE_TO_HUMAN["input_schema"],
}


class InvalidInput(Exception):
    """The input of a tool call is not valid. The text says the fix."""


class PolicyViolation(Exception):
    """The refund policy of the shop says no."""

    def __init__(self, point: int, message: str, for_customer: str) -> None:
        super().__init__(message)
        self.point = point  # the point of data/refund_policy.md
        self.message = message
        self.for_customer = for_customer


def order_number(args: dict[str, Any]) -> int:
    """The order number of a call, or InvalidInput."""
    order_id = args.get("order_id")
    if not isinstance(order_id, int) or isinstance(order_id, bool):
        raise InvalidInput(
            "order_id must be the order number as a whole number, for "
            "example 5004, without # and without quotes. Correct the "
            "input and call the tool again."
        )
    if order_id <= 0:
        raise InvalidInput(
            "order_id must be above 0, for example 5004. Correct the "
            "input and call the tool again."
        )
    return order_id


def order_ids(buyer_id: str) -> list[int]:
    """The numbers of all orders of one customer. It can be empty."""
    return [
        order["id"]
        for order in shop_data.load_orders()
        if order["buyerId"] == buyer_id
    ]


def get_customer(args: dict[str, Any]) -> dict[str, Any]:
    """Find one customer by email, with the numbers of their orders."""
    email = args.get("email")
    if not isinstance(email, str) or not EMAIL.fullmatch(email.strip()):
        raise InvalidInput(
            "email must be one email address, for example "
            "anna.keller@example.com. If you do not have it, ask the "
            "customer for it. Then call the tool again."
        )
    service.reach("get_customer", READ_CUSTOMERS, args)
    found = section3.get_customer(email.strip())
    if found["found"]:
        # An empty list is a valid answer: a customer with no orders.
        found["orderIds"] = order_ids(found["customer"]["buyerId"])
    return found


def lookup_order(args: dict[str, Any]) -> dict[str, Any]:
    """Find one order by its order number."""
    order_id = order_number(args)
    service.reach("lookup_order", READ_ORDERS, args)
    return section3.lookup_order(order_id)


def check_refund_policy(order: dict[str, Any]) -> None:
    """Points 1 and 2 of the refund policy, or PolicyViolation."""
    number = order["id"]
    if order["status"] != "Delivered":
        raise PolicyViolation(
            2,
            f"Order {number} is not delivered yet: its status is "
            f"{order['status']}. The refund policy, point 2, allows "
            "no refund before the delivery. Do not call "
            "process_refund again for this order.",
            "We can refund an order only after it is delivered. "
            f"Order {number} is not delivered yet.",
        )
    delivered = date.fromisoformat(order["deliveredAt"][:10])
    days = (service.today - delivered).days
    if days > REFUND_DAYS:
        raise PolicyViolation(
            1,
            f"Order {number} was delivered {days} days ago. The "
            f"refund policy, point 1, allows a refund within "
            f"{REFUND_DAYS} days after the delivery. Do not call "
            "process_refund again for this order.",
            f"We can refund an order within {REFUND_DAYS} days after "
            f"its delivery. Order {number} was delivered {days} days "
            "ago.",
        )


def process_refund(args: dict[str, Any]) -> dict[str, Any]:
    """Refund one order, when the input and the policy allow it."""
    order_id = order_number(args)
    amount = args.get("amount")
    if not is_number(amount) or amount <= 0:
        raise InvalidInput(
            "amount must be a number above 0, in US dollars, for "
            "example 59.00. Correct the input and call the tool again."
        )
    reason = args.get("reason")
    if not isinstance(reason, str) or not reason.strip():
        raise InvalidInput(
            "reason must say in a few words why the customer gets "
            "the money back. Add it and call the tool again."
        )
    service.reach("process_refund", WRITE_REFUNDS, args)
    found = section3.lookup_order(order_id)
    if not found["found"]:
        return found
    total = found["order"]["total"]
    if amount > total:
        raise InvalidInput(
            f"amount is more than the total of order {order_id}, "
            f"which is {total:.2f} USD. Use an amount up to the "
            "total and call the tool again."
        )
    check_refund_policy(found["order"])
    return refund_tools.process_refund(order_id, amount, reason)


def escalate_to_human(args: dict[str, Any]) -> dict[str, Any]:
    """Open one ticket for a person, with a complete handoff summary."""
    missing = [
        name
        for name in SUMMARY_FIELDS
        if args.get(name) is None or args.get(name) == ""
    ]
    if missing:
        raise InvalidInput(
            "The handoff summary is not complete. Missing: "
            f"{', '.join(missing)}. The person sees only these four "
            "fields. Add what is missing and call the tool again."
        )
    if not is_number(args["refund_amount"]) or args["refund_amount"] < 0:
        raise InvalidInput(
            "refund_amount must be a number in US dollars, 0 or "
            "more. Use 0 when the case is not about money."
        )
    service.reach("escalate_to_human", WRITE_TICKETS, args)
    summary = refund_tools.HandoffSummary(
        **{name: args[name] for name in SUMMARY_FIELDS}
    )
    return refund_tools.escalate_to_human(summary)


def answer(work: Any, args: dict[str, Any]) -> dict[str, Any]:
    """Run one tool. Each kind of failure gets its own error result."""
    try:
        return text_result(work(args))
    except ServiceTimeout as error:
        again = error.attempt < MAX_ATTEMPTS
        step = (
            f"Call {error.tool} again with the same input."
            if again
            else f"Do not call {error.tool} again now. Tell the "
            "customer that our system does not answer at the moment, "
            "and that they can try again later."
        )
        return tool_error(
            TRANSIENT,
            f"The service behind {error.tool} did not answer in time. "
            f"This was attempt {error.attempt} of this call, and "
            f"{MAX_ATTEMPTS} attempts are allowed. {step}",
            retryable=again,
            attempt=error.attempt,
            maxAttempts=MAX_ATTEMPTS,
        )
    except InvalidInput as error:
        return tool_error(VALIDATION, str(error))
    except PolicyViolation as error:
        return tool_error(
            BUSINESS,
            error.message,
            customer_message=error.for_customer,
            policyPoint=error.point,
        )
    except PermissionMissing as error:
        hand_over = (
            ""
            if error.tool == "escalate_to_human"
            else " If the customer needs it, hand the case over with "
            "escalate_to_human."
        )
        return tool_error(
            PERMISSION,
            f"The account of this agent may not use {error.tool}: it "
            f"has no permission {error.permission}. Do not call "
            f"{error.tool} again.{hand_over}",
            missingPermission=error.permission,
        )


@tool(
    "get_customer",
    DESCRIPTIONS["get_customer"],
    SCHEMAS["get_customer"],
)
async def get_customer_tool(args: dict[str, Any]) -> dict[str, Any]:
    """Verify one customer by email."""
    return answer(get_customer, args)


@tool(
    "lookup_order",
    DESCRIPTIONS["lookup_order"],
    SCHEMAS["lookup_order"],
)
async def lookup_order_tool(args: dict[str, Any]) -> dict[str, Any]:
    """Read one order by its order number."""
    return answer(lookup_order, args)


@tool(
    "process_refund",
    DESCRIPTIONS["process_refund"],
    SCHEMAS["process_refund"],
)
async def process_refund_tool(args: dict[str, Any]) -> dict[str, Any]:
    """Refund one delivered order."""
    return answer(process_refund, args)


@tool(
    "escalate_to_human",
    DESCRIPTIONS["escalate_to_human"],
    SCHEMAS["escalate_to_human"],
)
async def escalate_to_human_tool(args: dict[str, Any]) -> dict[str, Any]:
    """Hand the case over to a person."""
    return answer(escalate_to_human, args)


SUPPORT_TOOLS = [
    get_customer_tool,
    lookup_order_tool,
    process_refund_tool,
    escalate_to_human_tool,
]
support_server = create_sdk_mcp_server(
    name=SERVER_NAME,
    version="2.0.0",
    tools=SUPPORT_TOOLS,
)
```

## Step 6: the agent and the demo

### `src/eshopclaude/s06_tool_design/support_agent.py` (exact content)

```python
"""The support agent with its designed tools, in the Claude Agent SDK.

The agent of Section 5 keeps its hooks: the refund gate, the limit
and the one format for tool results. This section changes its tools:
full descriptions, and a structured error for each kind of failure.
"""

from claude_agent_sdk import ClaudeAgentOptions

from eshopclaude.s03_agentic_loops.sdk_tools import SERVER_NAME
from eshopclaude.s05_workflow_control.refund_hooks import RefundGate
from eshopclaude.s05_workflow_control.support_agent import (
    ALLOWED_TOOLS,
    MAX_TURNS,
    build_hooks,
)
from eshopclaude.s06_tool_design.support_tools import support_server

SYSTEM_PROMPT = (
    "You are the support agent of the EShopClaude online shop. "
    "Verify the customer with get_customer before you look up an "
    "order or refund one. Answer only from the results of your "
    "tools. When a tool call is denied, read the reason and follow "
    "it. When a tool returns an error, read its message and follow "
    "it: call the tool again with the same input only when "
    "isRetryable is true. Be brief."
)


def build_options(
    system_prompt: str = SYSTEM_PROMPT, max_turns: int = MAX_TURNS
) -> ClaudeAgentOptions:
    """The configuration of the support agent, with the new tools."""
    return ClaudeAgentOptions(
        system_prompt=system_prompt,
        mcp_servers={SERVER_NAME: support_server},  # the designed tools
        tools=[],  # no built-in tool: only the tools of our server
        allowed_tools=ALLOWED_TOOLS,  # these run without a prompt
        permission_mode="dontAsk",  # never ask: deny what is not allowed
        hooks=build_hooks(RefundGate()),  # the rules of Section 5 stay
        max_turns=max_turns,  # a safety limit, not the way a run ends
        setting_sources=[],  # no settings, no hooks of this computer
        # Four tools: load every tool definition at the start, so the
        # model reads each description before it chooses a tool.
        env={"ENABLE_TOOL_SEARCH": "false"},
    )
```

### `src/eshopclaude/s06_tool_design/demo.py` (exact content)

```python
"""Four kinds of failure, and one empty result. No model is called.

Start it with: python -m eshopclaude.s06_tool_design.demo
The tool calls are prepared calls: we wrote them. The tools are the
real code of this section. Their handlers are called directly, so no
hook runs here, and the SDK does not check an input against the
schema here. The hooks are the topic of Section 5.
"""

import asyncio
import json
import textwrap
from typing import Any

from eshopclaude.s05_workflow_control import refund_tools
from eshopclaude.s06_tool_design import support_tools
from eshopclaude.s06_tool_design.ordering_service import (
    WRITE_REFUNDS,
    service,
)
from eshopclaude.s06_tool_design.tool_errors import (
    is_error,
    result_json,
    uniform_error,
)

DEMO_TIME = 1796722200  # a fixed clock: 2026-12-08T09:30:00Z
TOOLS = {tool.name: tool for tool in support_tools.SUPPORT_TOOLS}
WEBCAM = "The webcam arrived broken."
MOUSE = "The mouse arrived broken."


def call(name: str, tool_input: dict[str, Any]) -> dict[str, Any]:
    """One prepared tool call, straight to the handler of the tool."""
    return asyncio.run(TOOLS[name].handler(dict(tool_input)))


def show(name: str, tool_input: dict[str, Any]) -> None:
    """Print one call and what the agent would read."""
    print(f"  call: {name} {json.dumps(tool_input)}")
    result = call(name, tool_input)
    data = result_json(result)
    if not is_error(result):
        text = textwrap.shorten(json.dumps(data), width=150)
        print(f"  result, no error: {text}")
        return
    print(
        f"  ERROR  errorCategory: {data['errorCategory']}, "
        f"isRetryable: {json.dumps(data['isRetryable'])}"
    )
    for line in textwrap.wrap(data["message"], width=66):
        print(f"    {line}")
    if "customerMessage" in data:
        print("    For the customer:")
        for line in textwrap.wrap(data["customerMessage"], width=64):
            print(f"      {line}")


def main() -> None:
    """Run the five cases, each on a service that answers at first."""
    refund_tools.clock = lambda: DEMO_TIME
    refund_tools.REFUNDS.clear()
    print("Prepared tool calls. No model is called, and no hook runs.")

    print()
    print("Case 1, transient: the order service times out once")
    service.reset()
    service.time_out("lookup_order", times=1)
    show("lookup_order", {"order_id": 5004})
    print("  the same call again:")
    show("lookup_order", {"order_id": 5004})

    print()
    print("Case 2, validation: the email address is not complete")
    service.reset()
    show("get_customer", {"email": "david.okafor@example"})

    print()
    print("Case 3, business: the order is not delivered yet")
    service.reset()
    refund = {"order_id": 5008, "amount": 24.99, "reason": MOUSE}
    show("process_refund", refund)

    print()
    print("Case 4, permission: this account may not refund")
    service.reset()
    service.granted.discard(WRITE_REFUNDS)
    refund = {"order_id": 5004, "amount": 59.00, "reason": WEBCAM}
    show("process_refund", refund)

    print()
    print("Case 5, not an error: a customer without orders")
    service.reset()
    show("get_customer", {"email": "lena.novak@example.com"})

    print()
    print("For comparison, the anti-pattern: one text for every failure")
    print(f"  {result_json(uniform_error())}")
    amounts = [refund["amount"] for refund in refund_tools.REFUNDS]
    print()
    print(f"Refunds that the tool recorded: {amounts}")


if __name__ == "__main__":
    main()
```

## Step 7: the tests

Create the folder `tests/s06_tool_design/`. No test calls a model.

### `tests/s06_tool_design/conftest.py` (exact content)

```python
"""Shared set-up of the tests of Section 6. No test calls a model."""

import asyncio
from typing import Any

import pytest

from eshopclaude.s05_workflow_control import refund_tools
from eshopclaude.s06_tool_design import support_tools
from eshopclaude.s06_tool_design.ordering_service import service
from eshopclaude.s06_tool_design.tool_errors import is_error, result_json

FIXED_TIME = 1796722200  # 2026-12-08T09:30:00Z
TOOLS = {tool.name: tool for tool in support_tools.SUPPORT_TOOLS}


@pytest.fixture(autouse=True)
def clean_start(monkeypatch):
    """Every test starts with a service that answers, and no refund."""
    service.reset()
    refund_tools.REFUNDS.clear()
    refund_tools.ESCALATIONS.clear()
    monkeypatch.setattr(refund_tools, "clock", lambda: FIXED_TIME)
    yield
    service.reset()
    refund_tools.REFUNDS.clear()
    refund_tools.ESCALATIONS.clear()


@pytest.fixture
def call():
    """Call the handler of one tool directly.

    In a run the SDK first checks the input against the schema of the
    tool. An input of the wrong type never reaches the handler there.
    """

    def run(name: str, tool_input: dict[str, Any]) -> tuple[bool, Any]:
        result = asyncio.run(TOOLS[name].handler(dict(tool_input)))
        return is_error(result), result_json(result)

    return run
```

### `tests/s06_tool_design/test_tool_errors.py` (exact content)

```python
"""Tests of the error builder: one shape for every failed tool call."""

import json

import pytest

from eshopclaude.s06_tool_design.tool_errors import (
    BUSINESS,
    CATEGORIES,
    PERMISSION,
    TRANSIENT,
    VALIDATION,
    error_fields,
    is_error,
    result_json,
    text_result,
    tool_error,
    uniform_error,
)


def test_the_guide_names_four_kinds_of_failure() -> None:
    assert CATEGORIES == (TRANSIENT, VALIDATION, BUSINESS, PERMISSION)


@pytest.mark.parametrize("category", CATEGORIES)
def test_an_error_result_has_the_flag_and_three_fields(category) -> None:
    result = tool_error(category, "What happened, and what to do.")
    assert result["is_error"] is True  # the MCP flag, as Python writes it
    assert "isError" not in result  # that spelling is for TypeScript
    assert [block["type"] for block in result["content"]] == ["text"]
    error = json.loads(result["content"][0]["text"])
    assert error == {
        "errorCategory": category,
        "isRetryable": False,
        "message": "What happened, and what to do.",
    }


def test_only_a_transient_error_can_be_retryable() -> None:
    again = tool_error(TRANSIENT, "Try again.", retryable=True)
    assert result_json(again)["isRetryable"] is True
    for category in (VALIDATION, BUSINESS, PERMISSION):
        with pytest.raises(ValueError):
            tool_error(category, "No.", retryable=True)


def test_an_unknown_category_is_refused() -> None:
    with pytest.raises(ValueError):
        tool_error("unknown", "No such kind.")


def test_a_business_error_can_carry_a_text_for_the_customer() -> None:
    result = tool_error(
        BUSINESS,
        "The policy says no.",
        customer_message="We cannot refund this order.",
        policyPoint=2,
    )
    error = result_json(result)
    assert error["customerMessage"] == "We cannot refund this order."
    assert error["policyPoint"] == 2
    assert error["isRetryable"] is False
    plain = result_json(tool_error(BUSINESS, "The policy says no."))
    assert "customerMessage" not in plain


def test_a_result_without_the_flag_is_not_an_error() -> None:
    empty = text_result({"found": True, "orderIds": []})
    assert "is_error" not in empty
    assert is_error(empty) is False
    assert result_json(empty) == {"found": True, "orderIds": []}


def test_a_uniform_error_gives_the_agent_nothing_to_choose_from() -> None:
    """The anti-pattern: a timeout and a policy rule read the same."""
    result = uniform_error()
    assert is_error(result) is True
    text = result_json(result)
    assert isinstance(text, str)  # no JSON: no category, no retry flag
    for name in ("errorCategory", "isRetryable", "transient", "business"):
        assert name not in text


def test_the_fields_of_an_error_are_found_also_behind_other_words() -> None:
    result = tool_error(BUSINESS, "The policy says no.", policyPoint=1)
    text = result["content"][0]["text"]
    assert error_fields(text)["errorCategory"] == "business"
    wrapped = error_fields(f"Tool error: {text} (end)")
    assert wrapped == error_fields(text)
    assert error_fields("Operation failed") is None
    assert error_fields('{"found": false}') is None  # no error
    assert error_fields("Input validation error: {broken") is None
    assert error_fields(None) is None
```

### `tests/s06_tool_design/test_support_tools.py` (exact content)

```python
"""Tests of the four tools: one test for each kind of failure, and
one for the empty result that is not a failure."""

from datetime import date

import pytest

from eshopclaude.s05_workflow_control import refund_tools
from eshopclaude.s06_tool_design.ordering_service import (
    ALL_PERMISSIONS,
    MAX_ATTEMPTS,
    READ_CUSTOMERS,
    READ_ORDERS,
    WRITE_REFUNDS,
    WRITE_TICKETS,
    service,
)

DAVID = "david.okafor@example.com"
REFUND_5004 = {"order_id": 5004, "amount": 59.00, "reason": "Broken."}
SUMMARY = {
    "customer_id": "buyer-1003",
    "root_cause": "Order 5005 arrived damaged.",
    "refund_amount": 677.99,
    "recommended_action": "Review the claim and refund the order.",
}


# The four kinds of failure


def test_transient_a_timeout_can_be_tried_once_more(call) -> None:
    service.time_out("lookup_order", times=1)
    failed, error = call("lookup_order", {"order_id": 5004})
    assert failed is True
    assert error["errorCategory"] == "transient"
    assert error["isRetryable"] is True
    assert error["attempt"] == 1 and error["maxAttempts"] == MAX_ATTEMPTS
    assert "Call lookup_order again with the same input" in error["message"]
    failed, data = call("lookup_order", {"order_id": 5004})  # the retry
    assert failed is False
    assert data["order"]["id"] == 5004


def test_transient_the_second_timeout_in_a_row_ends_the_retries(call) -> None:
    service.time_out("lookup_order", times=2)
    _, first = call("lookup_order", {"order_id": 5004})
    failed, second = call("lookup_order", {"order_id": 5004})
    assert first["isRetryable"] is True
    assert failed is True
    assert second["errorCategory"] == "transient"
    assert second["isRetryable"] is False  # no third try
    assert second["attempt"] == 2
    assert "Do not call lookup_order again now" in second["message"]


def test_transient_the_count_is_for_one_call_and_ends_with_an_answer(
    call,
) -> None:
    service.time_out("lookup_order", times=1)
    _, first = call("lookup_order", {"order_id": 5004})
    assert first["attempt"] == 1
    call("lookup_order", {"order_id": 5004})  # it answers
    service.time_out("lookup_order", times=1)
    _, again = call("lookup_order", {"order_id": 5004})
    assert again["attempt"] == 1 and again["isRetryable"] is True
    service.time_out("lookup_order", times=1)
    _, other = call("lookup_order", {"order_id": 5003})  # another order
    assert other["attempt"] == 1


@pytest.mark.parametrize(
    "name, tool_input, word",
    [
        ("lookup_order", {"order_id": "#5004"}, "whole number"),
        ("lookup_order", {"order_id": "5004"}, "whole number"),
        ("lookup_order", {"order_id": True}, "whole number"),
        ("lookup_order", {"order_id": -1}, "above 0"),
        ("lookup_order", {}, "whole number"),
        ("get_customer", {"email": "David Okafor"}, "email address"),
        ("get_customer", {"email": ""}, "email address"),
        ("process_refund", {**REFUND_5004, "amount": 0}, "above 0"),
        ("process_refund", {**REFUND_5004, "amount": "59"}, "above 0"),
        ("process_refund", {**REFUND_5004, "reason": " "}, "reason"),
    ],
)
def test_validation_a_bad_input_says_how_to_correct_it(
    call, name, tool_input, word
) -> None:
    failed, error = call(name, tool_input)
    assert failed is True
    assert error["errorCategory"] == "validation"
    assert error["isRetryable"] is False  # the same input fails again
    assert word in error["message"]
    assert "again" in error["message"]  # after the correction
    assert refund_tools.REFUNDS == []


def test_validation_an_amount_above_the_total_names_the_total(call) -> None:
    failed, error = call("process_refund", {**REFUND_5004, "amount": 100})
    assert failed is True
    assert error["errorCategory"] == "validation"
    assert "78.90 USD" in error["message"]
    assert refund_tools.REFUNDS == []
    failed, refund = call("process_refund", {**REFUND_5004, "amount": 78.90})
    assert failed is False and refund["amount"] == 78.90


def test_validation_a_handoff_summary_with_a_missing_field(call) -> None:
    summary = {**SUMMARY, "root_cause": ""}
    del summary["recommended_action"]
    failed, error = call("escalate_to_human", summary)
    assert failed is True
    assert error["errorCategory"] == "validation"
    assert "root_cause, recommended_action" in error["message"]
    assert refund_tools.ESCALATIONS == []
    failed, ticket = call("escalate_to_human", {**SUMMARY, "refund_amount": 0})
    assert failed is False and ticket["status"] == "Open"


def test_business_no_refund_before_the_delivery(call) -> None:
    refund = {"order_id": 5008, "amount": 24.99, "reason": "Broken."}
    failed, error = call("process_refund", refund)
    assert failed is True
    assert error["errorCategory"] == "business"
    assert error["isRetryable"] is False
    assert error["policyPoint"] == 2
    assert "Do not call process_refund again" in error["message"]
    assert "not delivered yet" in error["customerMessage"]
    assert refund_tools.REFUNDS == []


def test_business_no_refund_more_than_30_days_after_the_delivery(
    call,
) -> None:
    refund = {"order_id": 5007, "amount": 89.00, "reason": "Broken."}
    failed, error = call("process_refund", refund)
    assert failed is True
    assert error["errorCategory"] == "business"
    assert error["isRetryable"] is False
    assert error["policyPoint"] == 1
    assert "85 days ago" in error["customerMessage"]
    assert refund_tools.REFUNDS == []


def test_business_day_30_is_inside_the_policy_and_day_31_is_not(call) -> None:
    # Order 5004 was delivered on 29 Nov 2026.
    service.today = date(2026, 12, 29)  # day 30
    failed, _ = call("process_refund", REFUND_5004)
    assert failed is False
    service.today = date(2026, 12, 30)  # day 31
    failed, error = call("process_refund", REFUND_5004)
    assert failed is True and error["policyPoint"] == 1


@pytest.mark.parametrize(
    "name, tool_input, permission",
    [
        ("get_customer", {"email": DAVID}, READ_CUSTOMERS),
        ("lookup_order", {"order_id": 5004}, READ_ORDERS),
        ("process_refund", REFUND_5004, WRITE_REFUNDS),
        ("escalate_to_human", SUMMARY, WRITE_TICKETS),
    ],
)
def test_permission_a_missing_permission_is_never_retried(
    call, name, tool_input, permission
) -> None:
    service.granted.discard(permission)
    failed, error = call(name, tool_input)
    assert failed is True
    assert error["errorCategory"] == "permission"
    assert error["isRetryable"] is False
    assert error["missingPermission"] == permission
    assert f"Do not call {name} again" in error["message"]
    assert refund_tools.REFUNDS == [] and refund_tools.ESCALATIONS == []
    service.granted = set(ALL_PERMISSIONS)
    failed, _ = call(name, tool_input)
    assert failed is False


def test_permission_a_refund_that_is_refused_points_to_a_person(call) -> None:
    service.granted.discard(WRITE_REFUNDS)
    _, error = call("process_refund", REFUND_5004)
    assert "escalate_to_human" in error["message"]
    service.granted = set(ALL_PERMISSIONS) - {WRITE_TICKETS}
    _, error = call("escalate_to_human", SUMMARY)
    assert "hand the case over" not in error["message"]  # no circle


# Not a failure


def test_empty_a_customer_without_orders_is_not_an_error(call) -> None:
    failed, data = call("get_customer", {"email": "lena.novak@example.com"})
    assert failed is False
    assert data["found"] is True
    assert data["customer"]["buyerId"] == "buyer-1006"
    assert data["orderIds"] == []  # a valid answer: no orders


def test_empty_is_not_the_same_answer_as_a_timeout(call) -> None:
    """An access failure and an empty result must never look alike."""
    service.time_out("get_customer", times=1)
    failed, error = call("get_customer", {"email": "lena.novak@example.com"})
    assert failed is True and error["errorCategory"] == "transient"
    assert "orderIds" not in error  # we do not know: we could not ask
    failed, data = call("get_customer", {"email": "lena.novak@example.com"})
    assert failed is False and data["orderIds"] == []  # now we know


def test_no_match_is_an_answer_and_not_an_error(call) -> None:
    failed, data = call("get_customer", {"email": "nobody@example.com"})
    assert failed is False and data["found"] is False
    failed, data = call("lookup_order", {"order_id": 9999})
    assert failed is False and data == {"found": False, "order_id": 9999}
    failed, data = call("process_refund", {**REFUND_5004, "order_id": 9999})
    assert failed is False and data["found"] is False
    assert refund_tools.REFUNDS == []


# When nothing fails


def test_get_customer_returns_the_customer_and_order_numbers(call) -> None:
    failed, data = call("get_customer", {"email": " David.Okafor@Example.com"})
    assert failed is False
    assert data["customer"]["buyerId"] == "buyer-1002"
    assert data["orderIds"] == [5003, 5004]


def test_a_refund_inside_the_policy_is_recorded(call) -> None:
    failed, refund = call("process_refund", REFUND_5004)
    assert failed is False
    assert refund["refundId"] == "rf-5004-1" and refund["amount"] == 59.00
    assert [one["orderId"] for one in refund_tools.REFUNDS] == [5004]


def test_a_check_of_the_input_comes_before_the_service(call) -> None:
    """A bad input never reaches a service that is down."""
    service.time_out("lookup_order", times=1)
    _, error = call("lookup_order", {"order_id": "#5004"})
    assert error["errorCategory"] == "validation"
    assert service.timeouts["lookup_order"] == 1  # still waiting
```

### `tests/s06_tool_design/test_descriptions.py` (exact content)

```python
"""Tests of the tool descriptions: a checklist that we can run.

No test can say which tool a model will choose. These tests check
what a description holds, by the list of the exam guide and of the
documentation: what the tool does, when to use it, what it takes with
an example, what it returns, and when to use the other tool.
"""

import re

import pytest

from eshopclaude.s06_tool_design import support_tools
from eshopclaude.s06_tool_design.support_tools import (
    DESCRIPTIONS,
    ONE_LINE,
    SCHEMAS,
    SUPPORT_TOOLS,
)

NAMES = ["get_customer", "lookup_order", "process_refund", "escalate_to_human"]
# For each tool: the tool that is easy to confuse with it.
NEIGHBOUR = {
    "get_customer": "lookup_order",
    "lookup_order": "get_customer",
    "process_refund": "escalate_to_human",
    "escalate_to_human": "lookup_order",
}
EXAMPLE_INPUT = {
    "get_customer": "anna.keller@example.com",
    "lookup_order": "5004",
    "process_refund": "59.00",
    "escalate_to_human": "buyer-1002",
}


def sentences(text: str) -> list[str]:
    """The sentences of a description. An address is not an end."""
    return [part for part in re.split(r"(?<=[.:]) (?=[A-Z])", text) if part]


def test_the_server_registers_the_full_descriptions() -> None:
    assert [tool.name for tool in SUPPORT_TOOLS] == NAMES
    for tool in SUPPORT_TOOLS:
        assert tool.description == DESCRIPTIONS[tool.name]
        assert tool.description != ONE_LINE[tool.name]
        assert tool.input_schema == SCHEMAS[tool.name]


@pytest.mark.parametrize("name", NAMES)
def test_a_full_description_has_at_least_four_sentences(name) -> None:
    assert len(sentences(DESCRIPTIONS[name])) >= 4
    assert len(sentences(ONE_LINE[name])) == 1


@pytest.mark.parametrize("name", NAMES)
def test_a_full_description_says_when_to_use_the_tool(name) -> None:
    assert "Use it" in DESCRIPTIONS[name]


@pytest.mark.parametrize("name", NAMES)
def test_a_full_description_says_what_the_tool_takes_and_returns(
    name,
) -> None:
    text = DESCRIPTIONS[name]
    assert "Input:" in text
    assert EXAMPLE_INPUT[name] in text  # an example of the format
    assert "It returns" in text


@pytest.mark.parametrize("name", NAMES)
def test_a_full_description_draws_the_line_to_its_neighbour(name) -> None:
    """The boundary: what this tool does not do, and which one does."""
    text = DESCRIPTIONS[name]
    assert re.search(r"It does not|Do not use it", text)
    assert f"use {NEIGHBOUR[name]}" in text or (
        f"that {NEIGHBOUR[name]}" in text
    )


def test_the_description_of_get_customer_names_the_empty_result() -> None:
    text = DESCRIPTIONS["get_customer"]
    assert "empty list" in text and "not an error" in text
    assert "found=false" in text


def test_the_one_line_versions_of_the_confusing_pair_differ_in_one_word(
) -> None:
    """The anti-pattern that the guide names: near-identical texts."""
    first = ONE_LINE["get_customer"].split()
    second = ONE_LINE["lookup_order"].split()
    assert len(first) == len(second)
    differ = [a for a, b in zip(first, second) if a != b]
    assert len(differ) == 1


@pytest.mark.parametrize("name", NAMES)
def test_every_parameter_has_a_description(name) -> None:
    schema = SCHEMAS[name]
    assert schema["type"] == "object"
    assert set(schema["required"]) == set(schema["properties"])
    for parameter in schema["properties"].values():
        assert len(parameter["description"]) > 20


def test_the_tools_keep_the_names_of_the_guide_scenario() -> None:
    assert set(DESCRIPTIONS) == set(ONE_LINE) == set(NAMES)
    assert support_tools.SERVER_NAME == "ordering"
```

### `tests/s06_tool_design/test_support_agent.py` (exact content)

```python
"""Tests of the options of the agent, and of the hooks with the new
tools. The runner of Section 5 stands in for the SDK."""

from eshopclaude.s05_workflow_control import refund_tools
from eshopclaude.s05_workflow_control.hook_runner import HookRunner
from eshopclaude.s06_tool_design import demo, support_tools
from eshopclaude.s06_tool_design.ordering_service import service
from eshopclaude.s06_tool_design.support_agent import (
    SYSTEM_PROMPT,
    build_options,
)

DAVID = "david.okafor@example.com"
MARIA = "maria.rossi@example.com"
REFUND_5004 = {"order_id": 5004, "amount": 59.00, "reason": "Broken."}


def runner() -> HookRunner:
    """One session: the hooks of the options, and the new tools."""
    return HookRunner(build_options(), support_tools.SUPPORT_TOOLS)


def test_the_options_hold_the_new_server_and_only_its_four_tools() -> None:
    options = build_options()
    assert options.mcp_servers == {"ordering": support_tools.support_server}
    assert options.tools == []
    assert options.allowed_tools == [
        "mcp__ordering__get_customer",
        "mcp__ordering__lookup_order",
        "mcp__ordering__process_refund",
        "mcp__ordering__escalate_to_human",
    ]
    assert options.permission_mode == "dontAsk"
    assert options.setting_sources == []


def test_every_tool_definition_is_loaded_at_the_start() -> None:
    assert build_options().env == {"ENABLE_TOOL_SEARCH": "false"}


def test_the_system_prompt_says_how_to_read_an_error() -> None:
    assert "isRetryable" in SYSTEM_PROMPT
    assert "500" not in SYSTEM_PROMPT  # the limit stays in the hook


def test_the_hooks_of_section_5_are_still_registered() -> None:
    hooks = build_options().hooks
    before = hooks["PreToolUse"][0]
    assert before.matcher == "mcp__ordering__process_refund"
    assert before.on_failure == "block"
    names = [hook.__name__ for hook in before.hooks]
    assert names == ["require_customer", "limit_refund"]
    after = [matcher.matcher for matcher in hooks["PostToolUse"]]
    assert after == ["mcp__ordering__get_customer", "mcp__ordering__.*"]


def test_the_gate_still_blocks_a_refund_before_the_customer() -> None:
    outcome = runner().call("process_refund", REFUND_5004)
    assert outcome.denied is True
    assert "Call get_customer first" in outcome.reason
    assert refund_tools.REFUNDS == []


def test_the_gate_reads_the_new_result_of_get_customer() -> None:
    """get_customer returns orderIds now. The gate still finds the ID."""
    one = runner()
    customer = one.call("get_customer", {"email": DAVID})
    assert customer.data["orderIds"] == [5003, 5004]
    refund = one.call("process_refund", REFUND_5004)
    assert refund.denied is False
    assert refund.data["status"] == "Refunded"  # one format, by the hook
    assert refund.changed is True
    assert [item["amount"] for item in refund_tools.REFUNDS] == [59.00]


def test_the_limit_hook_still_stops_a_refund_above_500_dollars() -> None:
    one = runner()
    one.call("get_customer", {"email": MARIA})
    refund = {"order_id": 5005, "amount": 677.99, "reason": "Damaged."}
    outcome = one.call("process_refund", refund)
    assert outcome.denied is True
    assert "escalate_to_human" in outcome.reason
    assert refund_tools.REFUNDS == []


def test_a_hook_decides_before_the_tool_and_the_tool_after_it() -> None:
    """The order of the two layers: the hooks, then the tool's own rules."""
    one = runner()
    refund = {"order_id": 5008, "amount": 24.99, "reason": "Broken."}
    before = one.call("process_refund", refund)
    assert before.denied is True  # the gate: no customer yet
    one.call("get_customer", {"email": "kenji.tanaka@example.com"})
    after = one.call("process_refund", refund)
    assert after.denied is False  # the hooks let it pass
    assert after.data["errorCategory"] == "business"  # the tool says no
    assert after.changed is False  # the format hook leaves an error alone
    assert refund_tools.REFUNDS == []


def test_a_failed_lookup_does_not_open_the_gate() -> None:
    one = runner()
    service.time_out("get_customer", times=1)
    failed = one.call("get_customer", {"email": DAVID})
    assert failed.data["errorCategory"] == "transient"
    outcome = one.call("process_refund", REFUND_5004)
    assert outcome.denied is True  # no customer was verified


def test_the_demo_shows_each_kind_of_failure_and_the_empty_result(
    capsys,
) -> None:
    demo.main()
    out = capsys.readouterr().out
    assert out.startswith("Prepared tool calls. No model is called")
    for kind in ("transient", "validation", "business", "permission"):
        assert f"errorCategory: {kind}" in out
    assert out.count("isRetryable: true") == 1
    assert out.count("ERROR") == 4
    assert "david.okafor@example\"" in out  # an input the schema allows
    assert '"orderIds": []' in out
    assert "Operation failed" in out
    assert out.rstrip().endswith("Refunds that the tool recorded: []")
```

## Step 8: build and test

```text
python -m compileall -q src
python -m pytest -q
python -m eshopclaude.s06_tool_design.demo
```

The second command must end with `211 passed`. The third command prints five cases: four of them hold a line that starts with `  ERROR`, case 5 holds `"orderIds": []`, and the last line is `Refunds that the tool recorded: []`.

**If a test fails, do not weaken the test and do not change a block "exact content".** Stop, and tell me the name of the test and its error.

## Step 9: the README files, and one comment

Create the README of the section:

### `src/eshopclaude/s06_tool_design/README.md` (exact content)

````markdown
# Section 6: tool descriptions and structured errors (task statements 2.1 and 2.2)

The support agent of the EShopClaude shop has four tools and the hooks of Section 5. This example designs the interface of the tools:

1. **A full description for each tool.** The description is what the model reads to choose a tool. It says what the tool does, when to use it, what it takes and returns, and when to use the other tool.
2. **A structured error for each kind of failure.** A tool that fails still answers. Its result says what kind of failure it was, whether the same call can work later, and what to do next.

## What the example shows

- `support_tools.py`: the four tools. `DESCRIPTIONS` holds the full description of each tool, and `ONE_LINE` a one-line version for comparison, which no server uses. The function `answer` runs one tool and turns each kind of failure into its error result.
- `tool_errors.py`: the error builder `tool_error`. An error result is one text block of JSON with `errorCategory`, `isRetryable` and `message`, and the error flag. A business error also has `customerMessage`, a text for the customer. `uniform_error` is the anti-pattern, for comparison: one text for every failure.
- `ordering_service.py`: stands in for the services of the shop. The sample data is a set of files, and a file never times out. So a test, the demo or a lab run tells this class to time out, or takes one permission away.
- `support_agent.py`: the options of the agent. The hooks of Section 5 stay: the refund gate, the limit and the one format for tool results. One line is new: every tool definition is loaded at the start of a run.
- `demo.py`: four kinds of failure and one empty result, with prepared tool calls.

## The four kinds of failure

| Kind | Example here | `isRetryable` | What the message tells the agent |
| --- | --- | --- | --- |
| `transient` | The order service times out | `true` for the first timeout, `false` for the second one in a row | Call again with the same input; after the second timeout, stop and tell the customer |
| `validation` | An email address that is not complete; an amount above the total of the order; an empty field of the handoff summary | `false` | How to correct the input |
| `business` | A refund before the delivery, or more than 30 days after it (`data/refund_policy.md`, points 1 and 2) | `false` | Not to call again for this order; `customerMessage` is the text for the customer |
| `permission` | The account of the agent has no permission `refunds:write` | `false` | Not to call again; to hand the case over |

`isRetryable` answers one question: can the same call work later? Only a transient error can. After a validation error the agent corrects the input, and that is a new call.

**Not a failure:** a customer without orders. `get_customer` returns `found=true` with an empty list `orderIds`, and no error flag. An unknown email or order number returns `found=false`, and no error flag. "We could not ask" and "we asked, and there is nothing" are two different answers.

## The names: the exam guide, MCP and Python

- The flag of a failed tool call is `isError` in the MCP specification, and the exam guide uses this name. A Python handler of the Claude Agent SDK writes it as `"is_error": True`.
- `errorCategory` and `isRetryable` are example names of the exam guide. The guide also writes `retriable`. They are not fields of the MCP specification: they are JSON in the text of the result.
- `customerMessage`, `policyPoint`, `attempt`, `maxAttempts` and `missingPermission` are names of this example.

## Run it yourself

Set up the repository once, as the README in the root says. Then:

```text
git checkout s06-tool-errors
python -m pip install -e ".[dev]"
python -m pytest tests/s06_tool_design -q
python -m eshopclaude.s06_tool_design.demo
```

## What you should see

- The tests pass. They need no API key. There is one test for each kind of failure, and one for the empty result.
- The demo prints five cases. Cases 1 to 4 show the line `ERROR` with the category and the retry flag: transient (and the same call again, which answers), validation, business (with the text for the customer) and permission. Case 5 is no error: a customer with `"orderIds": []`.
- The tool calls of the demo are prepared calls: we wrote them. The tools are the real code. The demo shows how the code works, not what a model does. Lab 1, from the tag `lab1-support-agent`, runs these failures with a real model.

## What this example does not do

- **The SDK checks the input first.** In a run, the Claude Agent SDK checks every input against the input schema of the tool before it calls our code. An input of the wrong type, such as `"#5004"` for the order number, or an input without a required field, gets the SDK's own answer: an error result with a plain text that starts with `Input validation error:`, and without our fields. Our validation errors cover what a schema cannot say: an email address that is not complete, an amount above the total of the order. The tools also check the types themselves, for a caller that does not go through the SDK. (Read in the package, version 0.2.199: the documentation says that a handler receives validated arguments.)
- No test can say which tool a model chooses. The tests of the descriptions check a list: what a description holds. Only a run with a model shows the choice.
- The services are not real. `ordering_service.py` makes a timeout and a missing permission on request. In a real system these errors come from the network and from the service.
- The count of timeouts is kept in this process, for one call with the same input. A real system keeps such a count where every instance of the agent can read it.
- An error that the code does not expect is not caught by `answer`. The SDK then gives the model the raw error text, with the error flag. A real tool logs such an error.
- The sample data has its own calendar: in the shop it is always 8 Dec 2026 (`SHOP_TODAY`). So the 30 days of the refund policy give the same result whenever you run the example.
- The limit of 500.00 USD is not in a tool description and not in the system prompt. It is in the hook of Section 5.
- The data has one more customer than in Section 5: Lena Novak, who has no orders. The course added her for the empty result.
````

Then make these small changes:

1. In `README.md` in the root, in the list "What is real, and what the course adds", add the line of the text block below, after the line on the two support tools.

```text
- **The course also adds one customer without orders,** Lena Novak (`buyer-1006`), for the empty result of Section 6.
```

2. In `README.md` in the root, add one row at the end of the table "Checkpoints": the tag `s06-tool-errors`, and the text `Section 6: the four support tools with full descriptions, and a structured error result for each kind of failure`.
3. In `README.md` in the root, add one row to the table "Folders", after the row of `s05_workflow_control`: the folder `src/eshopclaude/s06_tool_design/`, and the text `Section 6: tool descriptions and structured errors. Its own README says how to run it`.
4. In `prompts/README.md`, add one row at the end of the table: the file `10_s06-tool-errors.md`, the tag `s06-tool-errors`, and the text `Section 6: full tool descriptions, one error builder, four kinds of failure and the empty result`.
5. In `src/eshopclaude/s05_workflow_control/support_agent.py`, the docstring at the top says "three hooks". The file registers four hook functions. Change the two words to "four hooks", and nothing else in that file.

## Step 10: keep the output, commit and tag

Create `test-runs/s06-tool-errors.txt` with: the date and time, the output of `python --version`, the version of `claude_agent_sdk`, and the three commands of step 8, each with its exit code and its full output, as this computer printed it.

The prompt files 11 and 12 belong to the next commits, so they stay out of this one:

```text
git add -A
git reset -q -- prompts/11_ce05-four-kinds-of-failure.md prompts/12_lab1-support-agent.md
git commit -m "s06-tool-errors: the four support tools with full descriptions, one error builder and a structured error for each kind of failure"
git tag s06-tool-errors
```

Do not push.

## Step 11: report

Tell me, in a few lines: the version of the SDK, the last line of the test run, the last line of the demo, the output of `git log --oneline -3` and of `git tag`, and anything that did not go as this prompt says.

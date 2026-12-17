# Prompt 05: a coordinator with two subagents (tag `s04-coordinator`)

This prompt builds the first example of Section 4: a research coordinator that delegates to two subagents, with the Claude Agent SDK. It starts from the tag `s03-sdk-agent`.

The case: the catalog team of the shop asks which suppliers can deliver USB-C docking stations, and how their prices compare with what the shop sells today. A coordinator splits the question. One subagent searches the catalog, and one reads supplier documents.

The example teaches four things:

1. An `AgentDefinition` holds what the exam guide lists for one kind of subagent: a description, a system prompt and its tool restrictions.
2. The field `tools` of a definition gives a subagent only the tools of its role.
3. The coordinator needs the tool that starts subagents. The exam guide calls it `Task`; today its name is `Agent`.
4. A subagent sees only the prompt that the coordinator writes for it, and only its final report comes back.

This prompt has **two phases**. Between them I make one live run with my API key, in my own terminal. You never need the key, and you never make the live run yourself.

## Rules

1. Work only in this folder, the root of the repository. Change no file in `prompts/`, but the one row of the last step. Change no file of an earlier checkpoint and no file in `exercises/`, except the files that this prompt names.
2. Create exactly the files of this prompt. **Copy every block "exact content" as it is.** These files were tested before this prompt was written, with `claude-agent-sdk` 0.2.198 on Python 3.10.
3. Keep every line of Python at 79 characters or less: the code is shown in a video.
4. **The installed package decides the names.** If a name of this prompt does not exist in the installed package `claude_agent_sdk` (a class, a field, an option), do not guess and do not rewrite the file: stop, and tell me the name and what the package has instead.
5. Never read, print or write an API key, a token or the value of an environment variable. A live run script may only test whether `ANTHROPIC_API_KEY` is set.
6. The Python command is `python`. When a command fails, stop and tell me the error.
7. Do not push.

# Phase A: the data, the code and its tests

## Step A1: check the starting point

Run `git status`, `git tag` (it lists `s00-start`, `s03-loop` and `s03-sdk-agent`) and `python -m pytest -q` (`30 passed`). The only changes that `git status` shows are in `prompts/`: the three new prompt files `05_s04-coordinator.md`, `06_s04-context-passing.md` and `07_ce02-subagent-prompt.md`. They are mine: leave them as they are.

## Step A2: the package

```text
python -m pip install -U claude-agent-sdk
python -c "import claude_agent_sdk; print(claude_agent_sdk.__version__)"
```

Tell me the version. Leave `pyproject.toml` as it is.

Then check these names in the installed package, and stop if one is missing (rule 4): the class `AgentDefinition` with the fields `description`, `prompt` and `tools`; the fields `agents`, `tools`, `allowed_tools`, `permission_mode`, `max_turns`, `setting_sources` and `env` of `ClaudeAgentOptions`; the fields `parent_tool_use_id` and `message_id` of `AssistantMessage`; the field `parent_tool_use_id` of `UserMessage`.

## Step A3: three supplier documents

Create the folder `data/suppliers/` with three files. The suppliers are invented for this course.

### `data/suppliers/alder_offer.md` (exact content)

```markdown
# Alder Peripherals GmbH: Offer for USB-C docking stations

- Document: alder_offer.md
- Supplier: Alder Peripherals GmbH, Hamburg, Germany
- Date: 2026-10-02
- Currency: USD

## 1. Products

- AP-Dock 8: a USB-C docking station with 8 ports (2 HDMI, 3 USB-A, 1 USB-C, Ethernet and audio). Power delivery up to 100 W.
- AP-Dock 12: a USB-C docking station with 12 ports. It is not available before April 2027.

## 2. Prices

- AP-Dock 8: 41.00 USD per unit, for an order of 200 units or more.
- Minimum order: 200 units.

## 3. Delivery

- Lead time: 21 days after the order, from our warehouse in Hamburg.
- Shipping to one warehouse in the European Union is included.

## 4. Warranty

- 24 months for every unit.
```

### `data/suppliers/harbor_dock_terms.md` (exact content)

```markdown
# Harbor Dock: Supply terms for retailers

- Document: harbor_dock_terms.md
- Supplier: Harbor Dock Supply B.V., Rotterdam, Netherlands
- Date: 2026-11-10
- Currency: USD

## 1. Products and prices

- HD-11 Pro: a USB-C docking station with 11 ports. 46.00 USD per unit.
- No minimum order. An order of 50 units or more gets 5 percent off.

## 2. Delivery

- Lead time: 10 days after the order.
- Shipping inside the European Union is included.

## 3. Warranty and returns

- 36 months for every unit.
- A retailer can return unsold units within 60 days.
```

### `data/suppliers/lotus_port_price_list.md` (exact content)

```markdown
# Lotus Port Electronics: Wholesale price list, autumn 2026

- Document: lotus_port_price_list.md
- Supplier: Lotus Port Electronics Ltd, Shenzhen, China
- Date: 2026-09-15
- Currency: USD

## 1. Docking stations

| Model | Ports | Price per unit | Minimum order |
| --- | --- | --- | --- |
| LP-D10 | 10 | 33.50 USD | 500 units |
| LP-D7 | 7 | 27.00 USD | 500 units |

## 2. Delivery

- Lead time: 45 days by sea freight to a port in the European Union.
- Customs and local transport are not included.

## 3. Warranty

- 12 months for every unit.
```

## Step A4: read the supplier documents

Add this block at the end of `src/eshopclaude/shop_data.py`, after two empty lines (exact content). Change nothing else in the file.

```python
SUPPLIER_DIR: Path = DATA_DIR / "suppliers"


def supplier_document_names() -> list[str]:
    """Return the file names of the supplier documents, sorted."""
    return sorted(path.name for path in SUPPLIER_DIR.glob("*.md"))


def load_supplier_document(name: str) -> str:
    """Return the text of one supplier document, by its file name."""
    return (SUPPLIER_DIR / name).read_text(encoding="utf-8")
```

## Step A5: the tools, the definitions and the coordinator

Create the folder `src/eshopclaude/s04_coordinators/` with these four files.

### `src/eshopclaude/s04_coordinators/__init__.py` (exact content)

```python
"""Section 4: a coordinator and its subagents."""
```

### `src/eshopclaude/s04_coordinators/research_tools.py` (exact content)

```python
"""The three research tools of the catalog team, as SDK tools.

One MCP server holds all three, and it runs inside the program.
Which subagent gets which tool is decided in agents.py.
"""

import json
from typing import Any

from claude_agent_sdk import create_sdk_mcp_server, tool

from eshopclaude.shop_data import (
    load_products,
    load_supplier_document,
    supplier_document_names,
)

SERVER_NAME = "research"
CATALOG_CURRENCY = "USD"  # a tool result carries its unit


def search_catalog(query: str) -> dict[str, Any]:
    """Return the products that hold one of the words of the query."""
    words = [word.lower() for word in query.split() if len(word) > 2]
    products = []
    for product in load_products():
        text = f"{product['name']} {product['description']}".lower()
        if any(word in text for word in words):
            products.append(product)
    return {"currency": CATALOG_CURRENCY, "products": products}


def document_head(name: str) -> dict[str, str]:
    """The name, the title and the date of one supplier document."""
    title, date = "", ""
    for line in load_supplier_document(name).splitlines():
        if line.startswith("# ") and not title:
            title = line[2:].strip()
        if line.startswith("- Date:"):
            date = line.split(":", 1)[1].strip()
    return {"name": name, "title": title, "date": date}


def list_supplier_documents() -> dict[str, Any]:
    """Return the name, the title and the date of every document."""
    names = supplier_document_names()
    return {"documents": [document_head(name) for name in names]}


def read_supplier_document(name: str) -> dict[str, Any]:
    """Return the full text of one supplier document."""
    names = supplier_document_names()
    if name not in names:
        return {"found": False, "name": name, "available": names}
    text = load_supplier_document(name)
    return {"found": True, "name": name, "text": text}


def _text_result(result: dict[str, Any]) -> dict[str, Any]:
    """Wrap a result as one text block of JSON."""
    text = json.dumps(result, ensure_ascii=False)
    return {"content": [{"type": "text", "text": text}]}


@tool(
    "search_catalog",
    "Search the product catalog of the EShopClaude shop by words. "
    "Use it to find what the shop already sells, and at what price. "
    "It returns the matching products with id, name, description "
    "and price, and the currency of the prices. No match returns an "
    "empty list: try other words.",
    {"query": str},
)
async def search_catalog_tool(args: dict[str, Any]) -> dict[str, Any]:
    """Search the catalog."""
    return _text_result(search_catalog(args["query"]))


@tool(
    "list_supplier_documents",
    "List the supplier documents of the catalog team. Use it first, "
    "to see which documents exist. It returns the file name, the "
    "title and the date of every document, and not their text.",
    {},
)
async def list_supplier_documents_tool(
    args: dict[str, Any],
) -> dict[str, Any]:
    """List the supplier documents."""
    return _text_result(list_supplier_documents())


@tool(
    "read_supplier_document",
    "Read one supplier document in full. Use it after "
    "list_supplier_documents, with a file name from that list. "
    "It returns the whole text of the document, with its sections.",
    {"name": str},
)
async def read_supplier_document_tool(
    args: dict[str, Any],
) -> dict[str, Any]:
    """Read one supplier document."""
    return _text_result(read_supplier_document(args["name"]))


research_server = create_sdk_mcp_server(
    name=SERVER_NAME,
    version="1.0.0",
    tools=[
        search_catalog_tool,
        list_supplier_documents_tool,
        read_supplier_document_tool,
    ],
)
```

### `src/eshopclaude/s04_coordinators/agents.py` (exact content)

```python
"""The two kinds of subagent of the research coordinator.

An AgentDefinition holds what the exam guide lists for one kind of
subagent: a description, a system prompt and its tool restrictions.
"""

from claude_agent_sdk import AgentDefinition

CATALOG_SEARCHER_PROMPT = """\
You search the product catalog of the EShopClaude shop.
Answer only from the results of your tool. Try more than one search
word before you say that the shop sells nothing of a kind.
Report each product with its id, its name and its price, and name
the currency. If you found nothing, say so in one sentence.
"""

DOCUMENT_ANALYST_PROMPT = """\
You read the supplier documents of the EShopClaude catalog team.
List the documents first. Then read the ones that fit your task.
Answer only from the documents. For every fact, name its document,
its section and the date of the document.
If no document answers the task, say so in one sentence.
"""

CATALOG_SEARCHER = AgentDefinition(
    # the coordinator reads the description to choose a subagent
    description=(
        "Searches the product catalog of the shop. Use it to find "
        "what the shop already sells near a product line, with prices."
    ),
    # the prompt is the system prompt of the subagent
    prompt=CATALOG_SEARCHER_PROMPT,
    # the tools field limits the subagent to the tools of its role
    tools=["mcp__research__search_catalog"],
)

DOCUMENT_ANALYST = AgentDefinition(
    description=(
        "Reads the supplier documents. Use it to find which supplier "
        "can deliver a product, at what price and on what terms."
    ),
    prompt=DOCUMENT_ANALYST_PROMPT,
    tools=[
        "mcp__research__list_supplier_documents",
        "mcp__research__read_supplier_document",
    ],
)

AGENTS = {
    "catalog-searcher": CATALOG_SEARCHER,
    "document-analyst": DOCUMENT_ANALYST,
}
```

### `src/eshopclaude/s04_coordinators/coordinator.py` (exact content)

```python
"""The research coordinator: one agent that delegates to subagents.

The coordinator splits the question, starts the subagents and writes
the answer. Each subagent works in its own context and sees only the
prompt that the coordinator writes for it.
"""

from typing import Any

from claude_agent_sdk import ClaudeAgentOptions, query

from eshopclaude.s04_coordinators.agents import AGENTS
from eshopclaude.s04_coordinators.research_tools import (
    SERVER_NAME,
    research_server,
)

COORDINATOR_PROMPT = """\
You are the research coordinator of the EShopClaude catalog team.
You answer one research question with the help of your subagents.

What a good run looks like:
- Every part of the question has one subagent that owns it, and no
  two subagents do the same work.
- Only the subagents that the question needs are started. When it
  needs more than one, they start in one response, in parallel.
- Each subagent gets a prompt that it can work from alone: the goal,
  what a good result looks like, the format of the report, and what
  is out of scope. A subagent sees only this prompt.
- The subagents search and read. You delegate, and you do not search
  or read documents yourself.
- The answer to the catalog team has at most 150 words, and it names
  the document behind every supplier fact.
"""

# The exam guide calls this tool "Task". Today its name is "Agent".
SUBAGENT_TOOL = "Agent"
ALLOWED_TOOLS = [SUBAGENT_TOOL, "mcp__research__*"]
MAX_TURNS = 12


def build_options(max_turns: int = MAX_TURNS) -> ClaudeAgentOptions:
    """The configuration of the research coordinator."""
    return ClaudeAgentOptions(
        system_prompt=COORDINATOR_PROMPT,
        agents=AGENTS,  # the two kinds of subagent that we define
        mcp_servers={SERVER_NAME: research_server},
        tools=[SUBAGENT_TOOL],  # one built-in tool: start a subagent
        allowed_tools=ALLOWED_TOOLS,  # these run without a prompt
        permission_mode="dontAsk",  # never ask: deny what is not allowed
        max_turns=max_turns,  # a safety limit, not the way a run ends
        setting_sources=[],  # no settings, no CLAUDE.md of this computer
        # wait for each subagent: its report comes back as the result
        env={"CLAUDE_CODE_DISABLE_BACKGROUND_TASKS": "1"},
    )


async def run_coordinator(
    question: str, max_turns: int = MAX_TURNS
) -> tuple[list[Any], str | None]:
    """Run the coordinator. Return its messages and the error text."""
    messages: list[Any] = []
    try:
        options = build_options(max_turns)
        async for message in query(prompt=question, options=options):
            messages.append(message)
    except Exception as error:  # query() raises after an error result
        return messages, str(error)
    return messages, None
```

## Step A6: the live run script

I start it with `python -m eshopclaude.s04_coordinators.live_run`. It calls the real model, so it costs a little money. You do not run it.

### `src/eshopclaude/s04_coordinators/live_run.py` (exact content)

```python
"""One live run of the research coordinator with a real model.

Start it with: python -m eshopclaude.s04_coordinators.live_run
It calls the real model, so it costs a little money. It keeps one
run in live/s04-coordinator/: one JSON file and one text file.
"""

import asyncio
import json
import os
import platform
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import claude_agent_sdk
from claude_agent_sdk import (
    AssistantMessage,
    ResultMessage,
    SystemMessage,
    TextBlock,
    ThinkingBlock,
    ToolResultBlock,
    ToolUseBlock,
    UserMessage,
)

from eshopclaude.s03_agentic_loops.live_run import (
    INIT_KEYS,
    NO_KEY,
    init_data,
    reported_model,
    result_text,
    to_plain,
)
from eshopclaude.s04_coordinators.coordinator import (
    MAX_TURNS,
    build_options,
    run_coordinator,
)

COMMAND = "python -m eshopclaude.s04_coordinators.live_run"
QUESTION = (
    "Which suppliers can deliver USB-C docking stations for our "
    "catalog, and how do their prices compare with what we sell today?"
)
ROOT = Path(__file__).resolve().parents[3]
FOLDER = ROOT / "live" / "s04-coordinator"
SUBAGENT_TOOL_NAMES = ("Agent", "Task")  # today's name, and the old one
# Fields of a system message that can hold a path or an id of the
# computer of the run. They are not kept.
NOT_KEPT = ("data", "output_file", "uuid", "session_id")


def message_to_dict(message: Any, is_first_init: bool) -> dict[str, Any]:
    """One message as a dictionary, with the type as its class name."""
    plain = to_plain(message)
    if not isinstance(plain, dict):
        return {"type": type(message).__name__, "value": plain}
    if isinstance(message, SystemMessage):
        data = message.data
        for name in NOT_KEPT:
            plain.pop(name, None)
        if is_first_init:
            keys = INIT_KEYS + ["agents"]
            plain["data"] = {
                key: to_plain(data[key]) for key in keys if key in data
            }
    return plain


def subagent_calls(messages: list[Any]) -> dict[str, dict[str, Any]]:
    """Every call that starts a subagent, by the id of the call."""
    calls: dict[str, dict[str, Any]] = {}
    for message in messages:
        if not isinstance(message, AssistantMessage):
            continue
        for block in message.content:
            if not isinstance(block, ToolUseBlock):
                continue
            if block.name in SUBAGENT_TOOL_NAMES:
                calls[block.id] = {
                    "subagent": block.input.get("subagent_type"),
                    "response": message.message_id,
                    "parent": message.parent_tool_use_id,
                    "index": messages.index(message),
                }
    return calls


def first_report_index(
    messages: list[Any], calls: dict[str, dict[str, Any]]
) -> int:
    """The place of the first subagent report in the messages."""
    for index, message in enumerate(messages):
        if not isinstance(message, UserMessage):
            continue
        if not isinstance(message.content, list):
            continue
        for block in message.content:
            if isinstance(block, ToolResultBlock):
                if block.tool_use_id in calls:
                    return index
    return len(messages)


def in_one_response(
    messages: list[Any], calls: dict[str, dict[str, Any]]
) -> bool:
    """True when one response of the coordinator starts two subagents."""
    own = [call for call in calls.values() if call["parent"] is None]
    responses = [call["response"] for call in own]
    if None not in responses:
        return any(responses.count(one) > 1 for one in responses)
    first = first_report_index(messages, calls)
    return len([call for call in own if call["index"] < first]) > 1


def who(message: Any, calls: dict[str, dict[str, Any]]) -> str:
    """Who speaks in a message: the coordinator, or one subagent."""
    parent = getattr(message, "parent_tool_use_id", None)
    if parent is None:
        return "Coordinator"
    call = calls.get(parent, {})
    return f"  Subagent {call.get('subagent') or 'unknown'}"


def run_checks(messages: list[Any]) -> dict[str, Any]:
    """What the run did, counted by code and not by a reader."""
    calls = subagent_calls(messages)
    own = [call for call in calls.values() if call["parent"] is None]
    tools_by_subagent: dict[str, list[str]] = {}
    coordinator_tools: list[str] = []
    for message in messages:
        if not isinstance(message, AssistantMessage):
            continue
        for block in message.content:
            if not isinstance(block, ToolUseBlock):
                continue
            if block.name in SUBAGENT_TOOL_NAMES:
                continue
            parent = message.parent_tool_use_id
            if parent is None:
                coordinator_tools.append(block.name)
            else:
                name = calls.get(parent, {}).get("subagent") or "unknown"
                names = tools_by_subagent.setdefault(name, [])
                if block.name not in names:
                    names.append(block.name)
    return {
        "subagents_started": [call["subagent"] for call in own],
        "started_in_one_response": in_one_response(messages, calls),
        "tool_results_with_an_error": error_results(messages),
        "tools_used_by_subagent": tools_by_subagent,
        "tools_called_by_coordinator": coordinator_tools,
    }


def error_results(messages: list[Any]) -> int:
    """How many tool results of the run are marked as an error."""
    count = 0
    for message in messages:
        if not isinstance(message, UserMessage):
            continue
        if not isinstance(message.content, list):
            continue
        for block in message.content:
            if isinstance(block, ToolResultBlock) and block.is_error:
                count += 1
    return count


def indent(text: str) -> list[str]:
    """A text of several lines, each line moved to the right."""
    return [f"      {line}" for line in str(text).splitlines()]


def event_lines(message: Any, calls: dict[str, dict[str, Any]]) -> list[str]:
    """The lines of one message for a reader."""
    lines: list[str] = []
    speaker = who(message, calls)
    if isinstance(message, AssistantMessage):
        for block in message.content:
            if isinstance(block, TextBlock):
                lines.append(f"{speaker}, text: {block.text}")
            elif isinstance(block, ThinkingBlock):
                lines.append(f"{speaker}, thinking (not kept)")
            elif isinstance(block, ToolUseBlock):
                if block.name in SUBAGENT_TOOL_NAMES:
                    kind = block.input.get("subagent_type")
                    lines.append(
                        f"{speaker}, tool call: {block.name}, "
                        f"starts the subagent {kind}, with this prompt:"
                    )
                    lines.extend(indent(block.input.get("prompt", "")))
                else:
                    arguments = json.dumps(block.input)
                    lines.append(
                        f"{speaker}, tool call: {block.name} {arguments}"
                    )
    elif isinstance(message, UserMessage):
        if isinstance(message.content, list):
            for block in message.content:
                if not isinstance(block, ToolResultBlock):
                    continue
                text = result_text(block.content)
                call = calls.get(block.tool_use_id)
                if call is None:
                    lines.append(f"{speaker}, tool result: {text}")
                else:
                    lines.append(
                        f"{speaker}, tool result: the report of the "
                        f"subagent {call['subagent']}:"
                    )
                    lines.extend(indent(text))
        elif message.parent_tool_use_id is None:
            lines.append(f"{speaker}, user message: {message.content}")
    elif isinstance(message, ResultMessage):
        cost = message.total_cost_usd
        cost_text = "unknown" if cost is None else f"{cost:.4f} USD"
        lines.append(
            f"Result: subtype={message.subtype}, "
            f"num_turns={message.num_turns}, "
            f"stop_reason={message.stop_reason}, cost={cost_text}"
        )
        if message.result:
            lines.append("Result text:")
            lines.extend(indent(message.result))
    elif isinstance(message, SystemMessage):
        name = type(message).__name__
        if name.startswith("Task"):
            status = getattr(message, "status", None)
            note = getattr(message, "description", None) or status
            lines.append(f"Task event: {note}")
    return lines


def check_lines(checks: dict[str, Any]) -> list[str]:
    """The checks of the run, for a reader."""
    one = "yes" if checks["started_in_one_response"] else "no"
    own = checks["tools_called_by_coordinator"] or "none"
    lines = [
        f"Check: subagents that the coordinator started: "
        f"{checks['subagents_started']}",
        f"Check: started in one response: {one}",
    ]
    for name, tools in checks["tools_used_by_subagent"].items():
        lines.append(f"Check: tools used by {name}: {tools}")
    lines.append(f"Check: research tools called by the coordinator: {own}")
    errors = checks["tool_results_with_an_error"]
    lines.append(f"Check: tool results with an error: {errors}")
    return lines


def run_to_text(run: dict[str, Any], messages: list[Any]) -> str:
    """The run for a reader, one block per event."""
    options = run["options"]
    calls = subagent_calls(messages)
    lines = [
        f"Live run of {run['date']}, model {run['model']}, "
        f"claude-agent-sdk {run['sdk']}",
        f"Command: {run['command']}",
        f"Options: tools={options['tools']}, "
        f"allowed_tools={options['allowed_tools']}, "
        f"permission_mode={options['permission_mode']}, "
        f"max_turns={options['max_turns']}, agents={options['agents']}",
        f"Tools that the run reports: {init_data(messages).get('tools')}",
        f"User: {run['question']}",
    ]
    for message in messages:
        lines.extend(event_lines(message, calls))
    if run["raised"] is not None:
        lines.append(f"Raised: {run['raised']}")
    lines.extend(check_lines(run["checks"]))
    return "\n".join(lines) + "\n"


def make_run(name: str) -> str:
    """Make one live run, keep its two files, return its text."""
    date = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    options = build_options()
    messages, raised = asyncio.run(run_coordinator(QUESTION))
    first_init = next(
        (
            index
            for index, message in enumerate(messages)
            if isinstance(message, SystemMessage)
            and message.subtype == "init"
        ),
        None,
    )
    run = {
        "kind": "live run",
        "date": date,
        "command": COMMAND,
        "python": platform.python_version(),
        "sdk": claude_agent_sdk.__version__,
        "question": QUESTION,
        "options": {
            "tools": options.tools,
            "allowed_tools": options.allowed_tools,
            "permission_mode": options.permission_mode,
            "max_turns": options.max_turns,
            "agents": sorted(options.agents or {}),
            "mcp_servers": sorted(options.mcp_servers),
            "env": sorted(options.env),
            "system_prompt": options.system_prompt,
        },
        "model": reported_model(messages),
        "checks": run_checks(messages),
        "messages": [
            message_to_dict(message, index == first_init)
            for index, message in enumerate(messages)
        ],
        "raised": raised,
    }
    text = run_to_text(run, messages)
    kept = json.dumps(run, indent=2, ensure_ascii=False) + "\n"
    FOLDER.mkdir(parents=True, exist_ok=True)
    (FOLDER / f"{name}.json").write_text(kept, encoding="utf-8")
    (FOLDER / f"{name}.txt").write_text(text, encoding="utf-8")
    home = str(Path.home())
    if home in kept or home.replace("\\", "\\\\") in kept:
        print("WARNING: a kept file holds a path of this computer.")
    return text


def main() -> int:
    """Make the run and print it."""
    if not os.environ.get("ANTHROPIC_API_KEY"):
        print(NO_KEY)
        return 1
    print(make_run("research_question"))
    print("Kept: live/s04-coordinator/ (1 run)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
```

In `live/README.md`, add this row at the end of the table:

```text
| `s04-coordinator/` | Section 4: a coordinator with two subagents | `python -m eshopclaude.s04_coordinators.live_run` |
```

## Step A7: the tests

Create the folder `tests/s04_coordinators/` with three files. No test calls a model.

### `tests/s04_coordinators/test_research_tools.py` (exact content)

```python
"""Tests of the three research tools. They call no model."""

import asyncio
import json

from eshopclaude.s04_coordinators.research_tools import (
    list_supplier_documents,
    read_supplier_document,
    research_server,
    search_catalog,
    search_catalog_tool,
)


def test_search_catalog_finds_the_usb_c_hub_with_its_currency():
    result = search_catalog("USB-C docking station")
    names = [product["name"] for product in result["products"]]
    assert names == ["USB-C Hub"]
    assert result["currency"] == "USD"


def test_search_catalog_without_a_match_returns_an_empty_list():
    result = search_catalog("docking")
    assert result["products"] == []
    assert result["currency"] == "USD"


def test_list_supplier_documents_names_three_documents_with_dates():
    documents = list_supplier_documents()["documents"]
    assert [document["name"] for document in documents] == [
        "alder_offer.md",
        "harbor_dock_terms.md",
        "lotus_port_price_list.md",
    ]
    assert all(document["title"] for document in documents)
    assert documents[0]["date"] == "2026-10-02"


def test_read_supplier_document_returns_the_whole_text():
    result = read_supplier_document("alder_offer.md")
    assert result["found"] is True
    assert "Lead time: 21 days" in result["text"]


def test_read_supplier_document_refuses_a_name_that_is_not_listed():
    for name in ["missing.md", "../orders.json"]:
        result = read_supplier_document(name)
        assert result["found"] is False
        assert "alder_offer.md" in result["available"]


def test_the_sdk_tool_returns_one_text_block_of_json():
    handler = search_catalog_tool.handler
    result = asyncio.run(handler({"query": "USB-C"}))
    assert len(result["content"]) == 1
    block = result["content"][0]
    assert block["type"] == "text"
    assert json.loads(block["text"])["currency"] == "USD"


def test_the_research_server_is_an_in_process_server():
    assert research_server["type"] == "sdk"
    assert research_server["name"] == "research"
```

### `tests/s04_coordinators/test_agents.py` (exact content)

```python
"""Tests of the agent definitions and the coordinator options.

They call no model: they read the configuration.
"""

from eshopclaude.s04_coordinators.agents import (
    AGENTS,
    CATALOG_SEARCHER,
    DOCUMENT_ANALYST,
)
from eshopclaude.s04_coordinators.coordinator import (
    COORDINATOR_PROMPT,
    SUBAGENT_TOOL,
    build_options,
)
from eshopclaude.s04_coordinators.research_tools import (
    list_supplier_documents_tool,
    read_supplier_document_tool,
    search_catalog_tool,
)

SERVER_TOOLS = {
    f"mcp__research__{tool.name}"
    for tool in [
        search_catalog_tool,
        list_supplier_documents_tool,
        read_supplier_document_tool,
    ]
}


def test_each_definition_has_a_description_a_prompt_and_tools():
    for definition in AGENTS.values():
        assert definition.description.strip()
        assert definition.prompt.strip()
        assert definition.tools


def test_each_subagent_has_only_the_tools_of_its_role():
    assert CATALOG_SEARCHER.tools == ["mcp__research__search_catalog"]
    assert DOCUMENT_ANALYST.tools == [
        "mcp__research__list_supplier_documents",
        "mcp__research__read_supplier_document",
    ]
    shared = set(CATALOG_SEARCHER.tools) & set(DOCUMENT_ANALYST.tools)
    assert shared == set()


def test_every_tool_of_a_definition_is_a_tool_of_the_server():
    for definition in AGENTS.values():
        assert set(definition.tools) <= SERVER_TOOLS


def test_no_subagent_can_start_a_subagent():
    for definition in AGENTS.values():
        assert "Agent" not in definition.tools
        assert "Task" not in definition.tools


def test_the_options_hold_the_two_kinds_of_subagent_that_we_define():
    options = build_options()
    assert sorted(options.agents) == [
        "catalog-searcher",
        "document-analyst",
    ]
    assert options.system_prompt == COORDINATOR_PROMPT


def test_the_tool_that_starts_subagents_is_there_and_is_allowed():
    options = build_options()
    assert SUBAGENT_TOOL == "Agent"
    assert options.tools == ["Agent"]
    assert "Agent" in options.allowed_tools
    assert "mcp__research__*" in options.allowed_tools
    assert options.permission_mode == "dontAsk"


def test_the_options_hold_one_server_a_turn_limit_and_the_wait():
    options = build_options()
    assert sorted(options.mcp_servers) == ["research"]
    assert options.max_turns == 12
    assert build_options(3).max_turns == 3
    assert options.env == {"CLAUDE_CODE_DISABLE_BACKGROUND_TASKS": "1"}


def test_the_options_load_no_settings_of_the_computer():
    assert build_options().setting_sources == []
```

### `tests/s04_coordinators/test_kept_run.py` (exact content)

```python
"""Tests of the kept live run in live/s04-coordinator/.

They read what a real model did. They call no model.
"""

import json
from pathlib import Path
from typing import Any

from eshopclaude.s04_coordinators.agents import AGENTS

FOLDER = Path(__file__).resolve().parents[2] / "live" / "s04-coordinator"
SUBAGENT_TOOL_NAMES = ("Agent", "Task")


def load() -> dict[str, Any]:
    """The kept run of the research question."""
    path = FOLDER / "research_question.json"
    return json.loads(path.read_text(encoding="utf-8"))


def blocks(run: dict[str, Any], kind: str) -> list[dict[str, Any]]:
    """Every content block of one kind, with the parent of its message."""
    found = []
    for message in run["messages"]:
        content = message.get("content")
        if not isinstance(content, list):
            continue
        for block in content:
            if isinstance(block, dict) and block.get("type") == kind:
                parent = message.get("parent_tool_use_id")
                found.append({**block, "parent": parent})
    return found


def subagent_calls(run: dict[str, Any]) -> list[dict[str, Any]]:
    """The calls with which the coordinator itself starts a subagent."""
    return [
        block
        for block in blocks(run, "ToolUseBlock")
        if block["name"] in SUBAGENT_TOOL_NAMES and block["parent"] is None
    ]


def test_kept_run_names_date_model_and_command():
    run = load()
    assert run["kind"] == "live run"
    assert run["date"]
    assert run["model"]
    assert run["command"]


def test_kept_run_ends_with_a_success_result():
    run = load()
    results = [
        message
        for message in run["messages"]
        if message["type"] == "ResultMessage"
    ]
    assert results, "The run has no ResultMessage."
    assert results[-1]["subtype"] == "success"
    assert run["raised"] is None


def test_kept_run_starts_both_subagents():
    kinds = [call["input"]["subagent_type"] for call in subagent_calls(load())]
    assert set(kinds) == {"catalog-searcher", "document-analyst"}


def test_kept_run_starts_both_subagents_in_one_response():
    assert load()["checks"]["started_in_one_response"] is True


def test_kept_run_gives_each_subagent_a_prompt_of_its_own():
    prompts = [call["input"]["prompt"] for call in subagent_calls(load())]
    assert all(prompt.strip() for prompt in prompts)
    assert len(set(prompts)) == len(prompts)


def test_kept_run_each_subagent_uses_only_the_tools_of_its_role():
    run = load()
    kind_of = {
        call["id"]: call["input"]["subagent_type"]
        for call in subagent_calls(run)
    }
    used = [
        block
        for block in blocks(run, "ToolUseBlock")
        if block["parent"] in kind_of
    ]
    assert used, "No subagent called a tool."
    for block in used:
        allowed = AGENTS[kind_of[block["parent"]]].tools
        assert block["name"] in allowed


def test_kept_run_each_report_comes_back_as_the_result_of_its_call():
    run = load()
    results = {
        block["tool_use_id"]: block
        for block in blocks(run, "ToolResultBlock")
        if block["parent"] is None
    }
    for call in subagent_calls(run):
        assert call["id"] in results
        assert results[call["id"]]["content"]


def test_kept_run_has_no_tool_result_with_an_error():
    run = load()
    results = blocks(run, "ToolResultBlock")
    assert results, "The run has no tool result."
    assert [block for block in results if block.get("is_error")] == []
    assert run["checks"]["tool_results_with_an_error"] == 0


def test_kept_run_the_coordinator_calls_no_research_tool_itself():
    assert load()["checks"]["tools_called_by_coordinator"] == []
```

## Step A8: build and test, without the kept runs

```text
python -m compileall -q src
python -m pytest -q -k "not kept_run"
```

The second command must end with `41 passed, 13 deselected`.

## Step A9: stop

Do not commit. Tell me, in a few lines: the version of the SDK, the files that you created, the last line of the test run, anything that differs from this prompt, and then this sentence: **"Phase A is done. Make the live run now, then tell me to do phase B."**

# Phase B: after my live run

I start phase B with the words "The live run is done. Do phase B." Then:

## Step B1: look at the kept run

Read `live/s04-coordinator/research_question.txt`. Do not change it, and do not change the JSON file. Check that no file under `live/s04-coordinator/` holds anything that looks like a key or a token (for example a string that starts with `sk-`), or a path of this computer (for example the name of my user folder). If one does, stop and tell me.

## Step B2: all tests

```text
python -m compileall -q src
python -m pytest -q
```

It must end with `54 passed`. **If a test of the kept run fails, do not change the kept files and do not weaken the test.** Stop. Tell me which test failed, and copy the lines of the text file that start with `Check:`. The lecture shows what the run did.

## Step B3: the README files

Create `src/eshopclaude/s04_coordinators/README.md` with the content below. Then add, as its last lines, one text block (three backticks, the word `text`) that holds every line of `live/s04-coordinator/research_question.txt` that starts with `Check:`, copied as it is.

````markdown
# Section 4: a coordinator and its subagents

The catalog team of EShopClaude asks a research question: which suppliers can deliver USB-C docking stations, and how do their prices compare with what the shop sells today? One agent, the coordinator, splits the question and delegates it to two subagents.

- `research_tools.py`: three research tools in one MCP server that runs inside the program: `search_catalog`, `list_supplier_documents` and `read_supplier_document`.
- `agents.py`: the two kinds of subagent. An `AgentDefinition` holds a description, a system prompt and the tools of its role.
- `coordinator.py`: the configuration of the coordinator, and one `query()` call. The coordinator has one built-in tool: the tool that starts a subagent. The run loads no settings file and no CLAUDE.md file of the computer.
- `live_run.py`: one live run with a real model. Its kept output is in `live/s04-coordinator/`.

The exam guide calls the tool that starts a subagent `Task`. Today its name is `Agent`. The code uses today's name, in one constant.

The supplier documents in `data/suppliers/` are invented for this course.

```text
git checkout s04-coordinator
python -m pip install -e ".[dev]"
python -m pytest tests/s04_coordinators -q
```

You should see the tests pass. They need no API key: they check the tools, the definitions, the options and the kept run.

Read the kept run in `live/s04-coordinator/research_question.txt`. It shows the calls that start the subagents, the prompt that the coordinator wrote for each one, the tool calls of each subagent, and the report that came back. Its last lines are checks that the code counted:
````

After that text block, add this part at the end of the same file (exact content). It was written from the kept run of this checkpoint, after the run was made.

````markdown

## What the kept run shows, as it came

- The tool list of the run names the tool that starts a subagent `Task`, and the calls of the coordinator name it `Agent`. It is one tool: `Task` is its older name, and the name of the exam guide.
- The coordinator started both subagents in one response. It wrote a prompt for each one: a goal, what a good result is, the format of the report, and what is out of scope.
- Each subagent called only the tools of its role, and the coordinator called no research tool itself.
- The result of an `Agent` call holds the final report of the subagent, and nothing of its tool calls. The SDK puts a few lines of its own around the report: the tools that the subagent used, a note that the report is the output of a model and not a message of the user, the id of the subagent and its usage.
- One sentence of the final answer is wrong. It says that all three suppliers cost less than our hub, except Harbor Dock under 50 units. The reports say 41.00 USD for Alder and 46.00 USD for Harbor Dock, or 43.70 USD with the discount: all more than the 39.50 USD of our hub. Both subagents were right. The coordinator made the mistake when it combined their reports, and the run is kept as it came.
- The lines "Task event" are messages of the SDK about a subagent that runs. In the JSON file, the list `agents` of the first message also names the built-in agents of the SDK, such as `general-purpose`.
- The field `model_usage` of the result names a second, small model beside the model of the run, as in the runs of Section 3.
````

In the root `README.md`:

- In the part "What is real, and what the course adds", add this line after the line on `data/customers.json`:

```text
- **The course also adds the research case:** three supplier documents in `data/suppliers/`. The suppliers are invented for this course.
```

- Add one row at the end of the table "Checkpoints":

```text
| `s04-coordinator` | Section 4: a research coordinator with two subagents in the Claude Agent SDK, three research tools and a kept live run |
```

- In the table "Folders", add this row after the row of `src/eshopclaude/s03_agentic_loops/`:

```text
| `src/eshopclaude/s04_coordinators/` | Section 4: a coordinator and its subagents. Its own README says how to run it |
```

In `prompts/README.md`, add this row at the end of the table:

```text
| `05_s04-coordinator.md` | `s04-coordinator` | Section 4: a research coordinator with two subagents, three research tools and a kept live run |
```

## Step B4: keep the output, commit and tag

Create `test-runs/s04-coordinator.txt` with: the date and time, the output of `python --version`, the version of `claude_agent_sdk`, and the two commands of step B2 with their exit codes and their full output, as this computer printed it.

The prompt files 06 and 07 belong to the next commits, so they stay out of this one:

```text
git add -A
git reset -q -- prompts/06_s04-context-passing.md prompts/07_ce02-subagent-prompt.md
git commit -m "s04-coordinator: a research coordinator with two subagents, three research tools and a kept live run"
git tag s04-coordinator
```

Do not push.

## Step B5: report

Tell me, in a few lines: the last line of the test run, the output of `git log --oneline -3` and of `git tag`, the result line of the kept run and its lines that start with `Check:`, and anything that did not go as this prompt says.

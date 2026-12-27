"""The sources of the research, and what happens when one is silent.

Two kinds of sources: the documents of the suppliers, and web pages.
Every try to read one has a time limit. A source that does not answer
becomes a structured error, and never an empty result.
"""

import asyncio
import re
from collections import Counter
from pathlib import Path
from typing import Any

from claude_agent_sdk import create_sdk_mcp_server, tool

from eshopclaude.s04_coordinators.research_tools import (
    SERVER_NAME,
    list_supplier_documents_tool,
)
from eshopclaude.s06_tool_design.tool_errors import (
    TRANSIENT,
    text_result,
    tool_error,
)
from eshopclaude.shop_data import DATA_DIR, SUPPLIER_DIR

WEB_DIR = DATA_DIR / "web_pages"
TIME_LIMIT = 2.0  # seconds for one try
MAX_TRIES = 2  # for one source, in one run


class Sources:
    """Every source by its file name, and what we do to some of them."""

    def __init__(self) -> None:
        self.reset()

    def reset(self) -> None:
        """Every source is there, and every source answers."""
        self.silent: set[str] = set()  # these never answer
        self.unpublished: set[str] = set()  # these are not there yet
        self.tries: Counter[str] = Counter()

    def names(self, folder: Path) -> list[str]:
        """The sources of one folder that are there today."""
        found = sorted(path.name for path in folder.glob("*.md"))
        return [name for name in found if name not in self.unpublished]

    def text(self, name: str) -> str | None:
        """The text of a source, or None when there is no such source."""
        for folder in (SUPPLIER_DIR, WEB_DIR):
            if name in self.names(folder):
                return (folder / name).read_text(encoding="utf-8")
        return None

    async def fetch(self, name: str) -> str | None:
        """Ask one source for its text. A silent one never answers."""
        if name in self.silent:
            await asyncio.Event().wait()
        return self.text(name)


sources = Sources()


def web_page_head(name: str) -> dict[str, str]:
    """What a search shows of a page: its title and its first lines."""
    text = sources.text(name) or ""
    head = {"document": name, "title": text.splitlines()[0][2:]}
    for line in text.splitlines():
        if found := re.match(r"- (Address|Publisher|Published): (.+)", line):
            head[found[1].lower()] = found[2]
    return head


def search_web_pages(query: str) -> dict[str, Any]:
    """The pages that hold one of the words of the query."""
    words = [word for word in re.findall(r"\w+", query.lower()) if word[2:]]
    pages = [
        name
        for name in sources.names(WEB_DIR)
        if any(word in (sources.text(name) or "").lower() for word in words)
    ]
    return {"pages": [web_page_head(name) for name in pages]}


def address_of(name: str) -> str:
    """Where a source is: its web address, or its place in data/."""
    if name in sources.names(WEB_DIR):
        return web_page_head(name)["address"]
    return f"data/{SUPPLIER_DIR.name}/{name}"


def publisher_of(name: str) -> str:
    """The company behind a source, as the source prints its name."""
    line = r"- (?:Publisher|Supplier): ([^,\n]+)"  # after a comma: its city
    found = re.search(line, sources.text(name) or "")
    return found[1] if found else ""


async def read_source(name: str, folder: Path) -> dict[str, Any]:
    """Read one source, with a time limit for the try.

    A source that does not answer gives a structured error. The first
    one says: try once more. The last one says: stop, and report it.
    """
    names = sources.names(folder)
    if name not in names:
        return text_result({"found": False, "name": name, "available": names})
    sources.tries[name] += 1
    tries = sources.tries[name]
    try:
        text = await asyncio.wait_for(sources.fetch(name), TIME_LIMIT)
    except TimeoutError:
        again = tries < MAX_TRIES
        advice = (
            "This can pass. Make the same call once more."
            if again
            else "Do not call it again. Go on with your other sources, "
            "and put this failure into your report."
        )
        return tool_error(
            TRANSIENT,
            f"{name} did not answer within {TIME_LIMIT:g} seconds. {advice}",
            retryable=again,
            source=name,
            attempt=tries,
            maxAttempts=MAX_TRIES,
        )
    address = address_of(name)
    return text_result(
        {"found": True, "document": name, "address": address, "text": text}
    )


@tool(
    "read_supplier_document",
    "Read one supplier document in full. Use it after "
    "list_supplier_documents, with a file name from that list. "
    "It returns the text of the document and its address. An error "
    "says if the same call can work later.",
    {"name": str},
)
async def read_supplier_document_tool(args: dict[str, Any]) -> dict[str, Any]:
    """Read one supplier document."""
    return await read_source(args["name"], SUPPLIER_DIR)


@tool(
    "search_web_pages",
    "Search the web for pages about suppliers and their products. Use "
    "it first, with a few words. It returns the file name, the title, "
    "the address, the publisher and the day of each page, and not its "
    "text. No match returns an empty list: try other words.",
    {"query": str},
)
async def search_web_pages_tool(args: dict[str, Any]) -> dict[str, Any]:
    """Search the web pages."""
    return text_result(search_web_pages(args["query"]))


@tool(
    "read_web_page",
    "Read one web page in full. Use it after search_web_pages, with "
    "the file name in the field document. It returns the text of the "
    "page and its address. An error says if the same call can work "
    "later.",
    {"name": str},
)
async def read_web_page_tool(args: dict[str, Any]) -> dict[str, Any]:
    """Read one web page."""
    return await read_source(args["name"], WEB_DIR)


LAB_TOOLS = [
    list_supplier_documents_tool,  # the tool of Section 4, unchanged
    read_supplier_document_tool,
    search_web_pages_tool,
    read_web_page_tool,
]
lab_server = create_sdk_mcp_server(
    name=SERVER_NAME,  # the name that the agents of Section 4 know
    version="1.0.0",
    tools=LAB_TOOLS,
)

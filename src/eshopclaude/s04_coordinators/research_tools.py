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

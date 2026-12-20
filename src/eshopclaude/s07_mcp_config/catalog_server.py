"""A stand-in for the catalog server of the team, as an MCP server.

Claude Code starts it from team-setup/.mcp.json, as a local process.
It answers from the sample data of this repository. Like a real
server, it takes two settings from its environment:

CATALOG_DATA_FILE   where the catalog data is
CATALOG_API_TOKEN   the token of the catalog service

No service is behind it, so it cannot check a token. It checks what
this example is about: that a real value arrived, and not the text
of a variable that nobody set.
"""

import json
import os
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from mcp.server.mcpserver import MCPServer
from mcp.types import CallToolResult, TextContent

from eshopclaude.s07_mcp_config.mcp_config import ROOT

SERVER_NAME = "catalog"
DATA_VARIABLE = "CATALOG_DATA_FILE"
TOKEN_VARIABLE = "CATALOG_API_TOKEN"
DEFAULT_DATA_FILE = "data/products.json"
SCHEMA_URI = "catalog://schema"
INSTRUCTIONS = (
    "The product catalog of the EShopClaude shop. Search it for a "
    "product by a word. Read catalog://schema for the fields of a "
    "product."
)
TYPE_NAMES = {int: "integer", float: "number", str: "string"}

server = MCPServer(SERVER_NAME, instructions=INSTRUCTIONS)


def token_problem(environ: Mapping[str, str]) -> str | None:
    """Why the token cannot be used. None: a real value arrived."""
    token = environ.get(TOKEN_VARIABLE, "")
    if not token:
        return f"{TOKEN_VARIABLE} is not set: the server got no token."
    if token.startswith("${"):
        # Claude Code found no value for the variable. So it passed
        # on the text of the reference, as it stands in .mcp.json.
        return (
            f"{TOKEN_VARIABLE} is not set: the server got the text "
            f"{token} in the place of a token."
        )
    return None


def load_products(environ: Mapping[str, str]) -> list[dict[str, Any]]:
    """The products of the data file.

    A path that is not absolute starts at the root of this repository.
    """
    path = Path(environ.get(DATA_VARIABLE) or DEFAULT_DATA_FILE)
    if not path.is_absolute():
        path = ROOT / path
    return json.loads(path.read_text(encoding="utf-8"))


def find_products(
    query: str, products: list[dict[str, Any]]
) -> list[dict[str, Any]]:
    """The products whose name or description holds the text."""
    text = query.strip().lower()
    return [
        product
        for product in products
        if text in f"{product['name']} {product['description']}".lower()
    ]


def product_schema(products: list[dict[str, Any]]) -> dict[str, Any]:
    """The fields of a product record, read from the first record."""
    fields = [
        {
            "name": name,
            "type": TYPE_NAMES.get(type(value), "string"),
            "example": value,
        }
        for name, value in products[0].items()
    ]
    return {"record": "product", "fields": fields, "records": len(products)}


def permission_error(message: str) -> CallToolResult:
    """An error result with the structure of the tool errors."""
    body = {
        "errorCategory": "permission",
        "isRetryable": False,
        "message": message,
    }
    text = TextContent(type="text", text=json.dumps(body))
    return CallToolResult(is_error=True, content=[text])


@server.tool()
def search_products(query: str) -> Any:
    """Search the product catalog of the shop by a word.

    Use it when a task needs a product of the shop: its id, its name,
    its description or its price. Input: one word, or a part of a
    word, for example "keyboard". It is matched against the name and
    the description of each product, and the case does not matter.
    An empty text returns every product. Returns the products that
    match, each with its id, name, description and price, and their
    count. When no product matches, the list is empty: that is an
    answer, and not an error. For the fields of a product, read the
    resource catalog://schema. Prefer this tool to a text search in
    the files of the repository: it returns whole product records.
    """
    problem = token_problem(os.environ)
    if problem:
        return permission_error(problem)
    found = find_products(query, load_products(os.environ))
    return {"products": found, "count": len(found)}


@server.resource(SCHEMA_URI, mime_type="application/json")
def catalog_schema() -> str:
    """The fields of a product record of the catalog, with an example."""
    problem = token_problem(os.environ)
    if problem:
        raise ValueError(problem)
    return json.dumps(product_schema(load_products(os.environ)))


if __name__ == "__main__":
    server.run()  # the standard input and output: a stdio server

"""One developer's experiment, as an MCP server.

A developer of the team tries a search in the supplier documents.
The team does not get this server: it is not in team-setup/.mcp.json.
The developer adds it to the user scope of Claude Code, with one
command. Claude Code keeps the user scope in the file .claude.json
in the home folder of that developer.
"""

from typing import Any

from mcp.server.mcpserver import MCPServer

from eshopclaude.shop_data import (
    load_supplier_document,
    supplier_document_names,
)

SERVER_NAME = "supplier-notes"
INSTRUCTIONS = (
    "An experiment of one developer: a search for a word in the "
    "supplier documents of the EShopClaude shop."
)

server = MCPServer(SERVER_NAME, instructions=INSTRUCTIONS)


def find_lines(word: str) -> list[dict[str, str]]:
    """The lines of the supplier documents that hold the text."""
    text = word.strip().lower()
    if not text:
        return []
    found: list[dict[str, str]] = []
    for name in supplier_document_names():
        for line in load_supplier_document(name).splitlines():
            if text in line.lower():
                found.append({"document": name, "line": line.strip()})
    return found


@server.tool()
def search_notes(word: str) -> Any:
    """Search the supplier documents of the shop for a word.

    Use it when a task needs what a supplier wrote: a price, a lead
    time, a warranty. Input: a word or a few words, for example
    "lead time". The case does not matter. Returns each line that
    holds the text, with the file name of its document, and the count
    of the lines. When no line matches, the list is empty: that is an
    answer, and not an error. This tool finds lines. It does not read
    a whole document, and it does not compare suppliers.
    """
    found = find_lines(word)
    return {"lines": found, "count": len(found)}


if __name__ == "__main__":
    server.run()  # the standard input and output: a stdio server

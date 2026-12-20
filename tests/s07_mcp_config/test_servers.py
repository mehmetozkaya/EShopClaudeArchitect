"""The two MCP servers of the example, without Claude Code."""

import asyncio
import json

import pytest

from eshopclaude.s07_mcp_config import catalog_server, notes_server
from eshopclaude.s07_mcp_config.catalog_server import (
    TOKEN_VARIABLE,
    find_products,
    load_products,
    permission_error,
    product_schema,
    token_problem,
)
from eshopclaude.s07_mcp_config.notes_server import find_lines
from eshopclaude.shop_data import load_products as shop_products

REFERENCE = "${" + TOKEN_VARIABLE + "}"


def test_no_token_is_a_problem() -> None:
    assert token_problem({}) == (
        "CATALOG_API_TOKEN is not set: the server got no token."
    )
    assert token_problem({TOKEN_VARIABLE: ""}) is not None


def test_the_text_of_the_reference_is_a_problem_and_is_named() -> None:
    problem = token_problem({TOKEN_VARIABLE: REFERENCE})
    assert problem is not None
    assert REFERENCE in problem
    assert TOKEN_VARIABLE in problem


def test_a_value_is_no_problem_and_is_never_repeated() -> None:
    assert token_problem({TOKEN_VARIABLE: "abc"}) is None


def test_products_come_from_the_default_data_file() -> None:
    assert load_products({}) == shop_products()


def test_products_come_from_the_file_of_the_variable(tmp_path) -> None:
    other = tmp_path / "other.json"
    record = {"id": 9, "name": "Cable", "description": "USB", "price": 5.0}
    other.write_text(json.dumps([record]), encoding="utf-8")
    environ = {catalog_server.DATA_VARIABLE: str(other)}
    assert load_products(environ) == [record]


def test_a_relative_data_file_starts_at_the_root_of_the_repository(
    tmp_path, monkeypatch
) -> None:
    # Claude Code starts the server in the folder of the session.
    monkeypatch.chdir(tmp_path)
    assert load_products({}) == shop_products()
    relative = {catalog_server.DATA_VARIABLE: "data/products.json"}
    assert load_products(relative) == shop_products()


def test_search_matches_name_and_description_without_case() -> None:
    products = shop_products()
    assert [p["id"] for p in find_products("KEYBOARD", products)] == [2]
    assert [p["id"] for p in find_products("bluetooth", products)] == [5]
    assert len(find_products("", products)) == len(products)
    assert find_products("no such thing", products) == []


def test_schema_names_the_fields_of_a_product() -> None:
    schema = product_schema(shop_products())
    assert schema["record"] == "product"
    assert schema["records"] == 8
    assert [(f["name"], f["type"]) for f in schema["fields"]] == [
        ("id", "integer"),
        ("name", "string"),
        ("description", "string"),
        ("price", "number"),
    ]


def test_permission_error_has_the_structure_of_the_tool_errors() -> None:
    result = permission_error("a message")
    assert result.is_error is True
    assert json.loads(result.content[0].text) == {
        "errorCategory": "permission",
        "isRetryable": False,
        "message": "a message",
    }


def test_tool_answers_with_products_when_a_token_arrived(
    monkeypatch,
) -> None:
    monkeypatch.setenv(TOKEN_VARIABLE, "abc")
    monkeypatch.delenv(catalog_server.DATA_VARIABLE, raising=False)
    answer = catalog_server.search_products("keyboard")
    assert answer["count"] == 1
    assert answer["products"][0]["name"] == "Mechanical Keyboard"
    assert catalog_server.search_products("no such thing") == {
        "products": [],
        "count": 0,
    }


def test_tool_answers_with_a_permission_error_without_a_token(
    monkeypatch,
) -> None:
    monkeypatch.setenv(TOKEN_VARIABLE, REFERENCE)
    result = catalog_server.search_products("keyboard")
    assert result.is_error is True
    body = json.loads(result.content[0].text)
    assert body["errorCategory"] == "permission"
    assert body["isRetryable"] is False
    assert REFERENCE in body["message"]


def test_resource_needs_the_token_too(monkeypatch) -> None:
    monkeypatch.delenv(TOKEN_VARIABLE, raising=False)
    with pytest.raises(ValueError, match=TOKEN_VARIABLE):
        catalog_server.catalog_schema()
    monkeypatch.setenv(TOKEN_VARIABLE, "abc")
    monkeypatch.delenv(catalog_server.DATA_VARIABLE, raising=False)
    schema = json.loads(catalog_server.catalog_schema())
    assert schema == product_schema(shop_products())


def test_catalog_server_offers_one_tool_and_one_resource() -> None:
    tools = asyncio.run(catalog_server.server.list_tools())
    assert [tool.name for tool in tools] == ["search_products"]
    resources = asyncio.run(catalog_server.server.list_resources())
    assert [str(one.uri) for one in resources] == ["catalog://schema"]
    assert catalog_server.server.name == "catalog"


def test_description_of_the_catalog_tool_answers_the_five_questions() -> None:
    tools = asyncio.run(catalog_server.server.list_tools())
    text = tools[0].description
    for part in (
        "Search the product catalog",  # what it does
        "Use it when",  # when to use it
        'for example "keyboard"',  # the input, with an example
        "the list is empty",  # what comes back when nothing is found
        "Prefer this tool to a text search",  # the neighbour
        "catalog://schema",  # where the fields are
    ):
        assert part in text
    assert len([s for s in text.split(". ") if s.strip()]) >= 4


def test_notes_server_offers_one_tool_and_no_resource() -> None:
    tools = asyncio.run(notes_server.server.list_tools())
    assert [tool.name for tool in tools] == ["search_notes"]
    assert asyncio.run(notes_server.server.list_resources()) == []
    assert notes_server.server.name == "supplier-notes"
    assert "Use it when" in tools[0].description


def test_notes_search_finds_lines_with_their_document() -> None:
    found = find_lines("LEAD TIME")
    assert [one["document"] for one in found] == [
        "alder_offer.md",
        "harbor_dock_terms.md",
        "lotus_port_price_list.md",
    ]
    assert all("lead time" in one["line"].lower() for one in found)
    assert find_lines("no such thing") == []
    assert find_lines("  ") == []
    assert notes_server.search_notes("lead time")["count"] == 3

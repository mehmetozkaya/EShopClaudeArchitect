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

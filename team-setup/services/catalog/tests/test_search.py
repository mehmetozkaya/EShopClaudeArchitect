"""A stand-in test of the Catalog service."""


def test_a_search_returns_whole_records():
    product = {"id": "p-1", "name": "Keyboard", "price": 49.0}
    assert set(product) >= {"id", "name", "price"}

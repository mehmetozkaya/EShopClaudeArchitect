"""Search in the catalog by a part of the product name."""


def find_by_name(products: list[dict], text: str) -> list[dict]:
    """The products whose name holds the text, in any case."""
    wanted = text.lower()
    return [
        product
        for product in products
        if wanted in product["name"].lower()
    ]

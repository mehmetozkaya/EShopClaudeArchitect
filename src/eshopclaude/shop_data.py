"""Read the sample data of the EShopClaude shop from the folder data."""

import json
from pathlib import Path
from typing import Any

DATA_DIR: Path = Path(__file__).resolve().parents[2] / "data"


def load_products() -> list[dict[str, Any]]:
    """Return the products of the catalog from products.json."""
    return json.loads((DATA_DIR / "products.json").read_text(encoding="utf-8"))


def load_customers() -> list[dict[str, Any]]:
    """Return the customers from customers.json."""
    return json.loads((DATA_DIR / "customers.json").read_text(encoding="utf-8"))


def load_orders() -> list[dict[str, Any]]:
    """Return the orders from orders.json."""
    return json.loads((DATA_DIR / "orders.json").read_text(encoding="utf-8"))


def load_refund_policy() -> str:
    """Return the text of refund_policy.md."""
    return (DATA_DIR / "refund_policy.md").read_text(encoding="utf-8")


SUPPLIER_DIR: Path = DATA_DIR / "suppliers"


def supplier_document_names() -> list[str]:
    """Return the file names of the supplier documents, sorted."""
    return sorted(path.name for path in SUPPLIER_DIR.glob("*.md"))


def load_supplier_document(name: str) -> str:
    """Return the text of one supplier document, by its file name."""
    return (SUPPLIER_DIR / name).read_text(encoding="utf-8")

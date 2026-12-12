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

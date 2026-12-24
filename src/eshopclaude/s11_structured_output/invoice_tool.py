"""The extraction tool: its description and its input schema.

The tool has no code behind it. The model fills in its input, and the
input is the record that we want.

Print the fields with: python -m eshopclaude.s11_structured_output.invoice_tool
"""

from typing import Any

DATE = {"type": "string", "format": "date"}

LINE: dict[str, Any] = {
    "type": "object",
    "properties": {
        "description": {"type": "string"},
        "quantity": {
            "type": ["number", "null"],
            "description": "Null when the document gives no exact number.",
        },
        "quantity_words": {
            "type": ["string", "null"],
            "description": (
                "The words of the document when quantity is null, "
                "such as 'a few boxes'. Null in every other case."
            ),
        },
        "unit_price": {"type": ["number", "null"]},
        "amount": {
            "type": "number",
            "description": "The amount of this line. A discount is negative.",
        },
    },
    "required": [
        "description", "quantity", "quantity_words", "unit_price", "amount",
    ],
    "additionalProperties": False,
}

INVOICE_SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "document_kind": {
            "type": "string",
            "enum": ["invoice", "credit_note", "other", "unclear"],
            "description": (
                "invoice: it asks us to pay. credit_note: it gives money "
                "back. other: another kind of document, named in "
                "document_kind_detail. unclear: the document does not say "
                "what it is."
            ),
        },
        "document_kind_detail": {
            "type": ["string", "null"],
            "description": "The kind in a few words, only for other.",
        },
        "supplier_name": {"type": "string"},
        "supplier_number": {
            "type": ["string", "null"],
            "description": (
                "The number that our shop gave this supplier, such as "
                "S-1001. Null when the document does not print it."
            ),
        },
        "invoice_number": {
            "type": "string",
            "description": "The supplier's own number of this document.",
        },
        "order_number": {
            "type": ["string", "null"],
            "description": (
                "The number of our purchase order, such as PO-7001. Null "
                "when the document does not print it."
            ),
        },
        "invoice_date": {**DATE, "description": "The date of the document."},
        "due_date": {
            "anyOf": [DATE, {"type": "null"}],
            "description": (
                "The day until which we must pay. Null when the document "
                "prints no such date."
            ),
        },
        "currency": {
            "type": "string",
            "description": "The three letters of the currency: USD, EUR.",
        },
        "lines": {"type": "array", "items": LINE},
        "stated_total": {
            "type": "number",
            "description": "The total as the document prints it.",
        },
    },
    "required": [
        "document_kind", "document_kind_detail", "supplier_name",
        "supplier_number", "invoice_number", "order_number",
        "invoice_date", "due_date", "currency", "lines", "stated_total",
    ],
    "additionalProperties": False,
}

INVOICE_TOOL: dict[str, Any] = {
    "name": "extract_invoice",
    "description": (
        "Record the data of one document that a supplier sent to the "
        "EShopClaude shop: an invoice, a credit note, or another document "
        "with amounts, such as a proforma invoice. Call it one time for "
        "each document. Every value comes from the document. When the "
        "document does not print a value, use null for it."
    ),
    "input_schema": INVOICE_SCHEMA,
}


def may_be_null(field: dict[str, Any]) -> bool:
    """True when the schema of a field accepts null."""
    if "anyOf" in field:
        return any(may_be_null(one) for one in field["anyOf"])
    kinds = field["type"]
    return "null" in (kinds if isinstance(kinds, list) else [kinds])


def rows(schema: dict[str, Any], start: str = "") -> list[tuple[str, bool]]:
    """Every field with its full name, and if it may be null."""
    found = []
    for name, field in schema["properties"].items():
        found.append((start + name, may_be_null(field)))
        if field.get("type") == "array":
            found += rows(field["items"], f"{start}{name}[].")
    return found


def main() -> None:
    """Print the fields as a table."""
    print(f"The tool {INVOICE_TOOL['name']}")
    print()
    print(f"{'field':<24}may be null")
    for name, null in rows(INVOICE_SCHEMA):
        print(f"{name:<24}{'yes' if null else 'no'}")


if __name__ == "__main__":
    main()

"""Step 4: the 100 documents of the batch, made by a program.

The program knows the values that it writes, so every record can be
checked. Four suppliers write in four forms. Some documents lack a
value, five have a mistake of the supplier, and one is too long.

Print one of them, for example:
  python -m eshopclaude.lab3_invoice_pipeline.mailbox table-001
"""

import sys
import textwrap
from dataclasses import dataclass
from datetime import date, timedelta
from decimal import ROUND_HALF_UP, Decimal
from typing import Any

from eshopclaude.s11_structured_output.batch_plan import PAGE_BREAK

FORMS = {"table": 41, "mail": 30, "german": 19, "credit": 10}
LOG_LINES = 90_000  # more than a million tokens, so the API refuses it
ITEMS = {
    "table": (
        ("AP-Dock 8, USB-C docking station", "41.00"),
        ("AP-Stand 2, laptop stand", "19.00"),
        ("AP-Cam 3, conference camera", "109.50"),
        ("Power cable, EU, 1.5 m", "1.10"),
    ),
    "mail": (
        ("HD-11 Pro docking stations", "46.00"),
        ("HD-A2 monitor arms", "28.50"),
        ("HD-K4 keyboards", "23.75"),
    ),
    "german": (
        ("NK-C1, USB-C-Kabel, 1 m", "2.40"),
        ("NK-H2, HDMI-Kabel, 2 m", "3.15"),
        ("NK-L5, LAN-Kabel, 5 m", "4.85"),
    ),
    "credit": (
        ("LP-D10, docking station", "33.50"),
        ("LP-W01, webcam, 1080p", "21.30"),
        ("LP-K01, keyboard, US layout", "18.90"),
    ),
}
SUPPLIERS = {
    "table": "S-1043", "mail": "S-1050", "german": "S-1072",
    "credit": "S-1061",
}


@dataclass(frozen=True)
class Made:
    """One document, and the values that it prints."""

    name: str
    form: str
    text: str
    reading: dict[str, Any]


def cents(value: Decimal) -> Decimal:
    """An amount with two places."""
    return value.quantize(Decimal("0.01"), ROUND_HALF_UP)


def en(value: Decimal | int) -> str:
    """1,234.50, and 1,234 for a quantity."""
    return f"{value:,}"


def de(value: Decimal | int) -> str:
    """1.234,50: the point and the comma change places."""
    return en(value).translate(str.maketrans(",.", ".,"))


@dataclass
class Facts:
    """What a document says, before it gets its form."""

    n: int
    form: str
    supplier: str | None
    order: str | None
    written: date
    due: date | None
    currency: str | None
    items: list[tuple[str, int, Decimal, Decimal]]
    extras: list[tuple[str, Decimal]]
    printed_total: Decimal
    wrong: bool

    @property
    def order_text(self) -> str:
        """Our order number, as four people write it."""
        digits = (self.order or "")[3:]
        forms = (f"PO-{digits}", f"PO {digits}", digits, f"PO-{digits}/2")
        return forms[self.n % 4]


def facts_of(n: int, form: str) -> Facts:
    """The values of document n. The same number gives the same values."""
    choice = ITEMS[form]
    wrong_total, wrong_line = n % 33 == 20, n % 50 == 14
    items = []
    for k in range(1 if form == "credit" else 1 + n % 3):
        name, price = choice[(n + k) % len(choice)]
        quantity = 4 + (n * 7 + k * 13) % 90
        if form == "german":
            quantity *= 25
        one = Decimal(price)
        mistake = 90 if wrong_line and k == 0 else 0
        items.append((name, quantity, one, one * quantity + mistake))
    goods = sum((one[3] for one in items), Decimal("0"))
    extras = []
    if form in ("table", "german"):
        freight = Decimal("35.00") + 5 * (n % 7)
        words = ("Freight", "VAT 19 %")
        if form == "german":
            words = ("Fracht", "USt 19 %")
        tax = cents((goods + freight) * Decimal("0.19"))
        extras = [(words[0], freight), (words[1], tax)]
    elif form == "mail" and n % 2:
        extras = [("transport", Decimal("45.00"))]
    total = cents(goods + sum((one[1] for one in extras), Decimal("0")))
    written = date(2026, 12, 1) + timedelta(days=n % 20)
    prints_a_day = form != "credit" and n % 3 == 0
    return Facts(
        n=n,
        form=form,
        supplier=None if n % 9 == 4 else SUPPLIERS[form],
        order=None if n % 11 == 5 else f"PO-{7800 + n}",
        written=written,
        due=written + timedelta(days=30) if prints_a_day else None,
        currency=None if n % 25 == 12 else (
            "EUR" if form in ("table", "german") else "USD"
        ),
        items=items,
        extras=extras,
        printed_total=total + 90 if wrong_total else total,
        wrong=wrong_total or wrong_line,
    )


def table_text(f: Facts) -> str:
    """Alder: a table with a list price and a net price."""
    lines = ["ALDER PERIPHERALS GMBH", "Hamburg, Germany", ""]
    lines.append(f"INVOICE {number_of(f):<42}{f.written:%d/%m/%Y}")
    lines.append(f"Customer no.: {40000 + f.n}")
    if f.order:
        lines.append(f"Your order: {f.order_text}")
    if f.supplier:
        lines.append(f"Our number in your system: {f.supplier}")
    lines.append("")
    lines.append(
        f"{'Item':<34}{'Qty':>5}{'List price':>12}{'Net price':>11}"
        f"{'Amount':>12}"
    )
    for name, quantity, price, amount in f.items:
        lines.append(
            f"{name:<34}{quantity:>5}{en(cents(price * 5 / 4)):>12}"
            f"{en(price):>11}{en(amount):>12}"
        )
    for name, amount in f.extras:
        lines.append(f"{name:<62}{en(amount):>12}")
    lines.append(
        f"{'TOTAL ' + (f.currency or ''):<62}{en(f.printed_total):>12}"
    )
    lines.append("")
    lines.append(
        f"Please pay by {f.due:%d/%m/%Y}." if f.due
        else "Payment: 30 days net."
    )
    return "\n".join(line.rstrip() for line in lines) + "\n"


def mail_text(f: Facts) -> str:
    """Harbor Dock: the invoice is an e-mail in running text."""
    unit = f" {f.currency}" if f.currency else ""
    said = [
        f"{quantity} {name} at {en(price)}{unit} each, which makes "
        f"{en(amount)}{unit}"
        for name, quantity, price, amount in f.items
    ]
    text = f"We have sent you {', and '.join(said)}."
    for name, amount in f.extras:
        text += f" The {name} is {en(amount)}{unit} this time."
    text += f" All together this is {en(f.printed_total)}{unit}."
    if f.order:
        text += f" You ordered it with your number {f.order_text}."
    if f.supplier:
        text += f" In your books we are supplier {f.supplier}."
    text += (
        f" Please pay by {f.due.day} {f.due:%B %Y}." if f.due
        else " Payment as agreed in our supply terms."
    )
    return (
        "From: billing@harbordock.example\n"
        "To: purchasing@eshopclaude.example\n"
        f"Subject: Invoice {number_of(f)}\n\n"
        "Hello,\n\n"
        f"this e-mail is our invoice {number_of(f)}, dated "
        f"{f.written.day} {f.written:%B %Y}.\n"
        f"{textwrap.fill(text, 70, break_on_hyphens=False)}\n\n"
        "Best regards\nHarbor Dock Supply B.V., Rotterdam\n"
    )


def german_text(f: Facts) -> str:
    """Nordlicht: German words, and a comma before the cents."""
    lines = ["NORDLICHT KABEL GMBH & CO. KG", "Kiel", ""]
    lines.append(f"RECHNUNG Nr. {number_of(f)}")
    lines.append(f"Rechnungsdatum: {f.written:%d.%m.%Y}")
    lines.append(f"Kundennummer: {88000 + f.n}")
    if f.order:
        lines.append(f"Ihre Bestellung: {f.order_text}")
    if f.supplier:
        lines.append(f"Unsere Nummer bei Ihnen: {f.supplier}")
    lines.append("")
    lines.append(
        f"{'Artikel':<32}{'Menge':>8}{'Einzelpreis':>14}{'Betrag':>12}"
    )
    for name, quantity, price, amount in f.items:
        lines.append(
            f"{name:<32}{de(quantity):>8}{de(price):>14}{de(amount):>12}"
        )
    for name, amount in f.extras:
        lines.append(f"{name:<54}{de(amount):>12}")
    lines.append(
        f"{'Gesamtbetrag ' + (f.currency or ''):<54}"
        f"{de(f.printed_total):>12}"
    )
    lines.append("")
    lines.append(
        f"Zahlbar bis {f.due:%d.%m.%Y}." if f.due
        else "Zahlbar innerhalb von 30 Tagen."
    )
    return "\n".join(line.rstrip() for line in lines) + "\n"


def credit_text(f: Facts) -> str:
    """Lotus Port: a credit note, which gives money back."""
    unit = f" {f.currency}" if f.currency else ""
    name, quantity, price, amount = f.items[0]
    lines = ["LOTUS PORT ELECTRONICS LTD", "Shenzhen, China", ""]
    lines.append(f"CREDIT NOTE No. {number_of(f)}")
    lines.append(f"Date: {f.written.isoformat()}")
    lines.append(f"For our invoice LP-CI-{1000 + f.n}")
    if f.order:
        lines.append(f"Buyer's order: {f.order_text}")
    if f.supplier:
        lines.append(f"Supplier no. at the buyer: {f.supplier}")
    lines += [
        "",
        f"Returned: {name}",
        f"{quantity} pieces at {en(price)}{unit}: {en(amount)}{unit}",
        "",
        f"Total credit: {en(f.printed_total)}{unit}",
        "",
        f"We transfer it by {(f.written + timedelta(days=7)).isoformat()}.",
    ]
    return "\n".join(lines) + "\n"


def number_of(f: Facts) -> str:
    """The supplier's own number of the document."""
    form = {
        "table": "AP-2026-{:04d}", "mail": "HD/2026/{:04d}",
        "german": "2026-{:04d}", "credit": "LP-CN-{:04d}",
    }[f.form]
    return form.format(5000 + f.n)


def reading_of(f: Facts) -> dict[str, Any]:
    """Our own reading. A line with one number: only its amount counts."""
    lines: list[list[float]] = [
        [quantity, float(price), float(amount)]
        for _, quantity, price, amount in f.items
    ]
    lines += [[float(amount)] for _, amount in f.extras]
    return {
        "document_kind": "credit_note" if f.form == "credit" else "invoice",
        "supplier_number": f.supplier,
        "invoice_number": number_of(f),
        "order_number": f.order,
        "invoice_date": f.written.isoformat(),
        "due_date": f.due.isoformat() if f.due else None,
        "currency": f.currency,
        "lines": lines,
        "stated_total": float(f.printed_total),
        "conflict_detected": f.wrong,
    }


def log_of_the_warehouse() -> str:
    """What one supplier puts behind an invoice by mistake."""
    return "".join(
        f"2026-12-{1 + n % 28:02d} {n % 24:02d}:{n % 60:02d};GATE {n % 9};"
        f"PALLET {n:07d};SCAN OK;OPERATOR {n % 40:02d}\n"
        for n in range(LOG_LINES)
    )


TEXTS = {
    "table": table_text, "mail": mail_text, "german": german_text,
    "credit": credit_text,
}


def mailbox() -> dict[str, Made]:
    """All documents by their names. A name is the custom_id."""
    made = {}
    n = 0
    for form, count in FORMS.items():
        for k in range(1, count + 1):
            n += 1
            facts = facts_of(n, form)
            text = TEXTS[form](facts)
            if form == "table" and k == count:
                text += PAGE_BREAK + log_of_the_warehouse()
            name = f"{form}-{k:03d}"
            made[name] = Made(name, form, text, reading_of(facts))
    return made


def main(arguments: list[str]) -> int:
    """Print the names, or one document."""
    made = mailbox()
    if len(arguments) != 1 or arguments[0] not in made:
        print(f"{len(made)} documents: {', '.join(made)}")
        print("Name one of them to print it.")
        return 0 if not arguments else 2
    text = made[arguments[0]].text
    page, _, rest = text.partition(PAGE_BREAK)
    print(page)
    if rest:
        print(f"... and a second page with {len(rest):,} characters")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

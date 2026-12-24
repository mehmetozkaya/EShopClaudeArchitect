Two examples. The documents are invented. Each one shows a document, its record, and why the record is right.

<example>
<document>
QUAYSIDE AUDIO LTD                                     Bristol, UK

INVOICE QA-5518                                   Date: 05/10/2026
Customer 7003                         Your order no. 7718/3, Purchasing
Our supplier number with you: S-1090

Item                          Qty    List price    Your price     Amount
QA-H1, headset                 40         55.00         49.50   1,980.00
Carriage                                                           30.00
VAT 20 %                                                          402.00
TOTAL GBP                                                       2,412.00

Payment within 14 days.
</document>
<record>
{"document_kind": "invoice", "document_kind_detail": null, "supplier_name": "Quayside Audio Ltd", "supplier_number": "S-1090", "invoice_number": "QA-5518", "order_number": "PO-7718", "invoice_date": "2026-10-05", "due_date": null, "currency": "GBP", "lines": [{"description": "QA-H1, headset", "quantity": 40, "quantity_words": null, "unit_price": 49.5, "amount": 1980.0}, {"description": "Carriage", "quantity": null, "quantity_words": null, "unit_price": null, "amount": 30.0}, {"description": "VAT 20 %", "quantity": null, "quantity_words": null, "unit_price": null, "amount": 402.0}], "stated_total": 2412.0, "calculated_total": 2412.0, "conflict_detected": false, "conflict_note": null}
</record>
<why>
Our order numbers are PO- and four digits, so 7718/3 is PO-7718. The unit price is the one that gives the amount: 49.50, and not the list price. Carriage and tax are part of the total, so each one is a line. "Within 14 days" is a period, and not a date, so due_date is null.
</why>
</example>

<example>
<document>
Subject: our delivery of last week, FO-2207

Hello Ms. Novak,

here is our bill for the desk lamps, number FO-2207 of 21 September 2026.
You asked for them with order PO 7702. The 15 lamps are 31.00 each,
465.00 together, and a few spare bulbs came along for 12.00. So it is
477.00 altogether, please by the end of next month.

Kind regards, Fjord Office AS, Bergen
</document>
<record>
{"document_kind": "invoice", "document_kind_detail": null, "supplier_name": "Fjord Office AS", "supplier_number": null, "invoice_number": "FO-2207", "order_number": "PO-7702", "invoice_date": "2026-09-21", "due_date": null, "currency": null, "lines": [{"description": "Desk lamp", "quantity": 15, "quantity_words": null, "unit_price": 31.0, "amount": 465.0}, {"description": "Spare bulbs", "quantity": null, "quantity_words": "a few", "unit_price": null, "amount": 12.0}], "stated_total": 477.0, "calculated_total": 477.0, "conflict_detected": false, "conflict_note": null}
</record>
<why>
Running text has the same fields as a table. No currency is printed, and a supplier in Norway can bill in several currencies, so currency is null. The e-mail does not print our number of this supplier, so supplier_number is null. "The end of next month" is no printed date.
</why>
</example>

# Lab 3, step 1: a schema for documents that lack a value

**The exercise of the guide:** define an extraction tool with required and optional fields, an enum with "other" and a detail, and nullable fields for information that a document may not have. Process documents where some fields are absent, and verify that the model returns null and does not make up a value.

## Goal

Eight new documents become eight records. Every value that a document does not print is null in its record.

## What you build

The tool of Section 11 has most of it already: `document_kind` with `other` and a detail, and null for the supplier number, the order number and the due date. New documents show what the schema still lacks:

- `alder-0466` prints no currency. The schema of Section 11 does not allow null there, so a model can only write a currency that nobody printed.
- `alder-m0460` is a payment reminder. The schema of Section 11 says "invoice: it asks us to pay", and a reminder asks us to pay too.

So you build two things:

- `lab_schema`: the same schema, with a `currency` that may be null, and with a description of `document_kind` that names a reminder as an example of `other`.
- `errors_of`: a currency that is null is no error for the validation. An error would go back to the model as a request for a currency, and the document does not have one.

## Reference code

- `src/eshopclaude/lab3_invoice_pipeline/lab_tool.py`: the schema, the tool and the request of the lab.
- `src/eshopclaude/lab3_invoice_pipeline/compare.py`: puts a record beside our own reading.
- `src/eshopclaude/s11_structured_output/invoice_tool.py`: the tool of Section 11, unchanged.

## Check, without a key

```text
python -m pytest tests/lab3_invoice_pipeline/test_step1_schema.py -q
```

## Recorded output

One kept live run of nine requests: one for each document, and `alder-0466` once more with the schema of Section 11.

- `recorded/step1_schema.txt`

## Look at

- The table: every `null`, and every value with `*`.
- The last lines: the currency of `alder-0466` with both schemas.

# Lab 3, step 3: two examples for two forms of a document

**The exercise of the guide:** add few-shot examples that show the extraction from documents with varied formats, such as running text against a table, and verify that the model handles the variety better.

## Goal

The first answer is right more often, so fewer documents need a retry. This matters before a batch: an error in the prompt repeats in every document.

## What you build

Two examples at the end of the system prompt, in `prompts/examples.md`: one table and one e-mail. Each one shows a document, its record, and why the record is right. Both come from suppliers that are in no other document of the lab.

| What the two examples show | How |
| --- | --- |
| An order number in our own form | "7718/3" becomes `PO-7718` |
| The price that gives the amount | The net price, and not the list price |
| Freight and tax are lines | So the lines add up to the total |
| A period is no date | "Within 14 days" gives `null` |
| What is not printed is null | No currency, no number of the supplier |

The rules of the prompt still say that nothing is worked out. `PO-7718` is the same value in another form, so it is right. A currency that nobody printed is a new value, so it is wrong.

Each point could be a rule in the prompt too. An example shows several of them together, and it shows how they look in a record.

## Reference code

- `src/eshopclaude/lab3_invoice_pipeline/prompts/examples.md`: the two examples.
- `src/eshopclaude/lab3_invoice_pipeline/lab_tool.py`: `lab_request` puts them after the rules.

## Check, without a key

```text
python -m pytest tests/lab3_invoice_pipeline/test_step3_examples.py -q
```

The test reads the examples like records of the model: they must follow the schema and pass every check. A wrong example teaches a wrong record.

## Recorded output

- `recorded/step3_examples.txt`: the same eight documents, with the examples.

## Look at

- The table "first answers": without examples, and with two examples. More than 7 of 8 without an error is not possible: the mistake of `harbor-2290` stands in the document.
- The documents that still have an error.

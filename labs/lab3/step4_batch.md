# Lab 3, step 4: one batch of 100 documents

**The exercise of the guide:** submit a batch of 100 documents with the Message Batches API, handle failures by `custom_id`, send failed documents again with a modification, such as smaller chunks for a document that was too long, and calculate the total time against the promise.

## Goal

100 documents go out in one batch, at half the price. Only the failed ones go out again, each with the change that it needs.

## What you build

- `batch_requests`: one request for each document, with the prompt of step 3. The `custom_id` is our own name of the document.
- `finish`: what happens with one result. The table shows it.

| The result | What we change | Where it goes |
| --- | --- | --- |
| `succeeded`, and the record has no error | Nothing goes out | Accepted, or to a person |
| `succeeded`, and the record has an error | The errors go along | Into the retry loop of step 2 |
| `succeeded`, and there is no record in the answer | Nothing | Out again, as it was |
| `errored`, "prompt is too long" | Only the page with the invoice | Out again |
| `errored` for another reason of the API, or `expired` | Nothing | Out again, as it was |
| `errored`, because our request is wrong | It would fail again | To a person |

One document of the batch is too long on purpose. Behind the invoice of `table-041` stands the log of a warehouse, 90,000 lines. `invoice_pages` cuts the file at its page breaks, and it keeps the page with the invoice.

**The time.** The promise is 30 hours, and a batch can take 24. A document waits up to 4 hours for its batch. A second batch would need 24 hours again, and 2 to spare. 30 minus 4 leaves 26 hours before the first batch has even run, so there is never room for a second one. The second round goes to the synchronous API, at the full price.

## Reference code

- `src/eshopclaude/lab3_invoice_pipeline/batch.py`: the requests, the price, and `finish`.
- `src/eshopclaude/lab3_invoice_pipeline/mailbox.py`: makes the 100 documents.
- `src/eshopclaude/lab3_invoice_pipeline/live_run.py`: `step4` sends the batch, waits for it, and makes the second round.
- `src/eshopclaude/s11_structured_output/batch_plan.py`: the match by `custom_id`, and the plan from the promise.

## Check, without a key

```text
python -m pytest tests/lab3_invoice_pipeline/test_step4_batch.py -q
```

## Recorded output

- `recorded/step4_batch.txt`: the batch as it came back: its time, its price, and every failure.
- `recorded/step4_second_round.txt`: what went out again, the time against the promise, and the end of all 100 documents.

## Look at

- `table-041`: the error of the API, and the change before it went out again.
- The time of the batch, and the 24 hours of the plan. The time until we read the results counts too.
- The second round: `table-014` and `mail-023` are read right, and they come back with an error all the same. The mistake is the supplier's.
- The last table: how many records are accepted, and the values that differ from the ones that the program wrote.
- `Accepted, with a value that is wrong`: no check of ours finds such a value.

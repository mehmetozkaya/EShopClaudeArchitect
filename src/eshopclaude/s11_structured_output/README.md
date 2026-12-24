# Section 11: data from supplier invoices (task statements 4.3 to 4.5)

The suppliers of the EShopClaude shop send invoices as tables, as e-mails and as proforma invoices. A program of the shop needs the data of each document in one form. This example uses an extraction tool with a JSON schema: the model fills in the input of the tool, and this input is the record.

| File | What it is |
| --- | --- |
| `data/invoices/` in the root | The documents. The suppliers and their invoices are invented for this course |
| `invoice_tool.py` | The tool: its description and its input schema |
| `prompts/extraction.md` | The rules for the values, such as the order of day and month. They stand beside the schema |
| `extraction.py` | Builds the request with one of two settings, and reads the record from the answer |
| `expected_records.json` | Our own reading of each document. The model does not get this file |
| `live_run.py` | Sends the three documents to a real model |
| `compare_runs.py` | Puts the records of the two kept runs beside our own reading |
| `checked_tool.py`, `prompts/checks.md` | The same tool with three more fields, `calculated_total`, `conflict_detected` and `conflict_note`, and the rules for them |
| `invoice_model.py` | The validation with Pydantic: what a schema cannot check |
| `retry_loop.py` | Reads a document, validates the record, and tries again only when a retry can help |
| `retry_demo.py`, `prepared_answers.json` | Five documents through the loop, with prepared answers |
| `batch_plan.py` | The plan of a batch, its requests, the match by `custom_id`, and what goes out again |
| `batch_demo.py`, `prepared_batch_results.jsonl` | One batch of six documents, with prepared results in the shape of the API |

## Run it yourself

Set up the repository once, as the README in the root says. Then:

```text
git checkout s11-invoice-schema
python -m pip install -e ".[dev]"
python -m pytest tests/s11_structured_output -q
python -m eshopclaude.s11_structured_output.invoice_tool
python -m eshopclaude.s11_structured_output.compare_runs
```

None of these commands needs an API key.

The next step of the example, the validation and the retry loop, has its own tag:

```text
git checkout s11-validation-retry
python -m pip install -e ".[dev]"
python -m pytest tests/s11_structured_output -q
python -m eshopclaude.s11_structured_output.retry_demo
```

The last step is the batch plan:

```text
git checkout s11-batch-plan
python -m pip install -e ".[dev]"
python -m pytest tests/s11_structured_output -q
python -m eshopclaude.s11_structured_output.batch_demo
```

## The fields

`invoice_tool` prints this table:

```text
The tool extract_invoice

field                   may be null
document_kind           no
document_kind_detail    yes
supplier_name           no
supplier_number         yes
invoice_number          no
order_number            yes
invoice_date            no
due_date                yes
currency                no
lines                   no
lines[].description     no
lines[].quantity        yes
lines[].quantity_words  yes
lines[].unit_price      yes
lines[].amount          no
stated_total            no
```

- **The question for each field is: can a real document lack this value?** An e-mail invoice can lack the due date, so `due_date` may be null. If the schema forced a date there, the model could only invent one.
- **Every document of this mailbox has a total,** so `stated_total` may not be null. A null there would hide a mistake of the reading.
- **Every field is in `required`, also the ones that may be null.** The exam guide calls such a field optional (nullable). Today's documentation advises to keep it required and to allow null, because a model can leave out an optional field although the document has the value.
- **`document_kind` has two ways out.** `other` is for a kind that is not in the list, and `document_kind_detail` names it. `unclear` is for a document that does not say what it is.
- **`quantity_words` keeps the words of the document** when there is no exact number.

## Two settings for one tool

| Setting | `tool_choice` | `strict` | What it means |
| --- | --- | --- | --- |
| `forced_tool` | `{"type": "tool", "name": "extract_invoice"}` | not set | The setting of the exam guide: the model must call this tool |
| `auto_strict` | `{"type": "auto"}` | `true` | For models that refuse a forced tool. The message asks for the tool, and the code checks that a call came back |

In both answers the record is the input of the tool call. `record_of` in `extraction.py` reads it only when the stop reason is `tool_use` and the answer holds exactly one call. After every other stop reason the input can be cut off, or it is not there at all.

`strict` does not replace a forced tool. It makes the input follow the schema when the model calls the tool. It does not make the model call it.

## What the kept runs show

The kept runs are in `live/s11-invoice-schema/`. `compare_runs` puts the two runs that read the documents beside our own reading:

```text
alder-0417        our reading     forced_tool     auto_strict
  document_kind   invoice         same            same
  supplier_number S-1043          same            same
  invoice_number  AP-2026-0417    same            same
  order_number    PO-7714         same            same
  invoice_date    2026-11-20      same            same
  due_date        2026-12-04      same            same
  currency        USD             same            same
  stated_total    8420.0          same            same
  lines           2 lines         same            same

harbor-2231       our reading     forced_tool     auto_strict
  document_kind   invoice         same            same
  supplier_number null            same            same
  invoice_number  HD/2026/2231    same            same
  order_number    PO-7729         same            same
  invoice_date    2026-11-25      same            same
  due_date        null            same            same
  currency        USD             same            same
  stated_total    1888.0          same            same
  lines           2 lines         same            same

lotus-1188        our reading     forced_tool     auto_strict
  document_kind   other           same            same
  supplier_number null            same            same
  invoice_number  LP-PF-1188      same            same
  order_number    PO-7731         same            same
  invoice_date    2026-11-27      same            same
  due_date        null            same            same
  currency        USD             same            same
  stated_total    17390.0         same            same
  lines           2 lines         same            same
```

- **The default model refused the forced tool.** The first run ended with an error 400, and the kept file `forced_tool_refused` shows its text. The same model read all three documents with the setting `auto_strict`. For the forced tool we used another model.
- **Both runs read the documents as we do,** in every field of this table. The due date and the supplier number of `harbor-2231` came back as null: the e-mail does not have them, and nothing was invented. `04/12/2026` came back as 4 December, as our line in the prompt says.
- **With `auto`, the model called the tool for all three documents.** Nothing guarantees this, so the code checks it every time.
- **The free texts differ.** One run wrote `ALDER PERIPHERALS GMBH`, as the document prints it, and the other one `Alder Peripherals GmbH`. The kind of `lotus-1188` is "proforma invoice" in one run, and "proforma invoice for customs" in the other. Both are right. So a program does not find a supplier by its name: it uses the supplier number.

**What the runs do not show.** The exam guide warns that a model invents a value for a required field. Our schema allows null from the start, so we did not see this mistake. The runs compare no models and no settings either, because both changed at the same time. And three documents, read one time, are no measurement.

## What a retry can fix

`retry_demo` sends five documents through the loop. The model is a script here: we wrote its answers ourselves, and two of them have a wrong value.

```text
The model is a script. The validation and the loop are real.

alder-0417
  answer 1: due_date: 2026-04-12 is before the invoice_date 2026-11-20
  answer 2: no error
  ACCEPTED, retries: 1

harbor-2231
  answer 1: no error
  TO A PERSON, retries: 0
    supplier_number is null, and accounting needs it

harbor-2260
  answer 1: stated_total: the lines add up to 2760.00, and stated_total is 2622.00
  answer 2: no error
  ACCEPTED, retries: 1

lotus-1188
  answer 1: no error
  TO A PERSON, retries: 0
    document_kind is other: proforma invoice

lotus-1203
  answer 1: no error
  TO A PERSON, retries: 0
    the document contradicts itself: The lines add up to 17,390.00, and the document prints 17,930.00.

5 documents: 2 accepted, 3 to a person
2 retries solved 2 errors
```

- **A retry helps when the document holds the right value.** `04/12/2026` was read with the month first. Both readings are real dates, so the schema accepts both. The validation finds the wrong one, because nobody pays before the invoice is written. In `harbor-2260` the first record left out the line with the discount.
- **A retry cannot help when the value is not in the document.** The number of a supplier stands in the supplier list of the shop, and this e-mail does not print it. Another request would only ask the model to invent it. So the record goes to a person at once.
- **Not every null matters.** Null can also mean that the model did not see a value: the person who fills it in looks into the document too. `harbor-2231` has no due date either, and accounting can work without it. `NEEDED` in `retry_loop.py` names the fields that somebody must fill in.
- **A document can be wrong itself.** The lines of `lotus-1203` do not add up to its printed total. The record keeps both numbers, `calculated_total` and `stated_total`, with `conflict_detected`, and a person asks the supplier. The flag switches off the check of the printed total. So every record with this flag goes to a person: a model cannot use it to hide a wrong reading.
- **The retry is a new, complete request:** the document, the failed record, and the exact errors. An error such as "invalid record" would not tell the model what to look at.
- **An answer without a record gets the same request once more.** The model answered in text, or the API could not keep the form of the schema. That is an error of the form, and a retry can help. It counts toward the same limit. An answer that was cut off or refused goes to a person at once: the same request would end in the same way.
- **The loop has an end:** no error is left, the same errors came back, or two retries are used up. The limit of two is our own number: the exam guide names none.
- **`solved` names the fields that a retry corrected.** A field that was wrong three times, each time with another value, is not solved.

## One batch, and what goes out again

The Message Batches API costs half the price, and a batch can take up to 24 hours. `batch_demo` plans the batches for a promise of 30 hours, and it reads the results of one batch. We wrote these results ourselves, in the shape of the API.

```text
The results are prepared. The plan and the match are real.

The promise: a record 30 hours after its document
  a batch every 4 hours: 00:00, 04:00, 08:00, 12:00, 16:00, 20:00
  the worst case: 4 + 24 = 28 hours, and 2 to spare

custom_id            result     what happens next
alder-0417           succeeded  accepted
harbor-2231          succeeded  to a person
                                  supplier_number is null, and accounting needs it
harbor-2260          succeeded  to the retry loop
                                  stated_total: the lines add up to 2760.00, and stated_total is 2622.00
lotus-1188           succeeded  to a person
                                  document_kind is other: proforma invoice
lotus-1203           expired    send again, unchanged
                                  it was not processed
harbor-2026-archive  errored    send again, split
                                  prompt is too long

Only the failed documents go out again
  now, to the synchronous API: lotus-1203
    2 hours can be left of its promise: too few for a batch
  in the next batch: harbor-2026-archive_0001 to harbor-2026-archive_1500
    1500 requests, and nobody waits for an archive
```

- **The plan starts from the promise.** 30 hours minus 24 hours of processing leaves 6. We keep 2 to spare, so a batch goes out every 4 hours. The windows of 4 hours are the example of the exam guide. The 2 hours to spare are our reading of it.
- **The `custom_id` is our own name of the document,** and not the invoice number. The model has not read this number yet when the request goes out. And the API accepts only letters, digits, `-` and `_` in a `custom_id`, 64 at most: `HD/2026/2231` would be refused.
- **The order of the results says nothing.** `match` puts each result to its request by the `custom_id`, and it stops when the results do not belong to the requests.
- **`succeeded` says that an answer came, and not that the record is right.** So every record goes through the same validation as before. The record of `harbor-2260` goes to the retry loop: its next request is the retry message of `retry_loop.py`.
- **Only the failed documents go out again.** `lotus-1203` goes out as it was, because nothing was wrong with it. The archive was too long, so it is split at its page breaks. This fits our archive, where every invoice has one page. An invoice with two pages would lose its total: split such a file where an invoice ends.
- **A second batch can take 24 hours again.** `lotus-1203` expired, so its 24 hours are over, and it can have waited 4 hours before. Then 2 of the 30 hours are left. It goes to the synchronous API now, at the full price. Nobody waits for the archive, so its parts go into the next batch.

The archive of 1,500 invoices is not in this repository: the demo makes a stand-in for it with the same number of pages. The API refused no real file here.

## What this example does not do

- **A schema checks the form, and not the values.** A wrong total, the invoice number in the field for the order number, and a date that was read with the month first all follow this schema. One test shows it. The validation finds these three. It does not find every wrong value: when the date of the invoice itself was read with the month first, the record can pass both checks.
- **The prepared answers prove the loop, and not the model.** They do not say how often a real model makes such a mistake, or how often a retry solves it.
- **The model reads text here.** A scanned invoice first needs an image or PDF input, or a program that reads the text.
- **The schema expects documents with a number, a date and a total.** A document without them, such as a letter, does not fit. Before you send such documents, allow null in these fields, or sort them out first.
- **No batch is sent.** Lab 3 sends a real one: `labs/lab3/`. The page [Batch processing](https://platform.claude.com/docs/en/build-with-claude/batch-processing) shows the calls: create the batch, ask for its `processing_status` until it is `ended`, and then read the results.
- Three documents are no measurement. Before many documents go out, a team tries the prompt and the schema on a sample with known answers.

## Make the live runs yourself

You need an API key from the Claude Console and one more package. `live/README.md` says how to set the key.

```text
python -m pip install -e ".[live]"
python -m eshopclaude.s11_structured_output.live_run auto_strict
```

For the setting `forced_tool` you need a model that accepts it. Several current models refuse it, and the script then keeps the error. The page [Define tools](https://platform.claude.com/docs/en/agents-and-tools/tool-use/define-tools) lists them. Set the other model in the same terminal, for example in PowerShell:

```text
$env:ANTHROPIC_MODEL = "claude-haiku-5-5"
python -m eshopclaude.s11_structured_output.live_run forced_tool
Remove-Item Env:ANTHROPIC_MODEL
```

On macOS and Linux: `ANTHROPIC_MODEL=claude-haiku-5-5 python -m eshopclaude.s11_structured_output.live_run forced_tool`.

The new runs write over the kept files in `live/s11-invoice-schema/`. To get the kept runs back: `git checkout live/`.

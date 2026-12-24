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

## What this example does not do

- **A schema checks the form, and not the values.** A wrong total, the invoice number in the field for the order number, and a date that was read with the month first all follow this schema. One test shows it. The validation of the values is the next step of this section.
- **The model reads text here.** A scanned invoice first needs an image or PDF input, or a program that reads the text.
- **The schema expects documents with a number, a date and a total.** A document without them, such as a letter, does not fit. Before you send such documents, allow null in these fields, or sort them out first.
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

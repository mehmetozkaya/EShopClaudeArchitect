# Lab 3: a structured data extraction pipeline

This lab is the third preparation exercise of the exam guide (version 1.2), built on the supplier invoices of the EShopClaude shop: a schema with fields that may be null, a retry loop, a few examples, and one real batch of 100 documents. It practises task statements 4.2 to 4.5.

You can do the lab in two ways:

- **Read it.** Each step file names its recorded output. The outputs are kept live runs: what a real model did, as it came. You need no API key.
- **Build it.** Write the code of each step yourself, on a branch of your own, and let the tests check your code. The part "Build it yourself" says how. With an API key you can make the live runs yourself.

## The steps

| Step | File | What you build | Recorded output |
| --- | --- | --- | --- |
| 1 | `step1_schema.md` | A schema in which every value that a document can lack may be null | `recorded/step1_schema.txt` |
| 2 | `step2_retry.md` | A retry loop that knows which errors a retry can solve | `recorded/step2_retry.txt` |
| 3 | `step3_examples.md` | Two examples in the prompt, for a table and for running text | `recorded/step3_examples.txt` |
| 4 | `step4_batch.md` | One real batch of 100 documents, and a second round for the failed ones | `recorded/step4_batch.txt`, `step4_second_round.txt` |
| 5 | the README in `src/eshopclaude/s13_reliability/` | Routing by confidence: which values does a person look at? | `live/s13-confidence-routing/readings.txt` |

Every kept live run has a second file with the same name and the ending `.json`: the full records, the errors, and the tokens of every answer.

## Set-up

Set up the repository once, as the README in the root says. Then:

```text
git checkout lab3-extraction
python -m pip install -e ".[dev]"
python -m pytest tests/lab3_invoice_pipeline -q
```

The tests pass without an API key.

## The documents

The suppliers and their invoices are invented for this course. The three documents of the live runs in Section 11 were easy: two models read every value as we do. These eight in `documents/` are harder, and `documents/expected_records.json` holds our own reading. The model never gets this file.

| Document | What is hard in it |
| --- | --- |
| `alder-0452` | A list price beside the net price, freight and tax under the table, our order number without its letters, and "30 days net" in the place of a date |
| `alder-0466` | No currency anywhere |
| `alder-m0460` | A payment reminder. It asks us to pay, and whoever books it as a new invoice pays two times |
| `harbor-2274` | An e-mail in running text, and "the middle of January" in the place of a date |
| `harbor-2290` | The supplier made a mistake: 25 x 46.00 is not 1,115.00 |
| `harbor-c0107` | A credit note. It names an invoice too, and its last date is no day on which we must pay |
| `lotus-1226` | Fourteen lines on two pages, with a sum that is carried forward, and an order number with "/2" behind it |
| `nordlicht-3381` | German: "1.500 Stk" is 1,500 pieces, "3.600,00" is 3,600.00, "USt" is VAT, and "Kundennummer" is the number of the customer, and not the number of the supplier |

The 100 documents of step 4 are made by a program, `mailbox.py`. It knows the values that it writes, so every record of the batch can be checked. Print one of them:

```text
python -m eshopclaude.lab3_invoice_pipeline.mailbox table-001
```

## Build it yourself

Work on a branch of your own, made from `main`. Our code stays on `main`, so you can compare at any time:

```text
git switch main
git switch -c my-lab3
```

For each step, take our code out, run the test, and see it fail. Then write your own version until the test passes. Read the step file and the test file before you write: the test is the list of what your code must do. The tests check what the code does, so another way to write it passes too.

| Step | Take this out, in `src/eshopclaude/` | Then run | Before, and after |
| --- | --- | --- | --- |
| 1 | `lab3_invoice_pipeline/lab_tool.py`: the code of `lab_schema`. Under its docstring only `return CHECKED_SCHEMA` stays | `python -m pytest tests/lab3_invoice_pipeline/test_step1_schema.py -q` | 5 failed, then 22 passed |
| 2 | `lab3_invoice_pipeline/pipeline.py`: the code of `read_text`. Keep its first lines and its docstring, and write `raise NotImplementedError` under them | `python -m pytest tests/lab3_invoice_pipeline/test_step2_loop.py -q` | 13 failed, then 13 passed |
| 3 | `lab3_invoice_pipeline/prompts/examples.md`: all its text. Write two examples of your own, with the same tags: `<example>`, `<document>`, `<record>`, `<why>` | `python -m pytest tests/lab3_invoice_pipeline/test_step3_examples.py -q` | 6 failed, then 6 passed |
| 4 | `lab3_invoice_pipeline/batch.py`: the code of `finish`, in the same way as in step 2 | `python -m pytest tests/lab3_invoice_pipeline/test_step4_batch.py -q` | 10 failed, then 17 passed |

After a step, compare your version with ours, for example `git diff main -- src/eshopclaude/lab3_invoice_pipeline/pipeline.py`. When you are done, keep your work with `git commit -am "My lab 3"`, and go back with `git switch main`.

## How to read a kept run

- The first lines name the date, the model, the command, and the tokens of all answers of this run.
- `answer 1, of step 1` is an answer that was there already. Every other answer is a new request.
- `changed:` shows a value before and after a retry. A free text, such as a description, can change too.
- `ACCEPTED` and `TO A PERSON` are decisions of our code, and not of the model.
- `*` marks a value that is not what we read in the document.

To print a text again from its `.json` file:

```text
python -m eshopclaude.lab3_invoice_pipeline.report step1
```

## What the kept runs show, as they came

One model made all runs, one time each. So they show what can happen, and not how often.

**Step 1. A schema that does not allow null gets a value that nobody printed.** `alder-0466` prints no currency:

```text
The currency of alder-0466, which prints none
  the schema of Section 11 forces a text: "EUR"
  the schema of the lab allows null: null
```

"EUR" is possible for a supplier in Hamburg. But the same supplier sent another invoice in USD, so nobody can know it from this document.

- **All eight values that the documents do not print came back as null.** "30 days net" and "the middle of January" did not become dates, and "Kundennummer: 88104" did not become the number of the supplier.
- **Our order number came back as it was printed,** in four forms that are not ours: `7752`, `7758`, `PO-7731/2` and `PO7761`. Every other value of the eight records is the one that we read.

**Step 2. A retry solved three errors of five.**

```text
Solved by a retry: harbor-2274 order_number, lotus-1226 order_number, nordlicht-3381 order_number
No error any more, but not what we read: alder-0452 order_number
Not solved: harbor-2290 lines.0.amount
```

- **One retry lost a value.** For `alder-0452` the model changed "7752" to null. An order number may be null, so the error was gone, and our loop accepted the record without it. No check of ours saw this. We know it only because we have our own reading.
- **We left the loop as it was,** because the kept run shows what this code did. In a real system, add one rule: a value that a retry turns into null goes to a person.
- **The model did not correct the mistake of the supplier.** We told it that 25 x 46.00 is 1,150.00. It kept the printed 1,115.00 and the flag `conflict_detected`, and the document went to a person.

**Step 3. With two examples, the first answers had no wrong order number any more.**

```text
first answers                     no examples     two examples
  without an error                3 of 8          7 of 8
  values as we read them          76 of 80        80 of 80
```

`alder-0452` has its order number now, and no retry was needed for it. The last error is the mistake in `harbor-2290`. We wrote the examples before the runs, and we knew these documents.

**Step 4. The batch took one minute, and one request was refused.**

```text
at the end    documents  accepted  to a person  values as we wrote them
table         41         32        9            410 of 410
mail          30         24        6            300 of 300
german        19         15        4            190 of 190
credit        10         9         1            100 of 100
all           100        80        20           1000 of 1000
```

- **One minute is no promise.** The plan still counts with 24 hours, because the next batch can need them.
- **`table-041` was too long:** 3,783,266 tokens, and the model takes 1,000,000. Without the log of the warehouse the same invoice was read right.
- **Two more documents went out again,** `table-014` and `mail-023`. Their suppliers made a mistake, so the retry changed nothing, and a person looks at them.
- **A strict tool works in a batch.** Each of the 99 answers holds one call, and each record follows the schema.
- **1,000 right values say little about real mail.** A program wrote these documents in four forms, and the two examples show the same kinds of trouble. A real mailbox has forms that nobody has seen yet. So a team measures on its own documents, with known answers. Section 13 does this.

**The price and the answers.** The runs cost about 1.94 US dollars together, 1.24 of them for the batch, at the list price of that day. On the synchronous API the same 99 answers would cost 2.49. In 44 of the 99 answers of the batch a block with thinking stood before the call. So code that reads a result must look for the call, and not take the first block.

## Make the live runs yourself

You do not need to: the kept runs are here. If you want to, you need an API key from the Claude Console and the package of the live runs. A live run is billed to that key. Set the key for your terminal only, as `live/README.md` says. Then make the steps in their order, because each step uses the kept run of the step before it:

```text
python -m pip install -e ".[live]"
python -m eshopclaude.lab3_invoice_pipeline.live_run step1
python -m eshopclaude.lab3_invoice_pipeline.live_run step2
python -m eshopclaude.lab3_invoice_pipeline.live_run step3
python -m eshopclaude.lab3_invoice_pipeline.live_run plan
python -m eshopclaude.lab3_invoice_pipeline.live_run step4
```

`plan` needs no key and sends nothing: it says what the batch will cost. Look up the prices of today first: `batch.py` holds the ones of our run. `step4` shows the same lines and asks before it sends. Most batches end within an hour, and the limit is 24 hours. You can stop the waiting with Ctrl+C: the same command goes on with the same batch. It keeps the ID of the batch in `labs/lab3/batch_sent.json`, which is not in git.

A new run writes over the kept files: use `git diff` to compare, and `git checkout labs/` to get the kept runs back. Some tests of the kept runs can then fail on your computer, because they check what our runs showed.

## What this lab does not do

- **Eight documents are no measurement.** They show how a team works on its prompt, and not how good a model is.
- **We wrote the examples of step 3 for the kinds of trouble that these eight documents have.** So a better result on the same documents is no surprise. The batch has new documents.
- **The 100 documents of the batch come from a program,** in four forms. Real suppliers have more ideas.
- **The model reads text here.** A scanned invoice first needs an image or PDF input, or a program that reads the text.
- **A right total proves nothing about the other values.** The checks find a wrong sum or a date in the wrong order. They do not find an invented day of payment that looks possible. Section 13 works on this question.

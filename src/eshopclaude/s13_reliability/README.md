# Section 13: which values does a person check? (task statement 5.5)

A model reads the invoices of the suppliers of the EShopClaude shop, and nearly all of its values are right. So the finance team wants to stop checking. This example shows why one good number is not enough, and how a labeled set decides which values a person still sees.

| File | What it is |
| --- | --- |
| `documents.py` | 90 documents of three kinds, made by a program: PDFs, e-mails and scans. The program knows what stands on every paper, and it plays the scanner too |
| `confidence_tool.py`, `prompts/reading.md` | The tool and the prompt: six values, and a confidence for each one |
| `accuracy.py` | Compares the readings with the papers, by kind of document and by field |
| `routing.py` | The limits, the way of every value, the queue for a person, and the sample |
| `routing_demo.py` | Prints the tables from the kept live run |
| `live_run.py` | One batch with a real model: it reads all 90 documents |

## Run it yourself

Set up the repository once, as the README in the root says. Then:

```text
git checkout s13-confidence-routing
python -m pip install -e ".[dev]"
python -m pytest tests/s13_reliability -q
python -m eshopclaude.s13_reliability.routing_demo
python -m eshopclaude.s13_reliability.documents scan-17
```

None of these commands needs an API key. The last one prints one scan, and under it the values that stand on its paper.

## The documents

| Kind | Labeled set | The next day | What is special |
| --- | --- | --- | --- |
| PDF | 20 | 10 | Clean text, one supplier form |
| E-mail | 20 | 10 | Clean text, whole sentences |
| Scan | 20 | 10 | The same form as the PDF, on paper. Our warehouse has written the order number on it by hand |

The labeled set is the part that somebody has compared with the paper: 60 documents with six values each, 360 values. The other 30 documents are the mail of the next day.

**The scanner makes two kinds of mistakes.** In print it writes a letter in the place of a digit: `18/l2/2026`. A reader sees this at once. In our own handwriting it takes one digit for another one: the paper of `scan-17` says `PO-8077`, and the scan says `PO-8017`. Nothing in the document shows it.

**We chose how often the scanner misses,** and the program made the mistakes by chance. So a wrong order number of a scan is a fault of the scanner, and not of the model. For the accounting it is the same: a wrong number.

## How it works

1. **The model gives a confidence for each value.** The prompt says what 0.95, 0.70 and less mean. This is still only a word of the model about its own work.
2. **The labeled set checks this word.** `accuracy.py` counts the right values in 18 cells: three kinds of documents and six fields.
3. **Each cell gets its own limit.** `safe_limit` goes down from the top, band by band: first 0.95 and more, then 0.70 to 0.94. A band must prove itself: at least ten checked values, and 98 percent of all values from there on are right. Below 0.70 nothing is safe. When the highest values are already wrong too often, the cell has no limit, and a person checks all of its values.
4. **Every new value takes one of two ways.** It is automatic, or it goes to a person, with a reason: a retry lost the value, the cell has no limit, the confidence is below the limit, or the document contradicts itself. The queue of the person has the same order, because the reviewers have little time.
5. **A stratified sample keeps measuring.** From the automatic values, `stratified_sample` picks some of every cell by chance. A person checks them too. When a wrong one comes up, the team looks at its cell again.

**The first reason closes a gap of lab 3.** There, a retry changed the order number `7752` to null. An order number may be null, so the loop accepted the record, and no check saw it. `route` gets all attempts of a document, and `lost_values` compares them: a value that was there before and is null now goes to a person, whatever its confidence is. The batch of this example reads every document one time, so nothing can get lost in it. The demo shows the rule on the kept attempts of lab 3.

## What the kept run shows

The kept run is in `live/s13-confidence-routing/`: one batch with 90 requests. `routing_demo` reads it:

```text
Kept live run of 2026-12-27T08:03:59Z, model claude-opus-5-6

The labeled set: 355 of 360 values are right, 98.6%

field                   pdf     email      scan
invoice_number        20/20     20/20     20/20
order_number          20/20     20/20     15/20
supplier_number       20/20     20/20     20/20
invoice_date          20/20     20/20     20/20
due_date              20/20     20/20     20/20
stated_total          20/20     20/20     20/20

What the model says about itself, in the labeled set:

confidence           values     right
0.95 to 1.00            335     98.8%
0.70 to 0.94             14    100.0%
0.00 to 0.69             11     90.9%

The limits. A person checks every value of a cell without one:

field                   pdf     email      scan
invoice_number         0.95      0.95      0.95
order_number           0.95      0.95    person
supplier_number        0.95      0.95      0.95
invoice_date           0.95      0.95      0.95
due_date               0.95      0.95      0.95
stated_total           0.95      0.95      0.95

The next day: 180 values, 154 automatic, 26 to a person
   10  no limit is safe here
    8  the confidence is below the limit
    8  the document contradicts itself

The first ones in the queue:
  scan-21   order_number     PO-3631         0.60  no limit is safe here
  scan-28   order_number     PO-8088         0.60  no limit is safe here
  scan-22   order_number     PO-8082         0.65  no limit is safe here
  scan-23   order_number     PO-8083         0.65  no limit is safe here
  scan-26   order_number     PO-8036         0.66  no limit is safe here
  scan-29   order_number     PO-8089         0.66  no limit is safe here
  scan-24   order_number     PO-8084         0.85  no limit is safe here
  scan-25   order_number     PO-8085         0.95  no limit is safe here

The sample: 17 automatic values, 1 of every cell, 0 wrong
All 154 automatic values: 0 wrong. A real team cannot know this line.

Lab 3, step 2, with the rule for a lost value:
alder-0452: order_number was 7752, and it is null after the retry.
  The loop of the lab said: accepted
  The router, even at a confidence of 1.00: a retry lost this value
```

- **98.6 percent hides one weak place.** All five wrong values of the labeled set stand in one cell: the order numbers of the scans. There, 15 of 20 are right, which is 75 percent. The other 17 cells have no wrong value.
- **A high confidence did not help there.** Four of the five wrong numbers came with 0.95. In this cell, 8 of the 12 values with 0.95 or more are right, and 6 of the 7 values with less than 0.70. The reason is the scanner: on `scan-17`, every character of `PO-8017` is clear. The model cannot see that the paper says `PO-8077`.
- **One limit for all values would look safe.** 331 of the 335 values with 0.95 or more are right. That is 98.8 percent, and our goal is 98. But on the next day this limit lets `PO-8687` of `scan-27` pass, with a confidence of 0.95, and the paper says `PO-8087`. With a limit for each cell, the order numbers of the scans have none. So a person sees every one of them.
- **On the next day, a person checks 26 of 180 values.** 20 of the 26 come from the scans. The four wrong values of the day are all among them: the order numbers of `scan-21`, `scan-26` and `scan-27`, and the invoice number of `scan-23`. There the scanner wrote `AP-2026-528#`. The model kept the `#`, and it gave a confidence of 0.10.
- **The model named the five documents that contradict themselves,** and no other one. Our program gives some suppliers a mistake of 90.00 on purpose, as in lab 3: `pdf-14` and `scan-04` have it in one line, and `pdf-18`, `email-21` and `scan-24` have it in the total. Two of them belong to the next day, so all 12 values of these two go to a person.

**What the run does not show.** It is one model, one prompt and one batch. No wrong value among 154 automatic ones is a good result and no proof: a real error rate of nearly 2 percent is still possible (with a certainty of 95 percent). And our program decides how often the scanner misses. In a real team, the scanner and the handwriting decide this, so every team needs a labeled set of its own.

## What this example does not do

- **20 values in a cell are few.** When all 20 are right, a real error rate of 14 percent is still possible. A limit can even rest on ten values, and then 26 percent are possible (both with a certainty of 95 percent). A team starts with such a set, and the sample makes it larger every week.
- **98 percent and at least ten values are our own numbers.** The exam guide names none. In a cell with 20 values, 98 percent means: not one wrong value. In a cell with 200, four may be wrong. Look at what a wrong value costs, and choose yours.
- **A confidence can change with the model or with the prompt.** After a change, the limits are old. Read the labeled set again, and calculate them new.
- **A program wrote the documents,** in two forms. A real mailbox has more forms, and a new one has no limit until somebody has checked it. The router sends it to a person.
- **The program plays the person here:** it knows every paper. So the demo can also print how many automatic values are wrong. A real team never sees this number.

## Make the live run yourself

You do not need to: the kept run is in `live/s13-confidence-routing/`. If you want to, you need an API key from the Claude Console and the package of the live runs. A live run is billed to that key: our run cost 0.82 US dollars, and `live/README.md` says what every run of the course cost. Set the key for your terminal only, as `live/README.md` says. Then:

```text
python -m pip install -e ".[live]"
python -m eshopclaude.s13_reliability.live_run plan
python -m eshopclaude.s13_reliability.live_run
```

`plan` needs no key and sends nothing: it says what the batch will cost. The run shows the same lines, and it asks before it sends. Most batches end within an hour, and the limit is 24 hours. You can stop the waiting with Ctrl+C: the same command goes on with the same batch.

A new run writes over the kept files: use `git diff` to compare, and `git checkout live/` to get the kept run back. Some tests of the kept run can then fail on your computer, because they check what our run showed.

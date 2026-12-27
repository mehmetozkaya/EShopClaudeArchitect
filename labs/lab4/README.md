# Lab 4: a multi-agent research pipeline

This lab is the fourth preparation exercise of the exam guide (version 1.2), built on the catalog research of the EShopClaude shop: a coordinator with two subagents, two calls in one response, findings with their sources, a source that does not answer, and two sources with different numbers. It practises task statements 1.2, 1.3, 2.2, 5.3 and 5.6.

You can do the lab in two ways:

- **Read it.** Each step file names its recorded output. The outputs are kept live runs: what a real model did, as it came. You need no API key.
- **Build it.** Write the code of each step yourself, on a branch of your own, and let the tests check your code. The part "Build it yourself" says how. With an API key you can make the live runs yourself.

## The steps

All five steps ask the same question: what does one docking station cost at three suppliers, and how many days after the order does it arrive?

| Step | File | What you build | Recorded output |
| --- | --- | --- | --- |
| 1 | `step1_two_subagents.md` | A coordinator that may start two subagents, and only these | `recorded/step1_two_subagents.txt` |
| 2 | `step2_one_response.md` | The measurement: both subagents in one response, and one after the other | `recorded/step2_one_after_the_other.txt` |
| 3 | `step3_findings.md` | Findings as data, a gate for a claim without its source, and a third subagent that writes the report | `recorded/step3_findings_as_data.txt` |
| 4 | `step4_silent_source.md` | A time limit, a structured error, and a report that names its gap | `recorded/step4_silent_source.txt` |
| 5 | `step5_two_numbers.md` | A check that both numbers stand in the report, in the right part | `recorded/step5_two_numbers.txt` |

Every kept live run has a second file with the same name and the ending `.json`: every message with its second, and what the gate of step 3 saw.

## Set-up

Set up the repository once, as the README in the root says. Then:

```text
git checkout lab4-research
python -m pip install -e ".[dev]"
python -m pytest tests/lab4_research_pipeline -q
python -m eshopclaude.lab4_research_pipeline.follow
```

None of these commands needs an API key. The last one reads the kept runs, and it prints what code finds in them.

## The sources

The suppliers, the publishers and their pages are invented for this course. The documents come from Section 4, and the web pages from Section 13.

| Source | Who reads it | What it says |
| --- | --- | --- |
| `alder_offer.md` | `document-analyst` | Alder Peripherals: 41.00 USD, 21 days (October) |
| `harbor_dock_terms.md` | `document-analyst` | Harbor Dock: 46.00 USD, 10 days |
| `lotus_port_price_list.md` | `document-analyst` | Lotus Port: 33.50 USD, 45 days. **In step 4 it does not answer** |
| `alder_new_warehouse.md` | `web-searcher` | News of Alder Peripherals: 14 days since December |
| `shenzhen_transit_times.md` | `web-searcher` | A freight company measured 45 days for Lotus Port |
| `docking_station_delivery_survey.md` | `web-searcher` | A survey: shops waited 17 days on average for Harbor Dock. **Only in step 5:** before it, this page is not published yet |

## Build it yourself

Work on a branch of your own, made from `main`. Our code stays on `main`, so you can compare at any time:

```text
git switch main
git switch -c my-lab4
```

For each step, take our code out, run the test, and see it fail. Then write your own version until the test passes. Read the step file and the test file before you write: the test is the list of what your code must do. The tests check what the code does, and not its words. Where a test needs an exact name, the step file gives it.

In each step you take out the code of one function. Keep its first lines and its docstring, and write `raise NotImplementedError` under them.

| Step | Take this out, in `src/eshopclaude/` | Then run | Before, and after |
| --- | --- | --- | --- |
| 1 | `lab4_research_pipeline/coordinator.py`: the code of `build_options` | `python -m pytest tests/lab4_research_pipeline/test_step1_agents.py -q` | 24 failed, then 28 passed |
| 2 | `lab4_research_pipeline/follow.py`: the code of `times` | `python -m pytest tests/lab4_research_pipeline/test_step2_time.py -q` | 6 failed, then 9 passed |
| 3 | `lab4_research_pipeline/report_format.py`: the code of `problems` | `python -m pytest tests/lab4_research_pipeline/test_step3_findings.py -q` | 38 failed, then 50 passed |
| 4 | `lab4_research_pipeline/sources.py`: the code of `read_source` | `python -m pytest tests/lab4_research_pipeline/test_step4_timeout.py -q` | 10 failed, then 23 passed |
| 5 | `lab4_research_pipeline/follow.py`: the code of `wrong_places` | `python -m pytest tests/lab4_research_pipeline/test_step5_two_numbers.py -q` | 11 failed, then 14 passed |

After a step, compare your version with ours, for example `git diff main -- src/eshopclaude/lab4_research_pipeline/sources.py`. When you are done, keep your work with `git commit -am "My lab 4"`, and go back with `git switch main`.

## How to read a kept run

- The first lines name the date, the model, the command, and what we did to the sources before the run.
- Each line starts with its second. `Coordinator` and `Subagent` say who speaks.
- `starts the subagent ... with this prompt:` is all that the subagent gets from the coordinator.
- `the report of the subagent ...:` is what the coordinator reads. Claude Code puts a frame around the words of the subagent. It says that this is the output of a subagent, and no message of the user.
- `The gate sent this back to ...:` comes after the messages, when it happened. It shows the report that the coordinator never got, and its problems.
- `Checked by code:` stands at the end. Our code counts there, and not the model.

## What the kept runs show, as they came

One model made each run one time. So the runs show what can happen, and not how often.

**Steps 1 and 2. In one response, the user waits less.** First step 1, then step 2:

```text
  document-analyst     0.0 s to   12.5 s
  web-searcher         3.9 s to   25.6 s
  started in one response: yes
  both reports are there after 25.6 s
  the two working times together: 34.3 s
```

```text
  document-analyst     0.0 s to   15.7 s
  web-searcher        21.5 s to   53.2 s
  started in one response: no
  both reports are there after 53.2 s
  the two working times together: 47.4 s
```

- **Starting both together saved about 9 seconds in step 1.** The subagents worked 34.3 seconds, and both reports were there after 25.6.
- **Step 2 needed about 28 seconds more, and not all of them come from the order.** About 9 are the seconds that step 1 saved. About 6 went by between the two subagents, while the coordinator wrote the second prompt. In the other 13 the subagents only worked longer: `web-searcher` made 37 tool calls, and 29 in step 1.
- **The slower order has one advantage.** In step 2 the prompt of `web-searcher` names the products `AP-Dock 8`, `HD-11 Pro` and `LP-D10`, because the coordinator knew them from the first report. Here this brought no new page: both runs read the same two. But when the second task needs the first answer, the wait is right.
- **After these two runs we added one rule for the reports of steps 3 to 5.** In step 1 `document-analyst` wrote that two suppliers state no price for one unit, because they ask for a minimum order. A report that holds only data could lose both prices this way. So the rule says: a condition does not hide a value.

**Step 3. Every claim arrived with its source, and one thing got lost.**

```text
  claims that the prompt of report-writer lacks: 0
  claims that the final report lacks: 0
  claims in the wrong part of the report: 0
```

- **It is the same in steps 4 and 5, and the gate sent no report back.** To see the gate at work, read `test_step3_findings.py`: it gets wrong reports there.
- **The conditions arrived, too.** The report names the minimum orders of 200 and 500 units, and it says that the 45 days of Lotus Port end at a port. All of this stands in the field `basis`.
- **Our fixed format lost the empty search.** In steps 1 and 2 `web-searcher` wrote in its own words that it had found nothing on Harbor Dock. In step 3 it found nothing again, and its report does not say so: our own rule says that an empty search is no failure, and the format has no other list for it. The coordinator saw this and wrote a note for `report-writer`, and in step 4, too. In step 5 it wrote none. `web-searcher` had written "the page prints no price" into `basis`, and the final report leaves these words out. So the reader does not learn that no web page printed a price.
- **We left the format as it was,** because the kept runs show what this code did. In your own system, add a third list beside `claims` and `failures`: what a subagent looked for, and did not find.
- **One entry in `failures`, though every source answered.** The offer of Alder Peripherals prints no price for the AP-Dock 12. Our rules ask only for the sources that did not answer. But the coordinator had asked for missing values, too, in its own prompt.

**Step 4. The report names its gap, and a second value got weaker.**

```text
  sources that did not answer: 1
    lotus_port_price_list.md
```

- **The subagent tried a second time, and then it stopped,** as the second error said. Its entry in `failures` names the timeout, the two tries, what the list of the documents still says, and three ways to go on.
- **The coordinator started nobody again.** It went on with the gap. Under GAPS the reader finds the missing price, the reason and the next step.
- **The delivery time of Lotus Port moved to another part.** In step 3 the 45 days stood under WELL ESTABLISHED, with two publishers. Without the price list they stand under ONE SOURCE ONLY. So a silent source also touches a value that is still there.

**Step 5. Both numbers stand in the report, and nobody chose.**

```text
      CONTESTED
      Harbor Dock, delivery time: 10 days or 17 days
```

- **The report says what each number is:** a lead time in the terms of the supplier, and the average of 23 answers, from 9 to 31 days. So the catalog team can decide.
- **Before the survey, the 10 days stood under ONE SOURCE ONLY.** This part does not say that a number is right. It says that nobody else has checked it.

**The time and the price.** In step 3 the research took 17 of the 61 seconds. After it, the coordinator wrote every claim into the prompt of `report-writer`, and at the end it wrote the whole report once more. It needed 26 seconds for this. In your own system, your program can build this prompt from the reports, and it can take the text of `report-writer` as the result. The five runs cost 1.46 US dollars together: 0.22, 0.26, 0.36, 0.30 and 0.32. This is the estimate of the Agent SDK.

## Make the live runs yourself

You do not need to: the kept runs are here. If you want to, you need an API key from the Claude Console. A live run is billed to that key: our five runs cost 1.46 US dollars together. Set the key for your terminal only, as `live/README.md` says. Then:

```text
python -m eshopclaude.lab4_research_pipeline.live_run plan
python -m eshopclaude.lab4_research_pipeline.live_run step1
python -m eshopclaude.lab4_research_pipeline.live_run step2
python -m eshopclaude.lab4_research_pipeline.live_run step3
python -m eshopclaude.lab4_research_pipeline.live_run step4
python -m eshopclaude.lab4_research_pipeline.live_run step5
```

`plan` needs no key and sends nothing. Each step is one run, and it stops when it has spent 0.60 US dollars. This is the option `max_budget_usd` of the Agent SDK. It counts the subagents too, and the last answer can go a little over it.

A new run writes over the kept files: use `git diff` to compare, and `git checkout labs/` to get the kept runs back. Some tests of the kept runs can then fail on your computer, because they check what our runs showed.

## What this lab does not do

- **One run is no measurement.** The seconds of step 2 come from two runs. A model writes more in one run and less in the next one.
- **The gate compares a claim with its source, and it does not understand it.** It compares the excerpt, the number, the date, the publisher and the address. It does not check `basis`, the words on what the source says about itself. And it cannot see that a right sentence stands under the wrong topic, or that a subagent has overlooked a page.
- **The gate gives up after two returns.** Then the report goes to the coordinator with its problem, and the checks at the end show it. In your own system, decide what is better there: a report with a mark, or no report.
- **Nothing sends the final report back.** Our code only checks it. The same kind of hook could stand behind `report-writer`.
- **The model sorts the claims into the parts of the report,** and the merge of Section 13 checks it. You can also give the result of the merge to the writer. Then the model only writes.
- **Only its prompt keeps the coordinator away from the tools of its subagents.** All of them belong to one session. The checks count the calls that it makes itself.
- **The silent source is simulated.** Our tool waits for a source that never answers. A real portal can also be slow, or answer with half of a page.
- **The dates of the documents are fixed.** Claude Code tells the model the real day of the run, and no prompt of this lab needs it: a claim carries the date of its source, and the report compares these dates.

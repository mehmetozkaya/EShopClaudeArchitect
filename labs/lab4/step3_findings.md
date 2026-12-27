# Lab 4, step 3: findings come back as data

**The exercise of the guide:** design a structured output for the subagents that keeps content and metadata apart: a claim, an excerpt, the address or the name of the source, and its date. Then verify that the subagent for the synthesis keeps the sources.

## Goal

A claim passes three places: the report of its subagent, the prompt of `report-writer`, and the final report. Its source must arrive with it.

## What you build

The option `output_format` of the Agent SDK checks the last answer of the whole run. An `AgentDefinition` has no such field for one subagent. So the schema stands in the prompt of each subagent, and our own code checks the result. You build this check, `problems`. It reads the last message of a subagent, and it returns a list of what is wrong:

| What it finds | Example |
| --- | --- |
| No JSON object, or a part is missing | a claim without its publisher |
| A source that does not exist | `alder_letter.md` |
| A source that does not speak of this supplier | the terms of Harbor Dock, for a claim about Lotus Port |
| Another publisher or another address than the source has | "Reuters" for the news of Alder Peripherals |
| An excerpt that does not stand in the source | "21 days, guaranteed" |
| A value that is not in the excerpt | 12 beside "10 days after the order" |
| A date that the source does not print | the first of December for a page of the eighth |
| A unit that does not fit the topic | a delivery time in USD |

An empty list of claims is no problem: a search can find nothing. Your texts can have any words, but each one names its claim, and the first claim is `claims[0]`. So the subagent knows where to look. `sources.text`, `publisher_of` and `address_of` tell you what the source says.

**The gate is there already.** It is a hook on the event `SubagentStop`. When `problems` finds something, the hook answers with `"decision": "block"` and the list. Then the subagent goes on, and the coordinator has not seen the report yet. After two returns the gate lets the report pass, so that no run turns for ever.

## Reference code

- `src/eshopclaude/lab4_research_pipeline/report_format.py`: the schema, `problems` and the gate.
- `src/eshopclaude/lab4_research_pipeline/agents.py`: the rules for a report, and `report-writer`.
- `src/eshopclaude/lab4_research_pipeline/follow.py`: looks for each claim at its three places.
- `src/eshopclaude/s13_reliability/claims.py`: the claim of Section 13.

## Check, without a key

```text
python -m pytest tests/lab4_research_pipeline/test_step3_findings.py -q
```

## Recorded output

- `recorded/step3_findings_as_data.txt`

## Look at

- One claim in a report of a subagent. Then find the same claim in the prompt of `report-writer`, and in the final report.
- "problems that the gate sent back": there was none in our run. Take one claim of the kept report and change its number. Which problem does `problems` find?
- The report of `web-searcher`. It found nothing on Harbor Dock. Where can you read this, and where not?

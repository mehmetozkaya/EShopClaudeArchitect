"""The subagents of the pipeline.

document-analyst is the subagent of Section 4, unchanged. web-searcher
is new. From step 3 on, both of them report data, and report-writer
writes the report from the claims in its prompt.
"""

import json
from dataclasses import replace

from claude_agent_sdk import AgentDefinition

from eshopclaude.lab4_research_pipeline.report_format import REPORT_SCHEMA
from eshopclaude.s04_coordinators.agents import DOCUMENT_ANALYST

WEB_SEARCHER_PROMPT = """\
You search web pages for the EShopClaude catalog team.
Search first. Then read every page that fits your task.
Answer only from the pages. For every fact, name its page, its
publisher and its date.
If no page answers the task, say so in one sentence.
"""

WEB_SEARCHER = AgentDefinition(
    description=(
        "Reads web pages about suppliers: news, surveys and "
        "measurements. Use it to find what other people measured or "
        "asked, and what a supplier has published lately."
    ),
    prompt=WEB_SEARCHER_PROMPT,
    tools=["mcp__research__search_web_pages", "mcp__research__read_web_page"],
)

# from step 3 on, this stands at the end of both prompts
REPORT_RULES = f"""
Your last message is your report. It is one JSON object that follows
this schema, with no word before it and no word after it:

{json.dumps(REPORT_SCHEMA, indent=1)}

- One claim for each value that a source gives for your task. When a
  source gives no value, there is no claim for it.
- A condition does not hide a value. A price that needs a minimum
  order is a price, and a time to a port is a delivery time. Report
  the value, and name the condition in basis.
- Two sources with two values are two claims. Do not choose.
- One failure for each source that did not answer. An empty search is
  no failure. With nothing to report, a list is empty.
"""

WRITER_PROMPT = """\
You write the research report for the EShopClaude catalog team. You
have no tools. You know only the claims and failures in your prompt.

Your last message is the report, in plain text and with no other word.
It has five parts, always with these heads and in this order. A part
with no entry says: none.

WELL ESTABLISHED
  Two publishers or more give the same value.
CONTESTED
  Two publishers give different values.
CHANGED OVER TIME
  One publisher gave one value, and later another one.
ONE SOURCE ONLY
  One publisher, one value.
GAPS
  Each supplier and topic without a claim, and the reason.

An entry is one supplier and one topic. Under it stands one line for
each claim: the value with its unit, the document, the date, and what
the source says about itself. For example, for another product:

CONTESTED
Nordlicht Kabel, delivery time: 6 days or 9 days
- 6 days: nordlicht_offer.md, 2026-08-03, an offer of the supplier
- 9 days: cable_test.md, 2026-09-14, a test with 12 orders

GAPS
- Nordlicht Kabel, price per unit: nordlicht_prices.md did not answer
  in 2 tries. Next step: ask the supplier for the list.

Rules:
- Every claim of your prompt gets its line. Never drop a value, and
  never choose between two values.
- Write a price with two decimals: 2.40 USD.
- An average stays an average, and a promise stays a promise.
- Add no advice and no fact of your own.
"""

REPORT_WRITER = AgentDefinition(
    description=(
        "Writes the report for the catalog team from claims and "
        "failures. It has no tools and sees only your prompt, so put "
        "every claim and every failure into it. Use it last."
    ),
    prompt=WRITER_PROMPT,
    tools=[],  # it can look up nothing
)

# steps 1 and 2: two subagents that report in their own words
RESEARCHERS = {
    "document-analyst": DOCUMENT_ANALYST,
    "web-searcher": WEB_SEARCHER,
}
# steps 3 to 5: the same two report data, and one more writes
PIPELINE = {
    name: replace(agent, prompt=agent.prompt + REPORT_RULES)
    for name, agent in RESEARCHERS.items()
} | {"report-writer": REPORT_WRITER}

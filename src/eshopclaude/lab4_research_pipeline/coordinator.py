"""The coordinator of the pipeline, and what each step of the lab adds.

Steps 1 and 2 are the coordinator of Section 4 with other subagents.
From step 3 on, the reports are data, and one more subagent writes.
"""

from typing import Any

from claude_agent_sdk import ClaudeAgentOptions

from eshopclaude.lab4_research_pipeline.agents import PIPELINE, RESEARCHERS
from eshopclaude.lab4_research_pipeline.report_format import gate
from eshopclaude.lab4_research_pipeline.sources import lab_server
from eshopclaude.s04_coordinators.research_tools import SERVER_NAME
from eshopclaude.settings import MODEL

QUESTION = (
    "What does one USB-C docking station with 8 ports or more cost at "
    "Alder Peripherals, Harbor Dock and Lotus Port, and how many days "
    "after the order does it arrive?"
)

TEAM = """\
You are the research coordinator of the EShopClaude catalog team.
You answer one research question with the help of your subagents.

- document-analyst reads the documents of the suppliers, and
  web-searcher reads web pages. Each question needs both, because a
  supplier says one thing and other people can measure another one.
- Each subagent gets a prompt that it can work from alone: the goal,
  the suppliers, what to find, and what is out of scope. It sees only
  this prompt, and nothing of this conversation.
- The subagents search and read. You do not call their tools.
"""
IN_ONE_RESPONSE = """\
- Start both of them in one response, so that they work at the same
  time.
"""
ONE_AFTER_THE_OTHER = """\
- Start document-analyst alone, and wait for its report. Only then
  start web-searcher, in your next response.
"""
SHORT_ANSWER = """\
- Then answer the catalog team yourself, in at most 150 words. Name
  the document behind every fact.
"""
WRITTEN_REPORT = """\
- They report data: claims and failures. This format is fixed, so ask
  for no other one.
- A failure does not end the research. Read what was tried, what is
  known without this source, and what is possible now. Then decide:
  start a subagent again with another task, or go on with the gap.
- Then start report-writer. Put every claim and every failure of both
  reports into its prompt, as JSON and word for word. Do not drop,
  merge or correct a claim. When two sources give different values,
  never choose between them: it gets both.
- Your own last message is the text of report-writer, word for word.
"""

SUBAGENT_TOOL = "Agent"  # the exam guide calls this tool "Task"
MAX_TURNS = 12
BUDGET = 0.60  # US dollars: a run stops when it has spent this


def coordinator_prompt(step: int) -> str:
    """The system prompt of the coordinator in one step of the lab."""
    start = ONE_AFTER_THE_OTHER if step == 2 else IN_ONE_RESPONSE
    end = SHORT_ANSWER if step < 3 else WRITTEN_REPORT
    return TEAM + start + end


def build_options(
    step: int, gate_log: list[dict[str, Any]] | None = None
) -> ClaudeAgentOptions:
    """The configuration of the coordinator in one step of the lab."""
    log = gate_log if gate_log is not None else []
    return ClaudeAgentOptions(
        model=MODEL,
        system_prompt=coordinator_prompt(step),
        agents=RESEARCHERS if step < 3 else PIPELINE,
        mcp_servers={SERVER_NAME: lab_server},
        tools=[SUBAGENT_TOOL],  # one built-in tool: start a subagent
        allowed_tools=[SUBAGENT_TOOL, f"mcp__{SERVER_NAME}__*"],
        disallowed_tools=["Agent(fork)"],  # no copy of the coordinator
        permission_mode="dontAsk",  # never ask: deny what is not allowed
        hooks={} if step < 3 else {"SubagentStop": [gate(log)]},
        max_turns=MAX_TURNS,
        max_budget_usd=BUDGET,
        setting_sources=[],  # no settings, no CLAUDE.md of this computer
        env={
            # wait for each subagent: its report is the result of the call
            "CLAUDE_CODE_DISABLE_BACKGROUND_TASKS": "1",
            # only the subagents of this lab, and no built-in ones
            "CLAUDE_AGENT_SDK_DISABLE_BUILTIN_AGENTS": "1",
        },
    )

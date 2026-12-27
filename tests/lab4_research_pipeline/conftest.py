"""Prepared reports and runs for the tests of lab 4. No model is called."""

import copy
import json

import pytest

from eshopclaude.lab4_research_pipeline.sources import sources
from eshopclaude.s13_reliability.claims import load_reports, missing_parts
from eshopclaude.s13_reliability.merge_demo import report as four_parts

SURVEY = "docking_station_delivery_survey.md"


@pytest.fixture(autouse=True)
def every_source_answers():
    """Each test starts with all sources, and leaves them so."""
    sources.reset()
    yield
    sources.reset()


@pytest.fixture(name="records")
def records_fixture():
    """The complete claims of Section 13, by the name of the subagent."""
    return copy.deepcopy(
        {
            name: [one for one in claims if not missing_parts(one)]
            for name, claims in load_reports().items()
        }
    )


@pytest.fixture(name="as_report")
def as_report_fixture():
    """The last message of a subagent, from claims and failures."""

    def as_report(claims, failures=()):
        return json.dumps({"claims": claims, "failures": list(failures)})

    return as_report


@pytest.fixture(name="failure")
def failure_fixture():
    return {
        "failure_type": "timeout",
        "attempted_query": "lotus_port_price_list.md, 2 times",
        "partial_results": "nothing on the price of Lotus Port",
        "alternatives": "ask Lotus Port for the list",
    }


@pytest.fixture(name="written")
def written_fixture():
    """A right report: the four parts of Section 13, and the gaps."""

    def written(claims, gaps="none"):
        return f"{four_parts(claims)}\n\nGAPS\n{gaps}\n"

    return written


@pytest.fixture(name="prepared_run")
def prepared_run_fixture():
    """A run as plain data, as the script of the live runs keeps it.

    calls: for each subagent its kind, its prompt, the id of the
    response that started it, its start, its end and its report.
    """

    def prepared_run(step, calls, final="", gate_log=(), extra=()):
        messages = []
        for number, (kind, prompt, response, start, end, text) in enumerate(
            calls
        ):
            call = {
                "type": "ToolUseBlock", "id": f"call-{number}",
                "name": "Agent",
                "input": {"subagent_type": kind, "prompt": prompt},
            }
            result = {
                "type": "ToolResultBlock", "tool_use_id": f"call-{number}",
                "content": [{"type": "text", "text": f"A frame.\n{text}"}],
                "is_error": None,
            }
            messages += [
                {
                    "at": start, "type": "AssistantMessage",
                    "content": [call], "parent_tool_use_id": None,
                    "message_id": response,
                },
                {
                    "at": end, "type": "UserMessage", "content": [result],
                    "parent_tool_use_id": None,
                    "tool_use_result": {
                        "status": "completed",
                        "content": [{"type": "text", "text": text}],
                    },
                },
            ]
        messages = sorted([*messages, *extra], key=lambda one: one["at"])
        end = {"at": 99.0, "type": "ResultMessage", "result": final}
        return {
            "step": step, "gate_log": list(gate_log),
            "messages": [*messages, end],
        }

    return prepared_run

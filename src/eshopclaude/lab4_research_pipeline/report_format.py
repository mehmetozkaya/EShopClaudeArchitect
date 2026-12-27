"""The report of a subagent as data, and the gate that checks it.

An AgentDefinition has no field for an output schema. So the schema
stands in the prompt of the subagent, and a SubagentStop hook checks
the last message. A report with a problem goes back to the subagent
that wrote it, before the coordinator sees it.
"""

import json
import re
from typing import Any

from claude_agent_sdk import HookMatcher
from jsonschema import Draft202012Validator

from eshopclaude.lab4_research_pipeline.sources import (
    address_of,
    publisher_of,
    sources,
)

SUPPLIERS = ("Alder Peripherals", "Harbor Dock", "Lotus Port")
TOPICS = {"delivery time": "days", "price per unit": "USD"}
RESEARCHERS = ("document-analyst", "web-searcher")
MAX_BACK = 2  # so often a report goes back to its subagent


def _fields(**properties: Any) -> dict[str, Any]:
    """An object in which every field is required."""
    return {
        "type": "object",
        "properties": properties,
        "required": list(properties),
        "additionalProperties": False,
    }


def _text(description: str) -> dict[str, Any]:
    """A text that is not empty."""
    return {"type": "string", "minLength": 1, "description": description}


SOURCE = _fields(
    document=_text("the file name of the source"),
    address=_text("the address that the tool gave you"),
    publisher=_text(
        "the full name of the company as the source prints it, without "
        "its city"
    ),
    date=_text(
        "YYYY-MM-DD, as the source prints it: the day when the data was "
        "collected, and when the source does not say it, the day of the "
        "publication"
    ),
    basis=_text(
        "what the source says about itself and its number, in a few words: "
        "an offer with a minimum order, a measurement to a port, a survey "
        "with its number of answers"
    ),
)
CLAIM = _fields(
    supplier={"enum": list(SUPPLIERS)},
    topic={
        "enum": list(TOPICS),
        "description": "delivery time: the days that the source prints, to "
        "a shop or to a port. price per unit: the price that the source "
        "prints for one unit, also when it asks for a minimum order",
    },
    value={
        "type": "number",
        "description": "the number that the source prints: a price before "
        "any discount, the average of a survey",
    },
    unit={"enum": list(TOPICS.values())},
    excerpt=_text("the sentence or the table row, copied word for word"),
    source=SOURCE,
)
FAILURE = _fields(
    failure_type=_text("what kind of failure it was, for example a timeout"),
    attempted_query=_text("what you asked for, and how many times"),
    partial_results=_text("what you know without this source, or: nothing"),
    alternatives=_text("what somebody could try next"),
)
REPORT_SCHEMA = _fields(
    claims={"type": "array", "items": CLAIM},
    failures={"type": "array", "items": FAILURE},
)
REPORT_SHAPE = Draft202012Validator(REPORT_SCHEMA)
CLAIM_SHAPE = Draft202012Validator(CLAIM)


def json_objects(text: str) -> list[dict[str, Any]]:
    """Every JSON object in a text, with other words around it or not."""
    found, place = [], text.find("{")
    while place >= 0:
        try:
            data, place = json.JSONDecoder().raw_decode(text, place)
            found.append(data)
        except ValueError:
            place += 1
        place = text.find("{", place)
    return found


def words(text: str) -> str:
    """Only the words and numbers: no line break and no table line."""
    found = re.findall(r"\d+\.\d+|\w+", text.lower())
    return f" {' '.join(found)} "


def claim_problems(claim: dict[str, Any]) -> list[str]:
    """What is wrong with one claim, compared with its source."""
    source, name = claim["source"], claim["source"]["document"]
    text = sources.text(name)
    if text is None:
        return [f"there is no source with the name {name}"]
    numbers = re.findall(r"\d+(?:\.\d+)?", claim["excerpt"])
    unit = TOPICS[claim["topic"]]
    checks = {
        f"the excerpt does not stand in {name}": (
            words(claim["excerpt"]) in words(text)
        ),
        f"the excerpt does not hold the value {claim['value']}": (
            claim["value"] in map(float, numbers)
        ),
        f"a {claim['topic']} is in {unit}": claim["unit"] == unit,
        f"{name} does not speak of {claim['supplier']}": (
            claim["supplier"] in text
        ),
        f"the date does not stand in {name}": source["date"] in text,
        f"the publisher of {name} is {publisher_of(name)}": (
            source["publisher"] == publisher_of(name)
        ),
        f"the address of {name} is {address_of(name)}": (
            source["address"] == address_of(name)
        ),
    }
    return [problem for problem, right in checks.items() if not right]


def problems(message: str) -> list[str]:
    """What is wrong with a report. An empty list: it may go."""
    objects = json_objects(message)
    if len(objects) != 1:
        return ["the message is not one JSON object"]
    report = objects[0]
    found = [
        f"{error.json_path[2:] or 'the report'}: {error.message}"
        for error in REPORT_SHAPE.iter_errors(report)
    ]
    claims = report.get("claims")
    for number, claim in enumerate(claims if isinstance(claims, list) else []):
        if CLAIM_SHAPE.is_valid(claim):
            wrong = claim_problems(claim)
            found += [f"claims[{number}]: {text}" for text in wrong]
    return found


def gate(log: list[dict[str, Any]]) -> HookMatcher:
    """The hook at the end of each researcher. It keeps what it saw."""
    sent_back: dict[str, int] = {}

    async def check_report(
        input_data: dict[str, Any], tool_use_id: str | None, context: Any
    ) -> dict[str, Any]:
        agent = input_data["agent_id"]
        message = input_data.get("last_assistant_message") or ""
        found = problems(message)
        back = bool(found) and sent_back.get(agent, 0) < MAX_BACK
        log.append(
            {
                "subagent": input_data["agent_type"],
                "problems": found,
                "sent_back": back,
                # the SDK does not hand over a report that goes back
                "message": message if back else None,
            }
        )
        if not back:
            return {}
        sent_back[agent] = sent_back.get(agent, 0) + 1
        listed = "\n".join(f"- {one}" for one in found)
        return {
            "decision": "block",
            "reason": "Your report has a problem:\n" + listed + "\nLook at "
            "the source again. Then send the whole report again, as one "
            "JSON object. Leave out a claim that you cannot repair.",
        }

    return HookMatcher(matcher="|".join(RESEARCHERS), hooks=[check_report])

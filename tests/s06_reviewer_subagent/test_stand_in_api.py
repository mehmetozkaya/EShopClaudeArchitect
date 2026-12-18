"""The stand-in for the Messages API: what it answers and what it keeps."""

import json
import urllib.request
from typing import Any, Iterator

import pytest

from eshopclaude.s06_reviewer_subagent.stand_in_api import (
    MAIN,
    OTHER,
    StandIn,
    last_text,
    tool_call,
)

MARKER = "You are the helper of this test."
AGENT_TOOL = {"name": "Agent"}
START = tool_call("Agent", subagent_type="helper", prompt="Go.")
RUN_IT = tool_call("Bash", command="git log")


@pytest.fixture()
def stand_in() -> Iterator[StandIn]:
    server = StandIn(
        scripts={MAIN: [START, last_text("end")], "helper": [RUN_IT]},
        markers={"helper": MARKER},
    )
    server.start()
    yield server
    server.stop()


def post(stand_in: StandIn, path: str, body: dict[str, Any]) -> bytes:
    """Send one request as Claude Code would, with no proxy between."""
    request = urllib.request.Request(
        stand_in.base_url + path,
        data=json.dumps(body).encode("utf-8"),
        headers={"content-type": "application/json"},
    )
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    with opener.open(request, timeout=10) as response:
        return response.read()


def test_main_agent_gets_the_steps_of_its_script_in_order(
    stand_in: StandIn,
) -> None:
    body = {"tools": [AGENT_TOOL], "messages": [{"role": "user"}]}
    first = json.loads(post(stand_in, "/v1/messages?beta=true", body))
    assert first["stop_reason"] == "tool_use"
    assert first["content"][0]["name"] == "Agent"
    assert first["content"][0]["input"]["subagent_type"] == "helper"
    body["messages"] += [{"role": "assistant"}, {"role": "user"}]
    second = json.loads(post(stand_in, "/v1/messages", body))
    assert second["stop_reason"] == "end_turn"
    assert second["content"][0] == {"type": "text", "text": "end"}


def test_subagent_is_known_by_a_line_of_its_system_prompt(
    stand_in: StandIn,
) -> None:
    body = {
        "system": [{"type": "text", "text": f"Intro.\n{MARKER}\nMore."}],
        "tools": [{"name": "Read"}, {"name": "Bash"}],
        "messages": [{"role": "user"}],
    }
    answer = json.loads(post(stand_in, "/v1/messages", body))
    assert answer["content"][0]["input"] == {"command": "git log"}
    kept = stand_in.requests[-1]
    assert kept["who"] == "helper"
    assert kept["tools"] == ["Read", "Bash"]
    assert kept["step"] == RUN_IT


def test_a_script_repeats_its_last_step(stand_in: StandIn) -> None:
    turns = [{"role": "user"}, {"role": "assistant"}] * 5
    body = {"system": MARKER, "messages": turns}
    answer = json.loads(post(stand_in, "/v1/messages", body))
    assert answer["content"][0]["name"] == "Bash"


def test_a_request_of_nobody_gets_a_short_text(stand_in: StandIn) -> None:
    answer = json.loads(post(stand_in, "/v1/messages", {"messages": []}))
    assert answer["content"][0]["text"] == "ok"
    assert stand_in.requests[-1]["who"] == OTHER


def test_a_streamed_answer_holds_the_same_tool_call(
    stand_in: StandIn,
) -> None:
    body = {"system": MARKER, "stream": True, "messages": []}
    text = post(stand_in, "/v1/messages", body).decode("utf-8")
    events = [
        json.loads(line[len("data: "):])
        for line in text.splitlines()
        if line.startswith("data: ")
    ]
    assert [event["type"] for event in events] == [
        "message_start",
        "content_block_start",
        "content_block_delta",
        "content_block_stop",
        "message_delta",
        "message_stop",
    ]
    assert events[1]["content_block"]["name"] == "Bash"
    delta = events[2]["delta"]
    assert json.loads(delta["partial_json"]) == {"command": "git log"}
    assert events[4]["delta"]["stop_reason"] == "tool_use"


def test_no_request_is_kept_for_a_token_count(stand_in: StandIn) -> None:
    answer = post(stand_in, "/v1/messages/count_tokens", {"messages": []})
    assert json.loads(answer) == {"input_tokens": 1}
    assert stand_in.requests == []

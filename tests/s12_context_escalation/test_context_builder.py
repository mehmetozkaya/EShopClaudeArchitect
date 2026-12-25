"""Tests of the context of one request."""

import json

from eshopclaude.s12_context_escalation.context_builder import (
    AT_MOST,
    LATEST_HEAD,
    ROUND,
    SUMMARY_HEAD,
    as_lines,
    build_request,
    prompt,
    split_history,
    summary_request,
)
from eshopclaude.s12_context_escalation.long_case import QUESTION, replay

SUMMARY = "The customer got two refunds."


def request(with_facts=True):
    case = replay()
    _, latest = split_history(case.messages)
    facts = case.facts if with_facts else None
    return build_request(facts, SUMMARY, latest, QUESTION)


def test_the_window_never_starts_with_a_tool_result():
    messages = replay().messages
    cut = messages[-AT_MOST]
    assert cut["content"][0]["type"] == "tool_result"
    older, latest = split_history(messages)
    assert (len(older), len(latest)) == (36, 4)
    assert older + latest == messages
    assert latest[0] == {"role": "user", "content": "Do you wrap presents too?"}


def test_every_window_starts_with_the_customer_or_is_empty():
    messages = replay().messages
    for size in range(len(messages) + 3):
        older, latest = split_history(messages, size)
        assert older + latest == messages
        assert len(latest) <= size
        if latest:
            assert latest[0]["role"] == "user"
            assert isinstance(latest[0]["content"], str)


def test_a_window_larger_than_the_conversation_keeps_every_message():
    messages = replay().messages
    assert split_history(messages, len(messages) + 2) == ([], messages)


def test_the_facts_come_first_then_the_summary_then_the_messages():
    context, first = request()["messages"][0]["content"]
    places = [
        context["text"].index(part)
        for part in ("# Case facts", SUMMARY_HEAD, SUMMARY, LATEST_HEAD)
    ]
    assert places == sorted(places) and places[0] == 0
    assert first["text"] == "Do you wrap presents too?"


def test_every_fact_is_in_the_prompt_although_the_summary_lost_it():
    text = json.dumps(request(), ensure_ascii=False)
    for value in (
        "5011", "22 November 2026", "69.90", "34.95", "14 December 2026",
        "5012", "28 November 2026", "249.00", "30.00", "15 December 2026",
        "5013", "6 December 2026", "179.99", "19 December 2026",
    ):
        assert value in text
        assert value not in SUMMARY


def test_without_the_facts_only_the_block_is_gone():
    full, short = request(), request(with_facts=False)
    block = replay().facts.to_text() + "\n\n"
    context = full["messages"][0]["content"][0]
    assert context["text"].startswith(block)
    context["text"] = context["text"][len(block):]
    assert full == short


def test_the_roles_take_turns_and_the_question_comes_last():
    messages = request()["messages"]
    roles = [message["role"] for message in messages]
    assert roles == ["user", "assistant", "user", "assistant", "user"]
    assert messages[-1]["content"] == QUESTION


def test_a_conversation_without_a_window_still_has_its_question():
    built = build_request(replay().facts, SUMMARY, [], QUESTION)
    assert [one["role"] for one in built["messages"]] == ["user"]
    assert built["messages"][0]["content"][1]["text"] == QUESTION


def test_the_summary_request_holds_the_summary_so_far_and_the_messages():
    older, _ = split_history(replay().messages)
    first = summary_request("", older[:ROUND])["messages"][0]["content"]
    assert "none yet" in first and "Customer: Hi, I am Sofia" in first
    second = summary_request(SUMMARY, older[ROUND:])["messages"][0]["content"]
    assert SUMMARY in second and "none yet" not in second
    assert "Hi, I am Sofia" not in second


def test_messages_as_lines_name_who_speaks():
    lines = as_lines(replay().messages[:5]).splitlines()
    assert [line.split(":")[0] for line in lines] == [
        "Customer", "Tool call", "Tool result", "Tool call", "Tool result",
    ]
    assert '"unitPrice": 34.95' in lines[4]


def test_the_prompts_say_what_the_runs_rely_on():
    support, summary = prompt("support"), prompt("summary")
    assert "Never guess" in support and "say which one is missing" in support
    assert "at most 80 words" in summary
    # no exact value of the case stands in a prompt or in the question
    for value in ("5011", "34.95", "69.90", "19 December", "14 December"):
        assert value not in support + summary + QUESTION

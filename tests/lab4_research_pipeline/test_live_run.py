"""The script of the live runs, with a stand-in for the Agent SDK.

The stand-in sends prepared messages of the SDK, so no model is called.
"""

import json

import pytest
from claude_agent_sdk import (
    AssistantMessage,
    ResultMessage,
    SystemMessage,
    TaskStartedMessage,
    TextBlock,
    ToolResultBlock,
    ToolUseBlock,
    UserMessage,
)

from eshopclaude.lab4_research_pipeline import follow, live_run
from eshopclaude.lab4_research_pipeline.coordinator import BUDGET, QUESTION
from eshopclaude.lab4_research_pipeline.live_run import (
    PRICE_LIST,
    STEPS,
    SURVEY,
    main,
)
from eshopclaude.lab4_research_pipeline.sources import sources

MODEL = "claude-test"


def call(number, kind, response, prompt="Find it."):
    block = ToolUseBlock(
        id=f"call-{number}", name="Agent",
        input={"subagent_type": kind, "prompt": prompt},
    )
    return AssistantMessage(
        content=[block], model=MODEL, message_id=response
    )


def report(number, text):
    content = [{"type": "text", "text": text}]
    block = ToolResultBlock(tool_use_id=f"call-{number}", content=content)
    return UserMessage(
        content=[block],
        tool_use_result={"status": "completed", "content": content},
    )


def result(text="The end.", subtype="success"):
    return ResultMessage(
        subtype=subtype, duration_ms=1, duration_api_ms=1, is_error=False,
        num_turns=3, session_id="s", stop_reason="end_turn",
        total_cost_usd=0.12, result=text,
    )


class StandIn:
    """Plays query(): it sends its messages, and it can break off."""

    def __init__(self):
        init = {"model": MODEL, "claude_code_version": "9.9", "cwd": "/x/y"}
        self.messages = [
            SystemMessage(subtype="init", data=init),
            call(0, "document-analyst", "m1"),
            TaskStartedMessage(
                subtype="task_started", data={}, task_id="t",
                description="an event", uuid="u", session_id="s",
            ),
            call(1, "web-searcher", "m1"),
            report(1, "14 days"),
            report(0, "21 days"),
            AssistantMessage(
                content=[TextBlock(text="An answer")], model=MODEL
            ),
            result(),
        ]
        self.error = None
        self.last_message = "Alder needs 21 days."
        self.asked = []
        self.worlds = []

    async def query(self, *, prompt, options):
        self.asked.append((prompt, options))
        self.worlds.append((set(sources.unpublished), set(sources.silent)))
        for matcher in (options.hooks or {}).get("SubagentStop", []):
            stop = {
                "agent_id": "a", "agent_type": "document-analyst",
                "last_assistant_message": self.last_message,
            }
            await matcher.hooks[0](stop, None, None)
        for one in self.messages:
            yield one
        if self.error:
            raise RuntimeError(self.error)


@pytest.fixture(name="stand_in")
def stand_in_fixture(monkeypatch, tmp_path):
    one = StandIn()
    monkeypatch.setattr(live_run, "query", one.query)
    monkeypatch.setattr(live_run, "RECORDED", tmp_path / "recorded")
    monkeypatch.setenv("ANTHROPIC_API_KEY", "not-a-key")
    return one


def kept(tmp_path, step):
    path = tmp_path / "recorded" / f"{STEPS[step].name}.json"
    return json.loads(path.read_text(encoding="utf-8"))


def test_the_plan_needs_no_key_and_sends_nothing(
    stand_in, monkeypatch, capsys
):
    monkeypatch.delenv("ANTHROPIC_API_KEY")
    assert main(["plan"]) == 0
    assert main([]) == 0  # no word at all is no order to pay
    text = capsys.readouterr().out
    for number in STEPS:
        assert f"step{number}: " in text
    assert f"{BUDGET:.2f} US dollars" in text
    assert stand_in.asked == []


def test_a_step_needs_a_key(stand_in, monkeypatch, capsys):
    monkeypatch.delenv("ANTHROPIC_API_KEY")
    assert main(["step1"]) == 1
    assert "ANTHROPIC_API_KEY is not set" in capsys.readouterr().out
    assert stand_in.asked == []


@pytest.mark.parametrize("word", ["step6", "all", "1"])
def test_another_word_starts_nothing(stand_in, capsys, word):
    assert main([word]) == 1
    assert "No such step" in capsys.readouterr().out
    assert stand_in.asked == []


def test_a_run_says_its_limit_and_is_kept(stand_in, tmp_path, capsys):
    assert main(["step1"]) == 0
    text = capsys.readouterr().out
    assert text.startswith("This run is billed to your key. It stops at")
    run = kept(tmp_path, 1)
    assert (run["kind"], run["lab"], run["step"]) == ("live run", 4, 1)
    assert run["command"].endswith("live_run step1")
    assert run["model"] == MODEL and run["claude_code"] == "9.9"
    assert run["question"] == QUESTION == stand_in.asked[0][0]
    assert run["options"]["max_budget_usd"] == BUDGET
    assert run["raised"] is None
    # the cost table of live/README.md reads the last message
    assert run["messages"][-1]["total_cost_usd"] == 0.12


def test_every_message_has_its_second(stand_in, tmp_path):
    main(["step1"])
    seconds = [one["at"] for one in kept(tmp_path, 1)["messages"]]
    assert len(seconds) == len(stand_in.messages)
    assert seconds == sorted(seconds)


def test_the_text_shows_the_prompts_the_reports_and_the_time(
    stand_in, tmp_path
):
    main(["step2"])
    path = tmp_path / "recorded" / f"{STEPS[2].name}.txt"
    text = path.read_text(encoding="utf-8")
    assert "starts the subagent web-searcher, with this prompt:" in text
    assert "      Find it." in text
    assert "the report of the subagent document-analyst:" in text
    assert "Checked by code:\n  document-analyst" in text
    assert "started in one response: yes" in text
    assert "an event" not in text  # it stands in the JSON file only
    assert kept(tmp_path, 2)["gate_log"] == []


def test_what_the_gate_saw_is_kept(stand_in, tmp_path):
    main(["step3"])
    entry, = kept(tmp_path, 3)["gate_log"]
    assert entry["sent_back"] is True and entry["problems"]
    path = tmp_path / "recorded" / f"{STEPS[3].name}.txt"
    text = path.read_text(encoding="utf-8")
    assert "The gate sent this back to document-analyst:\n" in text
    assert "      Alder needs 21 days.\n  Problem: " in text


@pytest.mark.parametrize(
    "text", ['{"claims": [], "failures": 1}', '{"claims": 2}', "[1]", "{"]
)
def test_a_report_of_a_strange_form_does_not_lose_the_run(
    stand_in, tmp_path, text
):
    stand_in.messages[4] = report(0, text)
    stand_in.messages[5] = report(1, '{"errorCategory": "transient"}')
    assert main(["step3"]) == 0
    assert kept(tmp_path, 3)["raised"] is None


def test_the_run_is_kept_before_it_is_checked(
    stand_in, tmp_path, monkeypatch
):
    def broken(run):
        raise KeyError("a check with a fault")

    monkeypatch.setattr(live_run, "run_lines", broken)
    with pytest.raises(KeyError):
        main(["step3"])
    assert kept(tmp_path, 3)["messages"][-1]["total_cost_usd"] == 0.12


def test_a_kept_run_holds_no_path(stand_in, tmp_path):
    main(["step1"])
    for path in (tmp_path / "recorded").iterdir():
        assert "/x/y" not in path.read_text(encoding="utf-8")


@pytest.mark.parametrize(
    ("step", "unpublished", "silent"),
    [
        (1, {SURVEY}, set()),
        (2, {SURVEY}, set()),
        (3, {SURVEY}, set()),
        (4, {SURVEY}, {PRICE_LIST}),
        (5, set(), set()),
    ],
)
def test_each_step_has_its_own_sources(stand_in, step, unpublished, silent):
    sources.silent.add("left over from another run")
    main([f"step{step}"])
    assert stand_in.worlds == [(unpublished, silent)]
    assert not sources.silent and not sources.unpublished


def test_a_run_that_breaks_off_is_kept_with_its_error(
    stand_in, tmp_path, capsys
):
    stand_in.messages = [*stand_in.messages[:4], result(None, "error_max")]
    stand_in.error = "the budget is spent"
    assert main(["step1"]) == 1
    run = kept(tmp_path, 1)
    assert run["raised"] == "the budget is spent"
    text = capsys.readouterr().out
    assert "Raised: the budget is spent" in text
    assert "The run ended with an error" in text


def test_a_run_without_any_message_is_kept_too(stand_in, tmp_path):
    stand_in.messages, stand_in.error = [], "no connection"
    for step in STEPS:
        assert main([f"step{step}"]) == 1
        assert kept(tmp_path, step)["raised"] == "no connection"


def test_the_kept_runs_can_be_followed(
    stand_in, tmp_path, monkeypatch, capsys
):
    monkeypatch.setattr(follow, "RECORDED", tmp_path / "recorded")
    assert follow.main() == 1
    assert "There is no kept run" in capsys.readouterr().out
    for step in STEPS:
        main([f"step{step}"])
    capsys.readouterr()
    assert follow.main() == 0
    text = capsys.readouterr().out
    assert "Step 1, step1_two_subagents, model claude-test" in text
    assert "claims with their source: 0" in text
    assert "gaps, with no claim at all: 6" in text

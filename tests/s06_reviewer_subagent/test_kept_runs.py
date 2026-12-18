"""The four kept scripted runs: what must hold in each of them.

The runs are made with the real Claude Code and a script as the model:
python -m eshopclaude.s06_reviewer_subagent.scripted_run
"""

import json
import re
from types import ModuleType
from typing import Any

import pytest

from eshopclaude.s06_reviewer_subagent.scripted_run import (
    FOLDER,
    RUNS,
    run_to_text,
)
from eshopclaude.s06_reviewer_subagent.subagent_files import (
    CHANGE_READER,
    REVIEWER,
    SPECIFIER,
    tools_of,
)

NAMES = [spec["name"] for spec in RUNS]
SPECS = {spec["name"]: spec for spec in RUNS}
# A path of the computer of the run, or something that looks like a key.
PRIVATE = re.compile(
    r"(?<![A-Za-z])[A-Za-z]:\\|/Users/|/home/|AppData|sk-ant|/tmp/"
)


def kept_json(name: str) -> dict[str, Any]:
    text = (FOLDER / f"{name}.json").read_text(encoding="utf-8")
    return json.loads(text)


def kept_text(name: str) -> str:
    return (FOLDER / f"{name}.txt").read_text(encoding="utf-8")


def outcomes(name: str) -> list[str]:
    return [call["outcome"] for call in kept_json(name)["checks"]["calls"]]


def results_of_subagent(name: str) -> list[dict[str, Any]]:
    return [
        event
        for event in kept_json(name)["events"]
        if event["kind"] == "tool result" and event["who"] == "Subagent"
    ]


@pytest.mark.parametrize("name", NAMES)
def test_kept_run_text_says_what_the_json_holds(name: str) -> None:
    assert run_to_text(kept_json(name)) == kept_text(name)


@pytest.mark.parametrize("name", NAMES)
def test_kept_run_is_a_run_of_claude_code_with_todays_script(
    name: str,
) -> None:
    run = kept_json(name)
    assert run["kind"] == "scripted run"
    assert re.fullmatch(r"\d+\.\d+\.\d+.*", run["claude_code"])
    assert run["script"] == SPECS[name]["steps"]
    assert run["trusted"] == SPECS[name]["trusted"]
    assert run["raised"] is None
    assert run["result"]["subtype"] == "success"
    assert run["checks"]["subagent_found"] is True


@pytest.mark.parametrize("name", NAMES)
def test_kept_run_holds_no_path_and_no_key(name: str) -> None:
    for text in (kept_text(name), json.dumps(kept_json(name))):
        assert PRIVATE.search(text) is None


@pytest.mark.parametrize("name", NAMES)
def test_kept_run_every_request_of_the_subagent_has_the_same_tools(
    name: str,
) -> None:
    run = kept_json(name)
    agent = run["agent"]
    sent = [one["tools"] for one in run["requests"] if one["who"] == agent]
    assert len(sent) == len(run["script"])
    assert all(tools == run["checks"]["tool_definitions"] for tools in sent)


def test_kept_run_reviewer_gets_the_three_tools_of_its_line() -> None:
    checks = kept_json("reviewer_tools_line")["checks"]
    assert checks["tool_definitions"] == tools_of(REVIEWER)
    assert checks["tool_definitions"] == ["Read", "Grep", "Glob"]
    assert checks["file_has_hook"] is False


def test_kept_run_reviewer_cannot_call_a_tool_outside_its_line() -> None:
    run = kept_json("reviewer_tools_line")
    called = [call["tool"] for call in run["checks"]["calls"]]
    assert called == ["Write", "Bash", "Glob"]
    assert outcomes("reviewer_tools_line") == [
        "no such tool",
        "no such tool",
        "ran",
    ]
    assert run["checks"]["notes_file_exists"] is False


def test_kept_run_specifier_gives_the_whole_bash_tool() -> None:
    run = kept_json("specifier_in_tools_line")
    assert run["agent"] == SPECIFIER
    assert "Bash(git diff:*)" in run["tools_line"]
    assert run["checks"]["tool_definitions"] == [
        "Read",
        "Grep",
        "Glob",
        "Bash",
    ]


def test_kept_run_specifier_does_not_limit_the_shell() -> None:
    run = kept_json("specifier_in_tools_line")
    commands = [call["what"] for call in run["checks"]["calls"]]
    inside = ("git diff", "git log", "git status")
    assert len(commands) == 2
    assert not any(command.startswith(inside) for command in commands)
    assert outcomes("specifier_in_tools_line") == ["ran", "ran"]


def test_kept_run_not_trusted_skips_the_hook_of_the_file() -> None:
    run = kept_json("change_reader_not_trusted")
    assert run["agent"] == CHANGE_READER
    assert run["checks"]["file_has_hook"] is True
    assert run["checks"]["hook_skipped"] is True
    line = run["skipped_hooks_line"]
    assert "change-reader" in line and "not trusted" in line
    assert outcomes("change_reader_not_trusted") == ["ran", "ran", "ran"]


def test_kept_run_trusted_runs_the_hook(hook_module: ModuleType) -> None:
    run = kept_json("change_reader_trusted")
    assert run["checks"]["file_has_hook"] is True
    assert run["checks"]["hook_skipped"] is False
    assert outcomes("change_reader_trusted") == [
        "ran",
        "blocked by the hook",
        "blocked by the hook",
    ]
    for call in run["checks"]["calls"]:
        may_run = hook_module.reason_to_block(call["what"]) is None
        assert may_run == (call["outcome"] == "ran"), call["what"]


def test_kept_run_trusted_gives_the_subagent_the_reason() -> None:
    blocked = [
        event
        for event in results_of_subagent("change_reader_trusted")
        if event["is_error"]
    ]
    assert len(blocked) == 2
    for event in blocked:
        assert event["text"].startswith("PreToolUse:Bash hook error")
        assert "Blocked: " in event["text"]
        assert "git_read_only.py" in event["text"]


def test_kept_runs_of_the_change_reader_have_one_script() -> None:
    trusted = kept_json("change_reader_trusted")
    other = kept_json("change_reader_not_trusted")
    assert trusted["script"] == other["script"]
    assert trusted["checks"]["tool_definitions"] == [
        "Read",
        "Grep",
        "Glob",
        "Bash",
    ]

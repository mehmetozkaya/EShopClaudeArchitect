"""The six kept scripted runs: what must hold in each of them.

The runs are made with the real Claude Code, and no model:
python -m eshopclaude.s08_team_config.scripted_run
"""

import json
import re
from typing import Any

import pytest

from eshopclaude.s08_team_config.scripted_run import (
    AT_LAUNCH,
    FOLDER,
    NOTES,
    PLACEHOLDER_TOKEN,
    RUNS,
    USER_FILE,
    checks_of,
    run_checks,
    run_to_text,
)

NAMES = [spec["name"] for spec in RUNS]
# A path of the computer of the run, or something that looks like a key.
PRIVATE = re.compile(
    r"(?<![A-Za-z])[A-Za-z]:\\|/Users/|/home/|AppData|sk-ant|/tmp/"
)


def kept(name: str) -> dict[str, Any]:
    text = (FOLDER / f"{name}.json").read_text(encoding="utf-8")
    return json.loads(text)


def kept_text(name: str) -> str:
    return (FOLDER / f"{name}.txt").read_text(encoding="utf-8")


def files(name: str, reason: str) -> list[str]:
    return sorted(
        one["file"] for one in kept(name)["loads"] if one["reason"] == reason
    )


@pytest.mark.parametrize("name", NAMES)
def test_the_text_says_what_the_json_holds(name: str) -> None:
    assert run_to_text(kept(name)) == kept_text(name)


@pytest.mark.parametrize("name", NAMES)
def test_every_check_of_the_run_is_as_planned(name: str) -> None:
    for check in kept(name)["checks"]:
        assert check["seen"] == check["expected"], check["text"]


@pytest.mark.parametrize("name", NAMES)
def test_the_checks_of_the_code_give_the_kept_checks(name: str) -> None:
    run = kept(name)
    assert run_checks(run, checks_of) == run["checks"]


@pytest.mark.parametrize("name", NAMES)
def test_a_run_holds_no_path_of_its_computer_and_no_key(name: str) -> None:
    for text in (kept_text(name), json.dumps(kept(name))):
        assert not PRIVATE.search(text)


@pytest.mark.parametrize("name", NAMES)
def test_the_model_is_a_script_and_the_session_ended(name: str) -> None:
    run = kept(name)
    assert run["kind"] == "scripted run"
    assert run["result"]["subtype"] == "success"
    assert run["raised"] is None


def test_one_developer_gets_the_own_file_and_the_team_files() -> None:
    assert files("one_developer_at_launch", "session_start") == sorted(
        AT_LAUNCH + [USER_FILE]
    )


def test_a_new_member_gets_only_the_team_files_at_launch() -> None:
    assert files("new_member_in_ordering", "session_start") == AT_LAUNCH


def test_the_ordering_files_come_with_a_file_of_their_folder() -> None:
    loads = kept("new_member_in_ordering")["loads"][len(AT_LAUNCH):]
    assert loads[0]["file"] == "services/ordering/CLAUDE.md"
    assert loads[0]["reason"] == "nested_traversal"
    assert loads[0]["trigger"] == "services/ordering/README.md"
    assert loads[1]["file"] == "docs/standards/payments.md"
    assert loads[1]["reason"] == "include"
    assert loads[1]["parent"] == "services/ordering/CLAUDE.md"


def test_the_first_request_holds_no_file_of_a_service() -> None:
    first = kept("new_member_in_ordering")["requests"][0]["instructions"]
    assert first == AT_LAUNCH


def test_the_hook_formatted_the_file_that_the_script_wrote() -> None:
    run = kept("new_member_in_ordering")
    assert run["notes_after"] == (
        "Open questions on orders.\nWho may cancel an order?\n"
    )
    assert f"After the session, {NOTES}" in kept_text(
        "new_member_in_ordering"
    )


def test_the_deny_rule_stops_read_and_cat_and_not_python() -> None:
    calls = kept("deny_rule_limit")["calls"]
    assert [one["outcome"] for one in calls] == ["refused", "refused", "ran"]
    assert PLACEHOLDER_TOKEN in calls[2]["result"]
    assert [one["outcome"] for one in kept("without_the_deny_rule")[
        "calls"]] == ["ran", "ran", "ran"]


def test_the_model_is_told_when_the_formatter_fails() -> None:
    run = kept("formatter_fails")
    assert run["hook_message"].startswith("PostToolUse:Write hook ")
    assert "format_after_edit.py" in run["hook_message"]
    assert 'onFailure is "block"' in run["hook_message"]
    assert run["notes_after"].endswith("\n\n\n")
    assert run["changed_in_the_copy"] == [
        ".claude/hooks/format_after_edit.py written"
    ]


def test_without_on_failure_the_failure_is_silent() -> None:
    run = kept("formatter_fails_without_block")
    assert run["hook_message"] is None
    assert run["calls"][0]["outcome"] == "ran"
    assert run["notes_after"].endswith("\n\n\n")
    assert run["changed_in_the_copy"] == [
        ".claude/hooks/format_after_edit.py written", "no onFailure"
    ]

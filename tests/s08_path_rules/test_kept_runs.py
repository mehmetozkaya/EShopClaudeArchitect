"""The two kept scripted runs of the rule files with paths.

The runs are made with the real Claude Code, and no model:
python -m eshopclaude.s08_path_rules.scripted_run
"""

import json
import re
from typing import Any

import pytest

from eshopclaude.s08_path_rules.scripted_run import (
    FOLDER,
    RUNS,
    TEST_FILE,
    TESTING,
    TOOL_FILE,
    TOOLS,
    run_to_text,
)
from eshopclaude.s08_team_config.scripted_run import AT_LAUNCH

NAMES = [spec["name"] for spec in RUNS]
PRIVATE = re.compile(
    r"(?<![A-Za-z])[A-Za-z]:\\|/Users/|/home/|AppData|sk-ant|/tmp/"
)


def kept(name: str) -> dict[str, Any]:
    return json.loads((FOLDER / f"{name}.json").read_text(encoding="utf-8"))


def kept_text(name: str) -> str:
    return (FOLDER / f"{name}.txt").read_text(encoding="utf-8")


@pytest.mark.parametrize("name", NAMES)
def test_the_text_says_what_the_json_holds(name: str) -> None:
    assert run_to_text(kept(name)) == kept_text(name)


@pytest.mark.parametrize("name", NAMES)
def test_every_check_of_the_run_is_as_planned(name: str) -> None:
    for check in kept(name)["checks"]:
        assert check["seen"] == check["expected"], check["text"]


@pytest.mark.parametrize("name", NAMES)
def test_a_run_holds_no_path_of_its_computer_and_no_key(name: str) -> None:
    for text in (kept_text(name), json.dumps(kept(name))):
        assert not PRIVATE.search(text)


def test_each_rule_with_paths_came_with_its_file() -> None:
    loads = {one["file"]: one for one in kept("path_rules")["loads"]}
    assert loads[TESTING]["reason"] == "path_glob_match"
    assert loads[TESTING]["trigger"] == TEST_FILE
    assert loads[TOOLS]["reason"] == "path_glob_match"
    assert loads[TOOLS]["trigger"] == TOOL_FILE


def test_the_rules_reach_the_model_one_request_after_their_file() -> None:
    requests = [one["instructions"] for one in kept("path_rules")["requests"]]
    assert [TESTING in one for one in requests] == [False, True, True]
    assert [TOOLS in one for one in requests] == [False, False, True]
    assert all(set(AT_LAUNCH) <= set(one) for one in requests)


def test_an_unquoted_pattern_loads_the_rule_at_launch() -> None:
    run = kept("unquoted_pattern")
    start = [one for one in run["loads"] if one["file"] == TESTING]
    assert [one["reason"] for one in start] == ["session_start"]
    assert run["calls"] == []
    [finding] = run["check_findings"]
    assert "put the item in double quotes" in finding

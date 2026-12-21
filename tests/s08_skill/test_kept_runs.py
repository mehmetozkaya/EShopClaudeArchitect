"""The two kept scripted runs of the project skill.

The runs are made with the real Claude Code, and no model:
python -m eshopclaude.s08_skill.scripted_run
"""

import json
import re
from typing import Any

import pytest

from eshopclaude.s08_skill.scripted_run import (
    FIRST,
    FOLDER,
    MAP,
    RUNS,
    SUBAGENT,
    run_checks,
    run_to_text,
)

NAMES = [spec["name"] for spec in RUNS]
PRIVATE = re.compile(
    r"(?<![A-Za-z])[A-Za-z]:\\|/Users/|/home/|AppData|sk-ant|/tmp/"
)


def kept(name: str) -> dict[str, Any]:
    return json.loads((FOLDER / f"{name}.json").read_text(encoding="utf-8"))


def kept_text(name: str) -> str:
    return (FOLDER / f"{name}.txt").read_text(encoding="utf-8")


@pytest.mark.parametrize("name", NAMES)
def test_the_checks_of_the_code_give_the_kept_checks(name: str) -> None:
    run = kept(name)
    assert run_checks(run) == run["checks"]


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


@pytest.mark.parametrize("name", NAMES)
def test_the_skill_ran_in_a_subagent_and_only_its_report_came_back(
    name: str,
) -> None:
    run = kept(name)
    assert run["messages"][0] == FIRST
    whos = [one["who"] for one in run["requests"]]
    assert whos[0] == SUBAGENT and whos[-1] != SUBAGENT
    main = run["requests"][-1]
    assert main["map"] and not main["readme_text"]
    assert run["texts"][0]["text"] == MAP


def test_disallowed_tools_refused_the_write() -> None:
    calls = kept("service_map_forked")["calls"]
    assert [one["tool"] for one in calls] == ["Read", "Read", "Write"]
    assert [one["outcome"] for one in calls] == ["ran", "ran", "refused"]
    assert kept("service_map_forked")["allowed_tools"] == ["Write"]
    assert all(one["who"] == "Subagent" for one in calls)


def test_without_the_field_the_write_ran() -> None:
    run = kept("without_disallowed_tools")
    assert run["calls"][-1]["outcome"] == "ran"
    assert run["map_written"] is True

"""The four kept live runs of step 5 of lab 2, as they came."""

import json

import pytest

from eshopclaude.lab2_team_setup import live_run
from eshopclaude.lab2_team_setup.live_run import FOLDER, TASKS

VERSIONS = "Claude Code 2.1.353 inside claude-agent-sdk 0.2.200"


def kept(name):
    run = json.loads(
        (FOLDER / f"step5_{name}.json").read_text(encoding="utf-8")
    )
    text = (FOLDER / f"step5_{name}.txt").read_text(encoding="utf-8")
    return run, text


@pytest.mark.parametrize("spec", TASKS, ids=[t["name"] for t in TASKS])
def test_a_run_is_kept_as_it_came(spec):
    run, text = kept(spec["name"])
    assert run["kind"] == "live run"
    assert run["mode"] == spec["mode"]
    assert run["command_line"] == live_run.command_line(spec["mode"])
    assert text == live_run.run_to_text(run)
    assert live_run.checks_of(run) == run["checks"]
    assert VERSIONS in text.splitlines()[0]
    assert "sk-ant" not in text


@pytest.mark.parametrize("name", ["migration_plan", "feature_plan"])
def test_plan_mode_changed_no_file_of_the_shop(name):
    run, _ = kept(name)
    assert run["changed"] == []
    assert run["checks"]["a file of the shop changed"] is False
    assert live_run.plan_of(run).strip()
    assert not live_run.failed(run)


def test_the_migration_was_carried_out_from_the_kept_plan():
    plan, _ = kept("migration_plan")
    carried, _ = kept("migration_direct")
    assert carried["prompt"].endswith(live_run.plan_of(plan))
    assert not live_run.failed(carried)


def test_the_bug_fix_started_from_the_failing_test():
    run, _ = kept("bug_fix_direct")
    assert run["tests_before"].startswith("1 failed, 5 passed")
    assert "AttributeError" in run["prompt"]

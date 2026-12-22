"""The kept runs of the review job: three scripted runs, two live runs.

The scripted runs prove what Claude Code does with the flags of the
job: the schema, the limit of turns, the budget. The live runs show
what a real model found, as it came: these tests check their form,
and that the second prompt holds what the first run found.
"""

import json
from pathlib import Path

import pytest

from eshopclaude.s09_ci_review import live_run, scripted_run
from eshopclaude.s09_ci_review.job import findings_problems, job

VERSIONS = "Claude Code 2.1.353 inside claude-agent-sdk 0.2.200"


def kept(folder: Path, name: str) -> tuple[dict, str]:
    run = json.loads((folder / f"{name}.json").read_text(encoding="utf-8"))
    text = (folder / f"{name}.txt").read_text(encoding="utf-8")
    return run, text


@pytest.mark.parametrize("name", list(scripted_run.EXPECTED))
def test_a_scripted_run_holds_what_it_is_for(name):
    run, text = kept(scripted_run.FOLDER, name)
    assert run["checks"] == scripted_run.EXPECTED[name]
    assert scripted_run.checks_of(run) == run["checks"]
    assert text == scripted_run.run_to_text(run)
    assert VERSIONS in text.splitlines()[0]


def test_the_scripted_runs_ran_the_command_of_the_job():
    for name in scripted_run.EXPECTED:
        run, _ = kept(scripted_run.FOLDER, name)
        assert run["job"] == scripted_run.job_line()
        assert run["prompt"] == job.FIRST_PROMPT


def test_the_limits_stopped_the_runs_and_the_job_failed():
    turns, _ = kept(scripted_run.FOLDER, "turn_limit")
    budget, _ = kept(scripted_run.FOLDER, "budget_limit")
    assert turns["result"]["subtype"] == "error_max_turns"
    assert len(turns["requests"]) == int(job.MAX_TURNS)
    assert budget["result"]["subtype"] == "error_max_budget_usd"
    assert budget["result"]["total_cost_usd"] > float(job.MAX_BUDGET_USD)
    assert turns["exit_code"] != 0 and budget["exit_code"] != 0


@pytest.mark.parametrize("name", list(live_run.COMMITS))
def test_a_live_run_is_kept_as_it_came(name):
    run, text = kept(live_run.FOLDER, name)
    assert run["kind"] == "live run"
    assert text == live_run.run_to_text(run)
    assert live_run.checks_of(run) == run["checks"]
    assert VERSIONS in text.splitlines()[0]
    assert run["checks"]["the run ended with structured output"] is True
    assert findings_problems(run["findings"]) == []
    assert run["findings"] == run["result"]["structured_output"]["findings"]
    assert run["job"] == live_run.job_line()
    assert "sk-ant" not in text


def test_the_second_run_got_the_findings_of_the_first():
    first, _ = kept(live_run.FOLDER, "first_review")
    second, _ = kept(live_run.FOLDER, "second_review")
    assert first["earlier"] == [] and first["prompt"] == job.FIRST_PROMPT
    assert second["posted"] == first["findings"]
    from_github = live_run.as_github(first["payload"], 1)
    assert second["earlier"] == job.earlier_findings(*from_github)
    assert second["prompt"] == job.review_prompt(second["earlier"])
    checks = second["checks"]
    assert checks["the review gave back every finding of the first run"]
    assert not checks["a finding of the comment of a person came back"]
    assert checks["the prompt holds every finding of the first run"]


@pytest.mark.parametrize("name", list(live_run.COMMITS))
def test_a_live_run_posts_no_finding_twice(name):
    run, _ = kept(live_run.FOLDER, name)
    assert run["payload"] == job.review_payload(run["findings"], run["diff"])
    key = "a finding that is still open is posted again as a comment"
    assert run["checks"][key] is False

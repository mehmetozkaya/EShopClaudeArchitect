"""Lab 2: its step files, the shop of step 5, and the commands of the runs."""

import os
import re
import shutil
import subprocess
import sys

import pytest

from eshopclaude.lab2_team_setup import live_run
from eshopclaude.lab2_team_setup.live_run import (
    MIGRATED,
    ROOT,
    TASKS,
    WORKSPACE,
)

LAB = ROOT / "labs" / "lab2"
STEPS = [
    "step1_project_claude_md.md",
    "step2_path_rules.md",
    "step3_forked_skill.md",
    "step4_mcp_servers.md",
    "step5_plan_or_direct.md",
]
NAMED = re.compile(r"`((?:team-setup|scripted|labs|src)/[^`\s]+)`")


def test_the_readme_names_the_five_steps():
    text = (LAB / "README.md").read_text(encoding="utf-8")
    for number, name in enumerate(STEPS, start=1):
        assert f"| {number} | `{name}` |" in text
        assert (LAB / name).is_file()


@pytest.mark.parametrize("name", STEPS[:4])
def test_a_step_names_files_that_exist(name):
    text = (LAB / name).read_text(encoding="utf-8")
    named = NAMED.findall(text)
    assert named, name
    for path in named:
        assert (ROOT / path).exists(), path


def test_step_five_names_the_kept_runs_and_the_tasks():
    text = (LAB / STEPS[4]).read_text(encoding="utf-8")
    for spec in TASKS:
        assert f"`{spec['name']}`" in text
        assert f"`step5_{spec['name']}.txt`" in text
        assert f"`{spec['mode']}`" in text


def run_shop_tests(folder):
    done = subprocess.run(
        [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider",
         "--tb=short", "tests"],
        cwd=folder, capture_output=True, encoding="utf-8",
        errors="replace", timeout=120,
    )
    return done.stdout


def test_the_shop_has_one_bug_with_a_clear_stack_trace(tmp_path):
    shutil.copytree(WORKSPACE, tmp_path / "shop-copy")
    output = run_shop_tests(tmp_path / "shop-copy")
    assert "1 failed, 5 passed" in output
    assert "AttributeError" in output
    # pytest writes the path with the separator of the system
    assert "shop/search.py" in output.replace("\\", "/")


def test_the_bug_is_fixed_in_one_file(tmp_path):
    copy = tmp_path / "shop-copy"
    shutil.copytree(WORKSPACE, copy)
    search = copy / "shop" / "search.py"
    text = search.read_text(encoding="utf-8")
    fixed = text.replace('product["name"].lower()',
                         '(product["name"] or "").lower()')
    assert fixed != text
    search.write_text(fixed, encoding="utf-8")
    assert "6 passed" in run_shop_tests(copy)


def test_exactly_five_modules_use_the_old_helper():
    users = sorted(
        path.relative_to(WORKSPACE).as_posix()
        for path in (WORKSPACE / "shop").glob("*.py")
        if "shop.money_v1" in path.read_text(encoding="utf-8")
    )
    assert users == sorted(MIGRATED)


def test_each_task_runs_headless_in_its_mode():
    modes = {spec["name"]: spec["mode"] for spec in TASKS}
    assert modes == {
        "bug_fix_direct": "acceptEdits",
        "migration_plan": "plan",
        "migration_direct": "acceptEdits",
        "feature_plan": "plan",
    }
    words = live_run.command("P", "plan")
    assert words[:3] == ["claude", "-p", "P"]
    assert words[words.index("--permission-mode") + 1] == "plan"
    assert "--strict-mcp-config" in words
    assert "--max-turns" in words and "--max-budget-usd" in words


def test_the_plan_check_counts_the_modules_that_a_plan_names():
    plan = "Change basket.py and catalog.py first, then shipping.py."
    assert live_run.plan_names(plan) == [
        "shop/basket.py", "shop/catalog.py", "shop/shipping.py"
    ]


def test_the_prompt_of_the_bug_holds_the_trace():
    text = TASKS[0]["prompt"].format(trace="TRACE", plan="")
    assert "TRACE" in text and "Fix the bug" in text
    carry = TASKS[2]["prompt"].format(trace="", plan="THE PLAN")
    assert carry.endswith("THE PLAN")


def test_the_plan_comes_from_the_newest_plan_file(tmp_path):
    assert live_run.plan_file(tmp_path) is None
    plans = tmp_path / "plans"
    plans.mkdir()
    old = plans / "first-try.md"
    old.write_text("Old plan.\n", encoding="utf-8")
    new = plans / "second-try.md"
    new.write_text("New plan.\n", encoding="utf-8")
    later = old.stat().st_mtime + 10
    os.utime(new, (later, later))
    assert live_run.plan_file(tmp_path) == ("plans/second-try.md",
                                            "New plan.\n")


def test_a_plan_run_without_a_plan_or_with_an_error_failed():
    def run(mode, is_error=False, plan="", answer=""):
        return {"mode": mode, "plan": plan,
                "result": {"is_error": is_error, "result": answer}}

    assert live_run.failed({"mode": "plan", "plan": "", "result": None})
    assert live_run.failed(run("acceptEdits", is_error=True))
    assert live_run.failed(run("plan", answer="  "))
    assert not live_run.failed(run("plan", plan="1. Change basket.py"))
    assert not live_run.failed(run("plan", answer="The plan: ..."))
    assert not live_run.failed(run("acceptEdits", answer="Done."))
    assert live_run.plan_of(run("plan", plan="FILE", answer="TEXT")) == "FILE"
    assert live_run.plan_of(run("plan", answer="TEXT")) == "TEXT"

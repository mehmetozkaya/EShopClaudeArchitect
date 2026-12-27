"""The written steps of lab 4. No test here calls a model."""

import re
from pathlib import Path

import pytest

from eshopclaude.lab4_research_pipeline import live_run
from eshopclaude.lab4_research_pipeline.coordinator import BUDGET
from eshopclaude.lab4_research_pipeline.follow import LAB
from eshopclaude.lab4_research_pipeline.report_format import (
    FAILURE,
    MAX_BACK,
)
from eshopclaude.lab4_research_pipeline.sources import WEB_DIR
from eshopclaude.shop_data import SUPPLIER_DIR

ROOT = Path(__file__).resolve().parents[2]
STEPS = {
    1: "step1_two_subagents.md",
    2: "step2_one_response.md",
    3: "step3_findings.md",
    4: "step4_silent_source.md",
    5: "step5_two_numbers.md",
}
PARTS = [
    "## Goal",
    "## What you build",
    "## Reference code",
    "## Check, without a key",
    "## Recorded output",
    "## Look at",
]


def step_text(step):
    return (LAB / STEPS[step]).read_text(encoding="utf-8")


def readme():
    return (LAB / "README.md").read_text(encoding="utf-8")


@pytest.mark.parametrize("step", STEPS)
def test_a_step_file_has_its_six_parts(step):
    text = step_text(step)
    assert text.startswith(f"# Lab 4, step {step}:")
    assert "**The exercise of the guide:**" in text
    positions = [text.index(part) for part in PARTS]
    assert positions == sorted(positions)


@pytest.mark.parametrize("step", STEPS)
def test_a_step_file_names_files_that_exist(step):
    named = re.findall(r"`?((?:src|tests)/[\w/.]+\.\w+)", step_text(step))
    assert len(named) >= 3
    for path in named:
        assert (ROOT / path).is_file(), path


@pytest.mark.parametrize("step", STEPS)
def test_a_step_names_its_recorded_output(step):
    name = f"`recorded/{live_run.STEPS[step].name}.txt`"
    assert name in step_text(step)
    assert f"| {step} | `{STEPS[step]}` |" in readme()
    assert name in readme()


def test_the_readme_names_every_source_and_command():
    text = readme()
    names = {path.name for path in SUPPLIER_DIR.glob("*.md")}
    names |= {path.name for path in WEB_DIR.glob("*.md")}
    assert set(re.findall(r"^\| `(\w+\.md)` \| `", text, re.M)) == names
    for word in ("plan", *(f"step{number}" for number in STEPS)):
        assert f"{live_run.COMMAND} {word}\n" in text
    assert "git checkout lab4-research" in text


def test_the_texts_say_the_numbers_of_the_code():
    assert f"{BUDGET:.2f} US dollars" in readme()
    assert MAX_BACK == 2 and "after two returns" in readme()
    for name in FAILURE["properties"]:
        assert f"`{name}`" in step_text(4)

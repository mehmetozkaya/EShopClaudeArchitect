"""The written steps of lab 3. No test here calls a model."""

import re
from pathlib import Path

import pytest

from eshopclaude.lab3_invoice_pipeline import live_run, report
from eshopclaude.lab3_invoice_pipeline.compare import DOCUMENTS, LAB, readings

ROOT = Path(__file__).resolve().parents[2]
STEPS = {
    1: "step1_schema.md",
    2: "step2_retry.md",
    3: "step3_examples.md",
    4: "step4_batch.md",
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
    assert text.startswith(f"# Lab 3, step {step}:")
    assert "**The exercise of the guide:**" in text
    positions = [text.index(part) for part in PARTS]
    assert positions == sorted(positions)


@pytest.mark.parametrize("step", STEPS)
def test_a_step_file_names_files_that_exist(step):
    named = re.findall(r"`?((?:src|tests)/[\w/.]+\.\w+)", step_text(step))
    assert len(named) >= 2
    for path in named:
        assert (ROOT / path).is_file(), path


@pytest.mark.parametrize("step", STEPS)
def test_a_step_file_names_its_recorded_output(step):
    for name in report.STEPS[f"step{step}"]:
        assert f"`recorded/{name}.txt`" in step_text(step)


def test_the_readme_names_every_step_document_and_command():
    text = readme()
    for number, name in STEPS.items():
        assert f"| {number} | `{name}` |" in text
    documents = {path.stem for path in DOCUMENTS.glob("*.txt")}
    assert documents == set(readings())
    assert re.findall(r"^\| `([a-z]+-\w+)` \|", text, re.M) == sorted(
        documents
    )
    for step in ("step1", "step2", "step3", "plan", "step4"):
        assert f"{live_run.COMMAND} {step}\n" in text
    assert "git checkout lab3-extraction" in text


def test_the_id_of_a_batch_stays_out_of_git():
    ignored = (ROOT / ".gitignore").read_text(encoding="utf-8").splitlines()
    assert live_run.SENT.relative_to(ROOT).as_posix() in ignored

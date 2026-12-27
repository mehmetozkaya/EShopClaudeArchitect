"""The tables "Build it yourself" of the labs.

A row says what the student takes out, and how many tests fail then.
Here a script takes it out in a copy of the repository, and counts.
"""

import ast
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
ROW = re.compile(
    r"^\| (\d) \| `([^`]+)`.*\| `python -m pytest (\S+) -q` "
    r"\| (\d+) failed, then (\d+) passed \|$",
    re.MULTILINE,
)


def rows(lab: str) -> dict[int, tuple[str, str, int, int]]:
    """The rows of a lab: file, test path, failed before, passed after."""
    text = (ROOT / "labs" / lab / "README.md").read_text(encoding="utf-8")
    return {
        int(step): (file, tests, int(failed), int(passed))
        for step, file, tests, failed, passed in ROW.findall(text)
    }


def body_out(text: str, name: str, left: str) -> str:
    """The code of one function taken out: its docstring stays."""
    node = next(
        one for one in ast.walk(ast.parse(text))
        if isinstance(one, (ast.FunctionDef, ast.AsyncFunctionDef))
        and one.name == name
    )
    lines = text.splitlines()
    lines[node.body[0].end_lineno:node.end_lineno] = [f"    {left}"]
    return "\n".join(lines) + "\n"


def one_line_descriptions(text: str) -> str:
    """The dictionary DESCRIPTIONS replaced by the one-line versions."""
    node = next(
        one for one in ast.parse(text).body
        if isinstance(one, ast.Assign)
        and getattr(one.targets[0], "id", "") == "DESCRIPTIONS"
    )
    lines = text.splitlines()
    lines[node.lineno - 1:node.end_lineno] = ["DESCRIPTIONS = dict(ONE_LINE)"]
    return "\n".join(lines) + "\n"


def no_variables(text: str) -> str:
    """The .mcp.json of the team with an empty env."""
    data = json.loads(text)
    data["mcpServers"]["catalog"]["env"] = {}
    return json.dumps(data, indent=2) + "\n"


def without_fields(text: str) -> str:
    """The skill without the three fields of the step."""
    return re.sub(
        r"^(context|allowed-tools|disallowed-tools):.*\n", "", text,
        flags=re.MULTILINE,
    )


RAISE = "raise NotImplementedError"
TAKE_OUT = {
    ("lab1", 1): one_line_descriptions,
    ("lab1", 2): lambda text: body_out(text, "run_support_loop", RAISE),
    ("lab1", 3): lambda text: body_out(text, "tool_error", RAISE),
    ("lab1", 4): lambda text: body_out(text, "limit_refund", "return {}"),
    ("lab2", 1): lambda text: "",
    ("lab2", 2): lambda text: "".join(text.splitlines(True)[4:]),
    ("lab2", 3): without_fields,
    ("lab2", 4): no_variables,
    ("lab3", 1): lambda text: body_out(
        text, "lab_schema", "return CHECKED_SCHEMA"
    ),
    ("lab3", 2): lambda text: body_out(text, "read_text", RAISE),
    ("lab3", 3): lambda text: "",
    ("lab3", 4): lambda text: body_out(text, "finish", RAISE),
    ("lab4", 1): lambda text: body_out(text, "build_options", RAISE),
    ("lab4", 2): lambda text: body_out(text, "times", RAISE),
    ("lab4", 3): lambda text: body_out(text, "problems", RAISE),
    ("lab4", 4): lambda text: body_out(text, "read_source", RAISE),
    ("lab4", 5): lambda text: body_out(text, "wrong_places", RAISE),
}
BASE = {
    "lab1": "src/eshopclaude",
    "lab2": "team-setup",
    "lab3": "src/eshopclaude",
    "lab4": "src/eshopclaude",
}


@pytest.fixture(scope="module")
def copy(tmp_path_factory):
    """A copy of the repository: no test here changes the real files."""
    target = tmp_path_factory.mktemp("labs") / "copy"
    shutil.copytree(
        ROOT, target,
        ignore=shutil.ignore_patterns(
            ".git", ".venv", "venv", "_staged", "__pycache__",
            ".pytest_cache", "*.egg-info", ".env",
        ),
    )
    return target


def count(folder: Path, tests: str) -> tuple[int, int]:
    """Run some tests in the copy: how many fail, and how many pass."""
    env = {
        name: value for name, value in os.environ.items()
        if name != "PYTEST_ADDOPTS"
    }
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    done = subprocess.run(
        [sys.executable, "-m", "pytest", tests, "-q", "--tb=no",
         "-p", "no:cacheprovider", "--basetemp", str(folder.parent / "temp")],
        cwd=folder, env=env, capture_output=True, encoding="utf-8",
        errors="replace", timeout=300,
    )
    last = done.stdout.strip().splitlines()[-1]
    numbers = {
        word: int(number)
        for number, word in re.findall(r"(\d+) (failed|passed|error)", last)
    }
    assert "error" not in numbers, done.stdout
    return numbers.get("failed", 0), numbers.get("passed", 0)


def test_each_lab_has_a_row_for_each_step_with_code():
    assert sorted(TAKE_OUT) == [
        (lab, step) for lab in BASE for step in sorted(rows(lab))
    ]


@pytest.mark.parametrize(("lab", "step"), sorted(TAKE_OUT))
def test_a_row_tells_the_truth(lab, step, copy):
    file, tests, failed_before, passed_after = rows(lab)[step]
    path = copy / BASE[lab] / file
    original = path.read_text(encoding="utf-8")
    changed = TAKE_OUT[lab, step](original)
    assert changed != original
    path.write_text(changed, encoding="utf-8")
    try:
        failed, passed = count(copy, tests)
    finally:
        path.write_text(original, encoding="utf-8")
    assert failed == failed_before
    assert failed + passed == passed_after

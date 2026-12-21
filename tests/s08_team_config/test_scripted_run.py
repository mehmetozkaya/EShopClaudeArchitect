"""The script of the runs, without Claude Code: what it sets up."""

import json
import sys
from pathlib import Path

import pytest

from eshopclaude.s08_team_config import scripted_run as runs
from eshopclaude.s08_team_config.instruction_files import SETTINGS

SPECS = {spec["name"]: spec for spec in runs.RUNS}


def test_there_are_six_runs_with_a_last_text() -> None:
    assert list(SPECS) == [
        "one_developer_at_launch",
        "new_member_in_ordering",
        "deny_rule_limit",
        "without_the_deny_rule",
        "formatter_fails",
        "formatter_fails_without_block",
    ]
    for spec in runs.RUNS:
        assert spec["steps"][-1] == {"type": "text", "text": runs.END}


def test_only_the_runs_on_the_limit_allow_a_shell_command() -> None:
    for name, spec in SPECS.items():
        shell = [one for one in spec["allowed"] if one.startswith("Bash")]
        if name in ("deny_rule_limit", "without_the_deny_rule"):
            assert shell == ["Bash(cat *)", "Bash(python *)"]
        else:
            assert shell == []


def test_the_copy_has_a_placeholder_env_and_the_changes(
    tmp_path: Path,
) -> None:
    team = runs.copy_team(tmp_path, SPECS["without_the_deny_rule"])
    assert (team / ".env").read_text() == runs.ENV_TEXT
    assert runs.PLACEHOLDER_TOKEN in runs.ENV_TEXT
    settings = json.loads((team / SETTINGS).read_text())
    assert settings["permissions"]["deny"] == []
    other = runs.copy_team(tmp_path / "b", SPECS["formatter_fails"])
    assert (other / runs.FORMATTER).read_text() == runs.BROKEN_FORMATTER
    [hook] = json.loads((other / SETTINGS).read_text())["hooks"][
        "PostToolUse"][0]["hooks"]
    assert hook["onFailure"] == "block"
    third = runs.copy_team(
        tmp_path / "c", SPECS["formatter_fails_without_block"]
    )
    [hook] = json.loads((third / SETTINGS).read_text())["hooks"][
        "PostToolUse"][0]["hooks"]
    assert "onFailure" not in hook
    assert hook["command"] == "python"


def test_the_broken_formatter_exits_with_code_1(tmp_path: Path) -> None:
    import subprocess

    script = tmp_path / "format_after_edit.py"
    script.write_text(runs.BROKEN_FORMATTER)
    done = subprocess.run(
        [sys.executable, str(script)], input="{}", capture_output=True,
        text=True,
    )
    assert done.returncode == 1
    assert "The formatter could not run." in done.stderr


def test_the_configuration_folder_holds_the_hook_of_the_run(
    tmp_path: Path,
) -> None:
    log = tmp_path / "loads.jsonl"
    runs.prepare_config(tmp_path, log, personal=True)
    settings = json.loads((tmp_path / "settings.json").read_text())
    assert settings["disabledMcpjsonServers"] == ["catalog"]
    [group] = settings["hooks"]["InstructionsLoaded"]
    [hook] = group["hooks"]
    assert hook["command"] == sys.executable
    assert hook["args"] == [str(runs.LOG_SCRIPT), str(log)]
    assert (tmp_path / "CLAUDE.md").read_text() == runs.PERSONAL


def test_a_new_member_has_no_own_file(tmp_path: Path) -> None:
    runs.prepare_config(tmp_path, tmp_path / "log", personal=False)
    assert not (tmp_path / "CLAUDE.md").exists()


def test_the_session_uses_nothing_of_this_computer(tmp_path: Path) -> None:
    options = runs.session_options(
        "http://127.0.0.1:9", tmp_path, tmp_path / "config", ["Read"]
    )
    assert options.cwd == str(tmp_path)
    assert options.setting_sources == ["user", "project"]
    assert options.permission_mode == "dontAsk"
    assert options.allowed_tools == ["Read"]
    assert options.env["CLAUDE_CONFIG_DIR"] == str(tmp_path / "config")
    assert options.env["ANTHROPIC_BASE_URL"] == "http://127.0.0.1:9"
    assert options.env["ANTHROPIC_API_KEY"] == "scripted-run-no-key"


def test_the_log_hook_writes_one_line_per_file(tmp_path: Path) -> None:
    import subprocess

    log = tmp_path / "loads.jsonl"
    event = {"file_path": "/x/CLAUDE.md", "memory_type": "Project",
             "load_reason": "session_start", "session_id": "s"}
    for _ in range(2):
        subprocess.run(
            [sys.executable, str(runs.LOG_SCRIPT), str(log)],
            input=json.dumps(event), encoding="utf-8", check=True,
        )
    lines = [json.loads(line) for line in log.read_text().splitlines()]
    assert len(lines) == 2
    assert lines[0]["load_reason"] == "session_start"
    assert "session_id" not in lines[0]


def test_the_text_of_a_request_holds_the_tool_results() -> None:
    body = {
        "system": [{"type": "text", "text": "System."}],
        "messages": [
            {"role": "user", "content": "Hello."},
            {"role": "user", "content": [
                {"type": "tool_result", "content": [
                    {"type": "text", "text": "A result."}]},
                {"type": "text", "text": "A reminder."},
            ]},
        ],
    }
    text = runs.request_text(body)
    for part in ("System.", "Hello.", "A result.", "A reminder."):
        assert part in text


def test_what_reached_the_model_goes_by_the_headings() -> None:
    headings = {"CLAUDE.md": "# Team", "a.md": "# A"}
    texts = ["# Team\n...", f"# Team # A {runs.PLACEHOLDER_TOKEN}"]
    assert runs.what_reached_the_model(texts, headings) == [
        {"instructions": ["CLAUDE.md"], "env_text": False},
        {"instructions": ["CLAUDE.md", "a.md"], "env_text": True},
    ]


def test_the_loads_have_one_order_however_the_hook_wrote_them() -> None:
    loads = [
        {"file": "b.md", "reason": "session_start", "trigger": None},
        {"file": "x/CLAUDE.md", "reason": "nested_traversal",
         "trigger": "x/a"},
        {"file": "a.md", "reason": "session_start", "trigger": None},
        {"file": "s.md", "reason": "include", "trigger": "x/a"},
    ]
    files = [one["file"] for one in runs.in_order(loads)]
    assert files == ["a.md", "b.md", "x/CLAUDE.md", "s.md"]


@pytest.mark.parametrize(
    ("text", "result"),
    [
        ("A.\nB.\n", True),
        ("A.  \nB.\n", False),
        ("A.\nB.\n\n", False),
        ("A.\nB.", False),
        (None, False),
    ],
)
def test_formatted(text: str | None, result: bool) -> None:
    assert runs.formatted(text) is result


def test_a_path_outside_the_copy_is_marked(tmp_path: Path) -> None:
    team, config = tmp_path / "team", tmp_path / "config"
    team.mkdir()
    config.mkdir()
    assert runs.shown(str(team / "CLAUDE.md"), team, config) == "CLAUDE.md"
    assert runs.shown(str(config / "CLAUDE.md"), team, config) == (
        runs.USER_FILE
    )
    assert runs.shown(str(tmp_path / "x.md"), team, config) == (
        "OUTSIDE x.md"
    )


def test_a_run_that_is_not_as_planned_is_not_kept() -> None:
    run = {
        "name": "deny_rule_limit",
        "requests": [{"instructions": [], "env_text": False}],
        "loads": [],
        "calls": [
            {"tool": "Read", "outcome": "refused"},
            {"tool": "Bash", "outcome": "refused"},
            {"tool": "Bash", "outcome": "refused"},
        ],
        "result": {"subtype": "success"},
    }
    run["checks"] = runs.run_checks(run, runs.checks_of)
    problem = runs.problem_of(run)
    assert problem is not None
    assert "the Python command: ran" in problem
    assert runs.problem_of({**run, "requests": []}) == runs.NOT_REACHED


def test_a_run_whose_hook_lost_a_line_is_not_kept() -> None:
    run = {
        "name": "without_the_deny_rule",
        "requests": [
            {"instructions": ["CLAUDE.md", "a.md"], "env_text": False}
        ],
        "loads": [{"file": "CLAUDE.md", "reason": "session_start"}],
        "calls": [{"tool": "Read", "outcome": "ran"}] * 3,
        "result": {"subtype": "success"},
    }
    assert runs.unwritten(run["requests"], run["loads"]) == ["a.md"]
    run["checks"] = runs.run_checks(run, runs.checks_of)
    problem = runs.problem_of(run)
    assert problem is not None
    assert "a file reached the model with no line of the hook" in problem
    run["loads"].append({"file": "a.md", "reason": "session_start"})
    run["checks"] = runs.run_checks(run, runs.checks_of)
    assert runs.problem_of(run) is None

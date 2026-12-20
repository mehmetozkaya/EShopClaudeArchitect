"""The script of the runs: what it sets before it starts Claude Code.

These tests start no Claude Code. The kept runs have their own tests.
"""

import sys
from pathlib import Path
from typing import Any

import pytest

from eshopclaude.s07_mcp_config import scripted_run
from eshopclaude.s07_mcp_config.mcp_config import TEAM_FOLDER
from eshopclaude.s07_mcp_config.scripted_run import (
    CATALOG,
    DATA_VARIABLE,
    NOT_REACHED,
    NOTES,
    OTHER_PROVIDERS,
    PLACEHOLDER_KEY,
    PLACEHOLDER_TOKEN,
    RUNS,
    TOKEN_VARIABLE,
    claude_code,
    is_this_python,
    problem_of,
    run_command,
    run_environment,
    session_options,
)

SPECS = {spec["name"]: spec for spec in RUNS}
SESSIONS = [spec for spec in RUNS if spec["session"]]
CONFIG = Path("folder-of-the-run")


def made_up_run(name: str, status: str = "connected") -> dict[str, Any]:
    """What make_run returns, as far as problem_of reads it."""
    if SPECS[name]["session"] is None:
        return {"name": name, "session": None}
    servers = {CATALOG: ["connected", "project"], NOTES: [status, "user"]}
    return {
        "name": name,
        "session": {"requests": [["ToolSearch"]]},
        "checks": {"session": {"servers": servers}},
    }


def clean_terminal(monkeypatch) -> None:
    for name in (*OTHER_PROVIDERS, TOKEN_VARIABLE, DATA_VARIABLE):
        monkeypatch.delenv(name, raising=False)


def test_a_run_gets_its_own_configuration_folder_and_no_real_key() -> None:
    env = run_environment(CONFIG, False)
    # without this line a run would read and change ~/.claude.json
    assert env["CLAUDE_CONFIG_DIR"] == str(CONFIG)
    assert env["ANTHROPIC_API_KEY"] == PLACEHOLDER_KEY
    assert TOKEN_VARIABLE not in env


def test_a_run_with_a_token_gets_the_placeholder_value() -> None:
    assert run_environment(CONFIG, True)[TOKEN_VARIABLE] == PLACEHOLDER_TOKEN


def test_a_command_starts_the_bundled_claude_code_in_the_team_folder(
    monkeypatch,
) -> None:
    seen: dict[str, Any] = {}

    class Done:
        returncode = 0
        stdout = "ok\n"
        stderr = ""

    def fake_run(argv: list[str], **options: Any) -> Done:
        seen["argv"] = argv
        seen.update(options)
        return Done()

    monkeypatch.setenv("ANTHROPIC_API_KEY", "a-key-of-this-terminal")
    monkeypatch.setattr(scripted_run.subprocess, "run", fake_run)
    answer = run_command(["mcp", "list"], CONFIG, False)
    assert seen["argv"] == [str(claude_code()), "mcp", "list"]
    assert seen["cwd"] == TEAM_FOLDER
    assert seen["env"]["CLAUDE_CONFIG_DIR"] == str(CONFIG)
    assert seen["env"]["ANTHROPIC_API_KEY"] == PLACEHOLDER_KEY
    assert answer == {
        "command": "claude mcp list",
        "exit_code": 0,
        "output": "ok",
    }


@pytest.mark.parametrize("spec", SESSIONS, ids=[s["name"] for s in SESSIONS])
def test_a_session_uses_the_folder_of_the_run_and_the_stand_in(
    spec: dict[str, Any],
) -> None:
    options = session_options("http://127.0.0.1:9", CONFIG, spec)
    assert options.cwd == str(TEAM_FOLDER)
    assert options.setting_sources == ["user", "project"]
    assert options.permission_mode == "dontAsk"
    assert options.env["CLAUDE_CONFIG_DIR"] == str(CONFIG)
    assert options.env["ANTHROPIC_API_KEY"] == PLACEHOLDER_KEY
    assert options.env["ANTHROPIC_BASE_URL"] == "http://127.0.0.1:9"
    has_switch = "ENABLE_TOOL_SEARCH" in options.env
    assert has_switch is not spec["session"]["tool_search"]
    assert (TOKEN_VARIABLE in options.env) is spec["token"]


def test_every_session_names_the_servers_that_must_connect() -> None:
    planned = {s["name"]: s["session"]["connects"] for s in SESSIONS}
    assert planned == {
        "token_not_set": [CATALOG],
        "both_servers": [CATALOG, NOTES],
        "tool_search_default": [CATALOG, NOTES],
    }


def test_a_run_as_planned_has_no_problem() -> None:
    for name in SPECS:
        assert problem_of(made_up_run(name), SPECS[name]) is None


def test_a_server_that_did_not_connect_is_a_problem() -> None:
    spec = SPECS["both_servers"]
    problem = problem_of(made_up_run("both_servers", "failed"), spec)
    assert problem is not None
    assert NOTES in problem and "failed" in problem
    assert "No run was kept" in problem
    # the session does not name the server at all
    run = made_up_run("both_servers")
    del run["checks"]["session"]["servers"][NOTES]
    assert NOTES in (problem_of(run, spec) or "")


def test_a_session_that_reached_no_stand_in_is_a_problem() -> None:
    run = made_up_run("token_not_set")
    run["session"]["requests"] = []
    assert problem_of(run, SPECS["token_not_set"]) == NOT_REACHED


def test_only_the_environment_of_this_script_is_this_python(tmp_path) -> None:
    assert is_this_python(sys.prefix)
    assert not is_this_python(None)
    assert not is_this_python(str(tmp_path))
    assert not is_this_python(str(tmp_path / "no-such-folder"))


def test_the_script_stops_before_the_first_run_with_another_python(
    monkeypatch, tmp_path, capsys
) -> None:
    def no_run(spec: dict[str, Any], work: Path) -> dict[str, Any]:
        raise AssertionError("a run was started")

    clean_terminal(monkeypatch)
    monkeypatch.setattr(scripted_run, "python_of_the_path", lambda: None)
    monkeypatch.setattr(scripted_run, "make_run", no_run)
    monkeypatch.setattr(scripted_run, "FOLDER", tmp_path / "kept")
    assert scripted_run.main() == 1
    said = capsys.readouterr().out
    assert "Activate the virtual" in said and "No run was kept" in said
    assert not (tmp_path / "kept").exists()


def test_no_run_is_kept_when_one_run_has_a_problem(
    monkeypatch, tmp_path, capsys
) -> None:
    made: list[str] = []

    def fake_run(spec: dict[str, Any], work: Path) -> dict[str, Any]:
        made.append(spec["name"])
        failed = spec["name"] == "both_servers"
        return made_up_run(spec["name"], "failed" if failed else "connected")

    clean_terminal(monkeypatch)
    monkeypatch.setattr(scripted_run, "python_of_the_path", lambda: sys.prefix)
    monkeypatch.setattr(scripted_run, "make_run", fake_run)
    monkeypatch.setattr(scripted_run, "FOLDER", tmp_path / "kept")
    assert scripted_run.main() == 1
    # the run after the problem is not made, and no earlier run is kept
    assert made == ["new_clone", "token_not_set", "both_servers"]
    assert "No run was kept" in capsys.readouterr().out
    assert not (tmp_path / "kept").exists()

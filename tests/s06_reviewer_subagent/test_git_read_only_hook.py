"""The hook script, started the way Claude Code starts it."""

import json
import subprocess
import sys
from types import ModuleType

import pytest

from eshopclaude.s06_reviewer_subagent.subagent_files import HOOK_SCRIPT

MAY_RUN = [
    "git status",
    "git status --short",
    "git diff",
    "git diff HEAD~1 -- src",
    "git log --oneline -5",
    "git   log",
    "git log --format=%h",
    "git diff HEAD^ HEAD -- src/eshopclaude/shop_data.py",
    "git log --since=2.weeks --author=mehmet@example.com",
]
BLOCKED = [
    "git branch --show-current",
    "git push",
    "git commit -m fix",
    "git -C .. status",
    "git",
    "gitstatus",
    "git statusx",
    "/usr/bin/git status",
    "GIT_DIR=other git status",
    "echo hello",
    "",
    "git status; git push",
    "git status && git push",
    "git status & git push",
    "git log | head",
    "git diff > out.txt",
    "git diff < in.txt",
    "git status `id`",
    "git log $(id)",
    "git status\ngit push",
    "git status\rgit push",
    "git log --output=out.txt",
    "git diff --output out.txt",
    "git log {--output=out.txt,-1}",
    "git log -1 --outpu{t,t}=out.txt",
    "git diff '--output=out.txt'",
    'git diff "--output" out.txt',
    "git diff --output\\=out.txt",
    "git diff *",
    "git log --format='%h %s'",
    'git diff -- "a b.py"',
    "git status # a comment",
    "git diff \\",
]
BAD_INPUT = [
    "this is not JSON",
    "{}",
    "[]",
    '{"tool_input": {}}',
    '{"tool_input": {"command": 5}}',
    '{"tool_input": "git status"}',
]


def start_hook(text: str) -> subprocess.CompletedProcess:
    """Start the script with a text on its standard input."""
    return subprocess.run(
        [sys.executable, "-B", str(HOOK_SCRIPT)],
        input=text,
        capture_output=True,
        text=True,
        timeout=30,
    )


def bash_call(command: str) -> str:
    """The input of a hook before a Bash call, as Claude Code sends it."""
    call = {
        "hook_event_name": "PreToolUse",
        "tool_name": "Bash",
        "tool_input": {"command": command},
    }
    return json.dumps(call)


@pytest.mark.parametrize("command", MAY_RUN)
def test_three_git_commands_may_run(command: str) -> None:
    done = start_hook(bash_call(command))
    assert done.returncode == 0
    assert done.stderr == "" and done.stdout == ""


@pytest.mark.parametrize("command", BLOCKED)
def test_every_other_command_is_blocked_with_exit_code_2(
    command: str,
) -> None:
    done = start_hook(bash_call(command))
    assert done.returncode == 2
    assert done.stderr.startswith("Blocked: ")
    assert done.stdout == ""


@pytest.mark.parametrize("text", BAD_INPUT)
def test_an_input_that_cannot_be_read_is_blocked(text: str) -> None:
    done = start_hook(text)
    assert done.returncode == 2
    assert done.stderr.startswith("Blocked: ")


def test_reason_names_what_is_wrong(hook_module: ModuleType) -> None:
    reason = hook_module.reason_to_block
    assert reason("git log --oneline -1") is None
    assert "git status, git diff and git log" in reason("git push")
    assert "one plain git command" in reason("git status && git push")
    assert "one plain git command" in reason("git diff *")
    assert "--output" in reason("git log --output=out.txt")


def test_allowed_list_is_three_commands(hook_module: ModuleType) -> None:
    assert sorted(hook_module.ALLOWED) == ["diff", "log", "status"]

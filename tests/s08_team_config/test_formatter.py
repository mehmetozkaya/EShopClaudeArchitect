"""The formatter of the hook: run as Claude Code runs it."""

import json
import subprocess
import sys
from pathlib import Path

from eshopclaude.s08_team_config.instruction_files import TEAM_FOLDER

SCRIPT = TEAM_FOLDER / ".claude" / "hooks" / "format_after_edit.py"


def run_hook(event: object) -> subprocess.CompletedProcess:
    data = event if isinstance(event, str) else json.dumps(event)
    return subprocess.run(
        [sys.executable, str(SCRIPT)],
        input=data,
        capture_output=True,
        encoding="utf-8",
        timeout=30,
    )


def write_event(path: Path) -> dict:
    return {
        "hook_event_name": "PostToolUse",
        "tool_name": "Write",
        "tool_input": {"file_path": str(path), "content": "..."},
    }


def test_the_formatter_removes_spaces_at_the_line_ends(tmp_path: Path) -> None:
    path = tmp_path / "notes.md"
    path.write_bytes(b"One.\t\nTwo.   \nThree.\n\n\n")
    done = run_hook(write_event(path))
    assert done.returncode == 0
    assert path.read_bytes() == b"One.\nTwo.\nThree.\n"


def test_the_formatter_keeps_windows_line_ends(tmp_path: Path) -> None:
    path = tmp_path / "orders.py"
    path.write_bytes(b"a = 1  \r\nb = 2\r\n\r\n")
    assert run_hook(write_event(path)).returncode == 0
    assert path.read_bytes() == b"a = 1\r\nb = 2\r\n"


def test_the_formatter_leaves_a_clean_file_alone(tmp_path: Path) -> None:
    path = tmp_path / "clean.md"
    path.write_bytes(b"Clean.\n")
    before = path.stat().st_mtime_ns
    assert run_hook(write_event(path)).returncode == 0
    assert path.stat().st_mtime_ns == before


def test_the_formatter_does_not_touch_another_kind_of_file(
    tmp_path: Path,
) -> None:
    path = tmp_path / "logo.svg"
    path.write_bytes(b"<svg>  \n")
    assert run_hook(write_event(path)).returncode == 0
    assert path.read_bytes() == b"<svg>  \n"


def test_a_file_that_is_not_there_is_nothing_to_do(tmp_path: Path) -> None:
    done = run_hook(write_event(tmp_path / "gone.md"))
    assert done.returncode == 0


def test_an_input_that_it_cannot_read_is_a_failure() -> None:
    done = run_hook("not json")
    assert done.returncode == 1
    assert "The formatter could not read its input" in done.stderr

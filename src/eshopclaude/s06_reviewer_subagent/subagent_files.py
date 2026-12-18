"""Read the subagent files of this repository.

A subagent of Claude Code is one Markdown file in .claude/agents/.
Its head stands between two lines of three dashes: the name, the
description, the tools line and, in one of our files, a hook.
Its body is the system prompt of the subagent.

This reader is for the tests and for the scripted run. It reads only
the fields of the head that stand on one line. Claude Code itself
reads the whole file.
"""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
AGENTS_FOLDER = ROOT / ".claude" / "agents"
HOOK_SCRIPT = ROOT / ".claude" / "hooks" / "git_read_only.py"
WRONG_EXAMPLE = Path(__file__).parent / "wrong_example"
REVIEWER = "tool-design-reviewer"
CHANGE_READER = "change-reader"
SPECIFIER = "git-reader-specifier"  # the wrong example
WRITING_TOOLS = ("Write", "Edit", "Bash")


def file_of(name: str) -> Path:
    """The file of one subagent. The wrong example is not loaded."""
    folder = WRONG_EXAMPLE if name == SPECIFIER else AGENTS_FOLDER
    return folder / f"{name}.md"


def split_file(name: str) -> tuple[str, str]:
    """The head and the body of one subagent file, as text."""
    text = file_of(name).read_text(encoding="utf-8")
    before, head, body = text.split("---\n", 2)
    if before != "":
        raise ValueError(f"{name}.md must start with a line of ---")
    return head, body.strip() + "\n"


def flat_fields(name: str) -> dict[str, str]:
    """The fields of the head that stand on one line."""
    fields = {}
    for line in split_file(name)[0].splitlines():
        if line.startswith((" ", "\t", "#")) or ":" not in line:
            continue
        key, value = line.split(":", 1)
        fields[key.strip()] = value.strip()
    return fields


def tools_of(name: str) -> list[str]:
    """The entries of the tools line, in their order."""
    line = flat_fields(name).get("tools", "")
    return [entry.strip() for entry in line.split(",") if entry.strip()]


def first_body_line(name: str) -> str:
    """The first line of the system prompt of a subagent."""
    return split_file(name)[1].splitlines()[0]

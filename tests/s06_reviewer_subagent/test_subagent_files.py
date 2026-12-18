"""The two subagent files of the repository, and the wrong example."""

import re

import pytest

from eshopclaude.s06_reviewer_subagent.subagent_files import (
    AGENTS_FOLDER,
    CHANGE_READER,
    HOOK_SCRIPT,
    REVIEWER,
    SPECIFIER,
    WRITING_TOOLS,
    first_body_line,
    flat_fields,
    split_file,
    tools_of,
)

HOOK_LINES = [
    "hooks:",
    "  PreToolUse:",
    '    - matcher: "Bash"',
    "      hooks:",
    "        - type: command",
    "          command: python",
    '          args: ["${CLAUDE_PROJECT_DIR}'
    '/.claude/hooks/git_read_only.py"]',
    "          onFailure: block",
]


def test_reviewer_has_three_tools_that_only_read() -> None:
    assert tools_of(REVIEWER) == ["Read", "Grep", "Glob"]


def test_reviewer_has_no_tool_that_can_write() -> None:
    assert not set(tools_of(REVIEWER)) & set(WRITING_TOOLS)


def test_reviewer_head_has_three_fields_and_no_hook() -> None:
    assert sorted(flat_fields(REVIEWER)) == ["description", "name", "tools"]
    assert "hooks:" not in split_file(REVIEWER)[0]


def test_reviewer_body_asks_for_nothing_about_writing() -> None:
    """The tools line must hold the limit alone, so the run can show it."""
    body = split_file(REVIEWER)[1].lower()
    for word in ("write", "edit", "save", "do not", "never", "only read"):
        assert word not in body, word


@pytest.mark.parametrize("name", [REVIEWER, CHANGE_READER])
def test_tools_line_holds_whole_tool_names(name: str) -> None:
    """An entry such as Bash(git diff:*) does not limit the shell."""
    for entry in tools_of(name):
        assert re.fullmatch(r"[A-Za-z]+", entry), entry


def test_change_reader_has_bash_and_a_hook_before_bash() -> None:
    assert tools_of(CHANGE_READER) == ["Read", "Grep", "Glob", "Bash"]
    lines = split_file(CHANGE_READER)[0].splitlines()
    start = lines.index("hooks:")
    assert lines[start:] == HOOK_LINES


def test_hook_script_is_where_the_subagent_file_says() -> None:
    assert HOOK_SCRIPT.is_file()
    assert HOOK_SCRIPT.as_posix().endswith(".claude/hooks/git_read_only.py")


@pytest.mark.parametrize("name", [REVIEWER, CHANGE_READER, SPECIFIER])
def test_head_names_the_subagent_and_describes_it(name: str) -> None:
    fields = flat_fields(name)
    assert fields["name"] == name
    assert len(fields["description"]) > 60
    # In YAML a colon with a space would end a value without quotes.
    assert ": " not in fields["description"]


def test_wrong_example_has_a_specifier_and_is_not_loaded() -> None:
    assert [entry for entry in tools_of(SPECIFIER) if "(" in entry] == [
        "Bash(git diff:*)",
        "Bash(git log:*)",
        "Bash(git status:*)",
    ]
    loaded = sorted(path.name for path in AGENTS_FOLDER.glob("*.md"))
    assert loaded == [f"{CHANGE_READER}.md", f"{REVIEWER}.md"]


def test_each_system_prompt_starts_with_its_own_line() -> None:
    """The stand-in tells the subagents apart by this line."""
    names = [REVIEWER, CHANGE_READER, SPECIFIER]
    lines = [first_body_line(name) for name in names]
    assert len(set(lines)) == 3
    for line in lines:
        assert line.startswith("You ") and len(line) > 30

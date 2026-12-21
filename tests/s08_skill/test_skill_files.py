"""The project skill and the command file of the team, and their check."""

import shutil
from pathlib import Path

import pytest

from eshopclaude.s08_skill.skill_files import (
    GUIDE_FIELDS,
    check_skills,
    command_files,
    report,
    skill_files,
    tools_of,
)
from eshopclaude.s08_team_config.instruction_files import (
    TEAM_FOLDER,
    check_team_setup,
    read_frontmatter,
)

SKILL = TEAM_FOLDER / ".claude" / "skills" / "service-map" / "SKILL.md"
COMMAND = TEAM_FOLDER / ".claude" / "commands" / "service-summary.md"


@pytest.fixture
def team(tmp_path: Path) -> Path:
    copy = tmp_path / "team"
    shutil.copytree(TEAM_FOLDER, copy)
    return copy


def fields_of(path: Path) -> dict:
    return read_frontmatter(path.read_text(encoding="utf-8"))[0]


def test_the_team_has_one_skill_and_one_command() -> None:
    assert skill_files(TEAM_FOLDER) == [SKILL]
    assert command_files(TEAM_FOLDER) == [COMMAND]


def test_the_skill_has_the_three_fields_of_the_guide() -> None:
    fields = fields_of(SKILL)
    assert all(field in fields for field in GUIDE_FIELDS)
    assert fields["context"] == "fork"
    assert fields["argument-hint"] == "[service-name]"


def test_the_skill_may_read_and_must_not_change_a_file() -> None:
    fields = fields_of(SKILL)
    assert tools_of(fields["allowed-tools"]) == ["Read", "Grep", "Glob"]
    assert tools_of(fields["disallowed-tools"]) == ["Write", "Edit", "Bash"]


def test_the_skill_says_what_it_does_first() -> None:
    description = fields_of(SKILL)["description"]
    assert description.startswith("Maps one service of the shop")
    assert "Use it when" in description


def test_the_text_of_the_skill_is_a_task_with_the_argument() -> None:
    _, body = read_frontmatter(SKILL.read_text(encoding="utf-8"))
    assert "Map the $ARGUMENTS service" in body
    assert "Do not change any file." in body


def test_the_command_is_the_older_form_and_runs_inline() -> None:
    fields = fields_of(COMMAND)
    assert set(fields) == {"description", "argument-hint"}
    assert "context" not in fields


def test_the_check_finds_nothing() -> None:
    assert check_skills() == []
    assert check_team_setup() == []


def test_tools_of_reads_both_forms() -> None:
    assert tools_of("Read Grep, Glob") == ["Read", "Grep", "Glob"]
    assert tools_of(["Read", "Bash(git *)"]) == ["Read", "Bash(git *)"]


def test_the_report_names_each_field_and_its_meaning() -> None:
    text = report()
    assert "Skill /service-map: .claude/skills/service-map/SKILL.md" in text
    assert "  context: fork" in text
    assert "the guide: the tools that the skill may use; today:" in text
    assert "Command /service-summary: " in text
    assert text.endswith("Findings: 0")


def replace(path: Path, old: str, new: str) -> None:
    path.write_text(path.read_text(encoding="utf-8").replace(old, new))


def test_the_check_finds_a_field_with_a_wrong_name(team: Path) -> None:
    path = team / SKILL.relative_to(TEAM_FOLDER)
    replace(path, "\nallowed-tools:", "\nallowed_tools:")
    [finding] = check_skills(team)
    assert "Claude Code ignores the field allowed_tools" in finding


def test_the_check_finds_an_unquoted_hint(team: Path) -> None:
    path = team / SKILL.relative_to(TEAM_FOLDER)
    replace(path, '"[service-name]"', "[service-name]")
    [finding] = check_skills(team)
    assert "The skill would load with no field set" in finding


def test_the_check_finds_a_hint_without_an_argument(team: Path) -> None:
    path = team / SKILL.relative_to(TEAM_FOLDER)
    replace(path, "the $ARGUMENTS service", "the service")
    [finding] = check_skills(team)
    assert "an argument-hint, and no $ARGUMENTS" in finding


def test_the_check_finds_a_tool_allowed_and_disallowed(team: Path) -> None:
    path = team / SKILL.relative_to(TEAM_FOLDER)
    replace(path, "allowed-tools: Read Grep Glob", "allowed-tools: Read Edit")
    [finding] = check_skills(team)
    assert "allowed and disallowed at once: Edit" in finding


def test_the_check_finds_a_command_with_the_name_of_a_skill(
    team: Path,
) -> None:
    source = team / COMMAND.relative_to(TEAM_FOLDER)
    shutil.copy(source, source.with_name("service-map.md"))
    [finding] = check_skills(team)
    assert "a skill has the same name, and the skill runs" in finding


def test_the_check_finds_a_field_that_a_command_lacks(team: Path) -> None:
    path = team / COMMAND.relative_to(TEAM_FOLDER)
    replace(path, "---\ndescription:", "---\nname: summary\ndescription:")
    [finding] = check_skills(team)
    assert "a command file has no field name" in finding

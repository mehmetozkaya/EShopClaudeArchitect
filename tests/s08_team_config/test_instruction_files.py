"""The instruction and settings files of the team, and their check."""

import json
import shutil
from pathlib import Path

import pytest

from eshopclaude.s08_team_config.instruction_files import (
    ROOT,
    SETTINGS,
    TEAM_FOLDER,
    FrontmatterError,
    check_team_setup,
    claude_files,
    import_target,
    imports_of,
    read_frontmatter,
    report,
    rule_files,
    when_it_loads,
)
from eshopclaude.s08_team_config.scripted_run import heading_of

FORMATTER = "${CLAUDE_PROJECT_DIR}/.claude/hooks/format_after_edit.py"


@pytest.fixture
def team(tmp_path: Path) -> Path:
    """A copy of the team folder, for a check that finds a fault."""
    copy = tmp_path / "team"
    shutil.copytree(TEAM_FOLDER, copy)
    return copy


def names(paths: list[Path]) -> list[str]:
    return [path.relative_to(TEAM_FOLDER).as_posix() for path in paths]


def settings() -> dict:
    return json.loads((TEAM_FOLDER / SETTINGS).read_text(encoding="utf-8"))


def test_the_team_has_three_claude_files_root_first() -> None:
    assert names(claude_files(TEAM_FOLDER)) == [
        "CLAUDE.md",
        "services/catalog/CLAUDE.md",
        "services/ordering/CLAUDE.md",
    ]


def test_the_team_has_three_topic_rules_without_paths() -> None:
    topics = [".claude/rules/api-conventions.md",
              ".claude/rules/deployment.md", ".claude/rules/security.md"]
    rules = [path for path in rule_files(TEAM_FOLDER)
             if names([path])[0] in topics]
    assert names(rules) == topics
    for path in rules:
        fields, _ = read_frontmatter(path.read_text(encoding="utf-8"))
        assert "paths" not in fields


def test_the_check_finds_nothing_in_the_files_of_the_team() -> None:
    assert check_team_setup() == []


def test_each_service_imports_only_its_own_standards_file() -> None:
    ordering = TEAM_FOLDER / "services" / "ordering" / "CLAUDE.md"
    catalog = TEAM_FOLDER / "services" / "catalog" / "CLAUDE.md"
    imported = {
        path: [
            import_target(path, one).relative_to(TEAM_FOLDER).as_posix()
            for one in imports_of(path.read_text(encoding="utf-8"))
        ]
        for path in (ordering, catalog)
    }
    assert imported[ordering] == ["docs/standards/payments.md"]
    assert imported[catalog] == ["docs/standards/catalog-data.md"]


def test_the_root_file_imports_nothing_and_is_short() -> None:
    text = (TEAM_FOLDER / "CLAUDE.md").read_text(encoding="utf-8")
    assert imports_of(text) == []
    assert len(text.splitlines()) <= 10


def test_an_import_is_not_read_inside_code_or_in_an_address() -> None:
    text = (
        "See @docs/a.md and `@docs/b.md` and mail team@shop.example.\n"
        "```\n@docs/c.md\n```\n"
    )
    assert imports_of(text) == ["docs/a.md"]


def test_an_import_resolves_relative_to_the_file_that_holds_it() -> None:
    holder = TEAM_FOLDER / "services" / "ordering" / "CLAUDE.md"
    target = import_target(holder, "../../docs/standards/payments.md")
    assert target == TEAM_FOLDER / "docs" / "standards" / "payments.md"


def test_every_instruction_file_has_its_own_first_heading() -> None:
    files = claude_files(TEAM_FOLDER) + rule_files(TEAM_FOLDER)
    files += sorted((TEAM_FOLDER / "docs" / "standards").glob("*.md"))
    headings = [heading_of(path) for path in files]
    assert all(heading.startswith("# ") for heading in headings)
    assert len(set(headings)) == len(headings)


def test_the_settings_deny_reading_env_and_secrets() -> None:
    rules = settings()["permissions"]
    assert rules["deny"] == ["Read(./.env)", "Read(./secrets/**)"]
    # an allow rule of a repository grants more: the team has none
    assert "allow" not in rules


def test_the_hook_runs_the_formatter_after_every_edit() -> None:
    hooks = settings()["hooks"]
    assert list(hooks) == ["PostToolUse"]
    [group] = hooks["PostToolUse"]
    assert group["matcher"] == "Edit|Write"
    [handler] = group["hooks"]
    assert handler == {
        "type": "command",
        "command": "python",
        "args": [FORMATTER],
        "onFailure": "block",
    }
    script = FORMATTER.replace("${CLAUDE_PROJECT_DIR}/", "")
    assert (TEAM_FOLDER / script).is_file()


def test_git_keeps_the_local_files_of_one_developer_out() -> None:
    lines = (ROOT / ".gitignore").read_text(encoding="utf-8").splitlines()
    assert "CLAUDE.local.md" in lines
    assert "team-setup/.claude/settings.local.json" in lines


def test_when_each_file_loads() -> None:
    assert when_it_loads(TEAM_FOLDER / "CLAUDE.md", TEAM_FOLDER) == (
        "at launch"
    )
    ordering = TEAM_FOLDER / "services" / "ordering" / "CLAUDE.md"
    assert when_it_loads(ordering, TEAM_FOLDER) == (
        "when Claude works in services/ordering/"
    )
    rule = TEAM_FOLDER / ".claude" / "rules" / "security.md"
    assert when_it_loads(rule, TEAM_FOLDER) == "at launch"


def test_the_report_names_the_settings_and_no_finding() -> None:
    text = report()
    assert "  services/ordering/CLAUDE.md: when Claude works in " in text
    assert "    imports docs/standards/payments.md: with this file" in text
    assert "  deny Read(./.env)" in text
    assert (
        "  hook PostToolUse Edit|Write: format_after_edit.py, onFailure "
        "block" in text
    )
    assert text.endswith("Findings: 0")


@pytest.mark.parametrize(
    ("text", "fields"),
    [
        ("# A rule\n", {}),
        ('---\npaths:\n  - "src/**/*.py"\n---\n# A\n', {
            "paths": ["src/**/*.py"]}),
        ('---\npaths: ["terraform/**/*"]\n---\n', {
            "paths": ["terraform/**/*"]}),
        ("---\ncontext: fork\n---\n", {"context": "fork"}),
        ('---\nargument-hint: "[service]"\n---\n', {
            "argument-hint": "[service]"}),
    ],
)
def test_the_frontmatter_of_the_team_form_is_read(
    text: str, fields: dict
) -> None:
    assert read_frontmatter(text)[0] == fields


@pytest.mark.parametrize(
    "text",
    [
        "---\npaths:\n  - **/tests/**/*.py\n---\n",  # a YAML alias
        "---\npaths:\n  - 'src/*'\n---\n",
        "---\npaths:\n  - \"src/*\"\n",  # no closing line
        "---\nargument-hint: [service]\n---\n",  # a YAML list
        "---\ndescription: Use it: now\n---\n",
        "---\npaths: [src/*]\n---\n",
        "---\ncontext: fork\ncontext: fork\n---\n",
        "---\n  - \"src/*\"\n---\n",
    ],
)
def test_a_frontmatter_outside_the_team_form_is_refused(text: str) -> None:
    with pytest.raises(FrontmatterError):
        read_frontmatter(text)


def test_the_check_finds_a_missing_import(team: Path) -> None:
    path = team / "services" / "catalog" / "CLAUDE.md"
    text = path.read_text(encoding="utf-8")
    path.write_text(text.replace("catalog-data.md", "catalog.md"))
    [finding] = check_team_setup(team)
    assert "@../../docs/standards/catalog.md is not a file" in finding


def test_the_check_finds_an_import_outside_the_repository(
    team: Path,
) -> None:
    path = team / "CLAUDE.md"
    path.write_text(path.read_text() + "- Mine: @~/.claude/my-notes.md\n")
    [finding] = check_team_setup(team)
    assert "is outside the repository: a teammate does not have it" in (
        finding
    )


def chain_of_imports(team: Path, hops: int) -> None:
    """CLAUDE.md imports hop1.md, hop1.md imports hop2.md, and so on."""
    folder = team / "docs" / "standards"
    for number in range(1, hops + 1):
        target = f"@hop{number + 1}.md" if number < hops else ""
        (folder / f"hop{number}.md").write_text(f"# Hop {number}\n{target}\n")
    path = team / "CLAUDE.md"
    path.write_text(path.read_text() + "- @docs/standards/hop1.md\n")


def test_the_check_accepts_an_import_four_hops_deep(team: Path) -> None:
    chain_of_imports(team, 4)
    assert check_team_setup(team) == []


def test_the_check_finds_an_import_five_hops_deep(team: Path) -> None:
    chain_of_imports(team, 5)
    [finding] = check_team_setup(team)
    assert finding == (
        "docs/standards/hop4.md: @hop5.md is more than 4 hops deep"
    )


def test_the_check_finds_a_long_claude_file(team: Path) -> None:
    path = team / "services" / "ordering" / "CLAUDE.md"
    path.write_text(path.read_text() + "- one more line\n" * 40)
    [finding] = check_team_setup(team)
    assert finding.startswith("services/ordering/CLAUDE.md: ")
    assert "more than 40" in finding


def test_the_check_finds_an_unquoted_pattern(team: Path) -> None:
    rule = team / ".claude" / "rules" / "testing.md"
    rule.write_text("---\npaths:\n  - **/*.py\n---\n# Rule: tests\n")
    [finding] = check_team_setup(team)
    assert "put the item in double quotes" in finding
    assert "Claude Code would load it in every session" in finding


def test_the_check_finds_a_field_that_a_rule_does_not_have(
    team: Path,
) -> None:
    rule = team / ".claude" / "rules" / "deployment.md"
    rule.write_text("---\ndescription: Deployment\n---\n# Rule: deploy\n")
    [finding] = check_team_setup(team)
    assert "the field description does nothing in a rule" in finding


def test_the_check_finds_a_pattern_that_matches_no_file(team: Path) -> None:
    rule = team / ".claude" / "rules" / "terraform.md"
    rule.write_text('---\npaths:\n  - "terraform/**/*"\n---\n# Rule: tf\n')
    [finding] = check_team_setup(team)
    assert "the pattern terraform/**/* matches no file" in finding


def test_the_check_finds_settings_that_are_not_json(team: Path) -> None:
    (team / SETTINGS).write_text('{"permissions": {"deny": [}')
    [finding] = check_team_setup(team)
    assert "not valid JSON" in finding


def test_the_check_finds_a_hook_script_that_is_missing(team: Path) -> None:
    (team / ".claude" / "hooks" / "format_after_edit.py").unlink()
    [finding] = check_team_setup(team)
    assert "the PostToolUse hook runs" in finding
    assert "which does not exist" in finding


def test_the_check_finds_a_rule_that_is_not_a_rule(team: Path) -> None:
    path = team / SETTINGS
    data = json.loads(path.read_text())
    data["permissions"]["deny"].append("read .env")
    path.write_text(json.dumps(data))
    [finding] = check_team_setup(team)
    assert "a bad rule: read .env" in finding

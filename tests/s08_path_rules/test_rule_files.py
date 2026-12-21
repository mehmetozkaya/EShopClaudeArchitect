"""The rule files with paths, and which file loads which rule."""

import shutil
from pathlib import Path

import pytest

from eshopclaude.s08_path_rules.rule_files import (
    EXAMPLES,
    glob_regex,
    matches,
    paths_of,
    report,
    rules_at_launch,
    rules_for,
)
from eshopclaude.s08_path_rules.scripted_run import WRONG
from eshopclaude.s08_team_config.instruction_files import (
    TEAM_FOLDER,
    check_team_setup,
    matching_files,
    rule_files,
)

RULES = TEAM_FOLDER / ".claude" / "rules"
TESTING = ".claude/rules/testing.md"
TOOLS = ".claude/rules/ordering-tools.md"


def test_two_rules_have_paths_and_three_load_in_every_session() -> None:
    assert paths_of(RULES / "testing.md") == ["**/tests/**/*.py"]
    assert paths_of(RULES / "ordering-tools.md") == [
        "services/ordering/tools/**"
    ]
    assert rules_at_launch() == [
        ".claude/rules/api-conventions.md",
        ".claude/rules/deployment.md",
        ".claude/rules/security.md",
    ]


def test_the_check_finds_nothing_in_the_files_of_the_team() -> None:
    assert check_team_setup() == []


def test_the_test_files_are_spread_over_two_services() -> None:
    found = matching_files(TEAM_FOLDER, "**/tests/**/*.py")
    folders = {path.relative_to(TEAM_FOLDER).parts[1] for path in found}
    assert folders == {"catalog", "ordering"}


@pytest.mark.parametrize(
    ("relative", "rules"),
    [
        ("services/catalog/tests/test_search.py", [TESTING]),
        ("services/ordering/tests/test_orders.py", [TESTING]),
        ("services/ordering/tools/refund_tool.py", [TOOLS]),
        ("services/ordering/README.md", []),
        ("services/catalog/README.md", []),
    ],
)
def test_which_rule_a_file_loads(relative: str, rules: list[str]) -> None:
    assert (TEAM_FOLDER / relative).is_file()
    assert rules_for(relative) == rules


@pytest.mark.parametrize(
    ("pattern", "relative", "result"),
    [
        # the two examples of the exam guide
        ("**/*.test.tsx", "src/components/Button.test.tsx", True),
        ("**/*.test.tsx", "Button.test.tsx", True),
        ("**/*.test.tsx", "src/components/Button.tsx", False),
        ("terraform/**/*", "terraform/main.tf", True),
        ("terraform/**/*", "terraform/modules/vpc/main.tf", True),
        ("terraform/**/*", "infra/terraform/main.tf", False),
        # the patterns of the team
        ("**/tests/**/*.py", "services/catalog/tests/test_search.py", True),
        ("**/tests/**/*.py", "services/catalog/test_search.py", False),
        ("services/ordering/tools/**", "services/ordering/tools/a.py", True),
        ("services/ordering/tools/**", "services/catalog/tools/a.py", False),
        ("src/*.py", "src/a/b.py", False),
        ("src/?.py", "src/a.py", True),
    ],
)
def test_a_pattern_matches_as_a_glob(
    pattern: str, relative: str, result: bool
) -> None:
    assert matches(pattern, relative) is result


def test_a_dot_in_a_pattern_is_a_dot() -> None:
    assert glob_regex("*.md").fullmatch("readme_md") is None


def test_the_report_names_the_rules_of_each_example() -> None:
    text = report(EXAMPLES)
    assert text.splitlines()[1:] == [
        "services/catalog/tests/test_search.py: .claude/rules/testing.md",
        "services/ordering/tests/test_orders.py: .claude/rules/testing.md",
        "services/ordering/tools/refund_tool.py: "
        ".claude/rules/ordering-tools.md",
        "services/ordering/README.md: no rule with paths",
    ]


def test_the_wrong_example_differs_only_in_the_quotes() -> None:
    right = (RULES / "testing.md").read_text(encoding="utf-8")
    wrong = WRONG.read_text(encoding="utf-8")
    assert wrong == right.replace('"**/tests/**/*.py"', "**/tests/**/*.py")
    assert wrong != right


def test_the_check_finds_the_wrong_example(tmp_path: Path) -> None:
    team = tmp_path / "team"
    shutil.copytree(TEAM_FOLDER, team)
    shutil.copy(WRONG, team / TESTING)
    [finding] = check_team_setup(team)
    assert finding.startswith(f"{TESTING}: line 3: put the item in double")
    assert finding.endswith("Claude Code would load it in every session")


def test_every_rule_file_is_found_also_in_a_subfolder(tmp_path: Path) -> None:
    team = tmp_path / "team"
    shutil.copytree(TEAM_FOLDER, team)
    (team / ".claude" / "rules" / "backend").mkdir()
    (team / ".claude" / "rules" / "backend" / "db.md").write_text("# Db\n")
    names = [p.relative_to(team).as_posix() for p in rule_files(team)]
    assert ".claude/rules/backend/db.md" in names

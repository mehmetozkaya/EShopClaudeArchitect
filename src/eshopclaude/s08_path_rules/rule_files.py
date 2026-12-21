"""Which rule files of the team load for one file.

Start it with: python -m eshopclaude.s08_path_rules.rule_files
or with the paths of files of the team folder after it. It prints the
rules that load at launch, and for each file the rules whose paths
match it. A pattern is relative to the folder of the team.
"""

import re
import sys
from pathlib import Path

from eshopclaude.s08_team_config.instruction_files import (
    RULES,
    TEAM_FOLDER,
    read_frontmatter,
    rule_files,
)

EXAMPLES = [
    "services/catalog/tests/test_search.py",
    "services/ordering/tests/test_orders.py",
    "services/ordering/tools/refund_tool.py",
    "services/ordering/README.md",
]


def glob_regex(pattern: str) -> re.Pattern[str]:
    """A glob pattern as a regular expression for one relative path.

    ** stands for any number of folders, * for any text inside one
    name, and ? for one sign. A pattern that ends with ** matches
    everything below its folder.
    """
    parts = []
    index = 0
    pattern = pattern.lstrip("/")
    while index < len(pattern):
        if pattern.startswith("**/", index):
            parts.append("(?:.*/)?")
            index += 3
        elif pattern.startswith("**", index):
            parts.append(".*")
            index += 2
        elif pattern[index] == "*":
            parts.append("[^/]*")
            index += 1
        elif pattern[index] == "?":
            parts.append("[^/]")
            index += 1
        else:
            parts.append(re.escape(pattern[index]))
            index += 1
    return re.compile("".join(parts))


def matches(pattern: str, relative: str) -> bool:
    """Does the pattern match this path of the team folder?"""
    return glob_regex(pattern).fullmatch(relative) is not None


def paths_of(path: Path) -> list[str]:
    """The patterns of one rule file: none for a rule of every session."""
    fields, _ = read_frontmatter(path.read_text(encoding="utf-8"))
    paths = fields.get("paths", [])
    return list(paths) if isinstance(paths, list) else [str(paths)]


def rules_at_launch(team: Path = TEAM_FOLDER) -> list[str]:
    """The rule files without paths: they load in every session."""
    return [
        path.relative_to(team).as_posix()
        for path in rule_files(team)
        if not paths_of(path)
    ]


def rules_for(relative: str, team: Path = TEAM_FOLDER) -> list[str]:
    """The rule files with paths that load when Claude opens this file."""
    return [
        path.relative_to(team).as_posix()
        for path in rule_files(team)
        if any(matches(one, relative) for one in paths_of(path))
    ]


def report(files: list[str], team: Path = TEAM_FOLDER) -> str:
    """The rules at launch, and the rules of each file."""
    launch = ", ".join(rules_at_launch(team))
    lines = [f"At launch, in every session: {launch}"]
    for relative in files:
        found = ", ".join(rules_for(relative, team)) or "no rule with paths"
        lines.append(f"{relative}: {found}")
    return "\n".join(lines)


def main(arguments: list[str]) -> int:
    print(f"The rule files of team-setup/{RULES.as_posix()}/, by path")
    print(report(arguments or EXAMPLES))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

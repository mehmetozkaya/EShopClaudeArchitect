"""A check of the skills and the command files of the team.

Start it with: python -m eshopclaude.s08_skill.skill_files
It prints each skill and each command file of the team folder, with
its fields and what each field does. Then the findings, or none.
"""

import re
import sys
from pathlib import Path

from eshopclaude.s08_team_config.instruction_files import (
    TEAM_FOLDER,
    FrontmatterError,
    read_frontmatter,
)

SKILLS = Path(".claude") / "skills"
COMMANDS = Path(".claude") / "commands"
GUIDE_FIELDS = ("context", "allowed-tools", "argument-hint")
# The fields of a skill in the documentation of Claude Code. Claude
# Code ignores another field, and says nothing.
KNOWN_FIELDS = {
    "name", "description", "when_to_use", "argument-hint", "arguments",
    "disable-model-invocation", "user-invocable", "allowed-tools",
    "disallowed-tools", "model", "effort", "context", "agent",
    "background", "hooks", "paths", "shell", "metadata", "license",
    "compatibility",
}
NOT_IN_A_COMMAND = ("name", "paths")
MAX_DESCRIPTION = 1536  # the listing cuts the description after this
WHAT_IT_DOES = {
    "context": (
        "fork: the skill runs in a subagent of its own, so its long "
        "output stays out of the main conversation"
    ),
    "allowed-tools": (
        "the guide: the tools that the skill may use; today: the tools "
        "that run without a question while the skill is active"
    ),
    "disallowed-tools": (
        "today: the tools whose calls Claude Code refuses while the "
        "skill is active"
    ),
    "argument-hint": "the hint that autocomplete shows for the argument",
    "description": "what the skill does, and when Claude should use it",
}


def tools_of(value: object) -> list[str]:
    """The tools of a field: a list, or names apart by space or comma."""
    if isinstance(value, list):
        return [str(one) for one in value]
    return [one for one in re.split(r"[\s,]+", str(value)) if one]


def skill_files(team: Path) -> list[Path]:
    """The SKILL.md of every skill folder of the team."""
    return sorted((team / SKILLS).glob("*/SKILL.md"))


def command_files(team: Path) -> list[Path]:
    """Every command file of the team."""
    return sorted((team / COMMANDS).rglob("*.md"))


def check_skill(path: Path, team: Path) -> list[str]:
    """The findings of one skill."""
    name = path.relative_to(team).as_posix()
    try:
        fields, body = read_frontmatter(path.read_text(encoding="utf-8"))
    except FrontmatterError as error:
        return [f"{name}: {error}. The skill would load with no field set"]
    findings = []
    for key in fields:
        if key not in KNOWN_FIELDS:
            findings.append(f"{name}: Claude Code ignores the field {key}")
    description = str(fields.get("description", ""))
    if not description:
        findings.append(f"{name}: no description: Claude cannot choose it")
    elif len(description) > MAX_DESCRIPTION:
        findings.append(f"{name}: the description is cut in the listing")
    if fields.get("context", "fork") != "fork":
        findings.append(f"{name}: context knows only the value fork")
    if "argument-hint" in fields and "$ARGUMENTS" not in body:
        findings.append(f"{name}: an argument-hint, and no $ARGUMENTS")
    allowed = set(tools_of(fields.get("allowed-tools", "")))
    blocked = set(tools_of(fields.get("disallowed-tools", "")))
    if allowed & blocked:
        both = ", ".join(sorted(allowed & blocked))
        findings.append(f"{name}: allowed and disallowed at once: {both}")
    if fields.get("context") == "fork" and not body.strip():
        findings.append(f"{name}: a forked skill needs a task in its text")
    return findings


def check_command(path: Path, team: Path) -> list[str]:
    """The findings of one command file."""
    name = path.relative_to(team).as_posix()
    try:
        fields, body = read_frontmatter(path.read_text(encoding="utf-8"))
    except FrontmatterError as error:
        return [f"{name}: {error}"]
    findings = []
    for key in NOT_IN_A_COMMAND:
        if key in fields:
            findings.append(f"{name}: a command file has no field {key}")
    if not fields.get("description"):
        findings.append(f"{name}: no description")
    if (team / SKILLS / path.stem / "SKILL.md").is_file():
        findings.append(
            f"{name}: a skill has the same name, and the skill runs"
        )
    if "argument-hint" in fields and "$ARGUMENTS" not in body:
        findings.append(f"{name}: an argument-hint, and no $ARGUMENTS")
    return findings


def check_skills(team: Path = TEAM_FOLDER) -> list[str]:
    """Every finding of the skills and command files, or none."""
    team = team.resolve()
    findings: list[str] = []
    for path in skill_files(team):
        findings.extend(check_skill(path, team))
    for path in command_files(team):
        findings.extend(check_command(path, team))
    return findings


def report(team: Path = TEAM_FOLDER) -> str:
    """The skills and commands of the team, and the findings."""
    team = team.resolve()
    lines = []
    for path in skill_files(team):
        fields, _ = read_frontmatter(path.read_text(encoding="utf-8"))
        where = path.relative_to(team).as_posix()
        lines.append(f"Skill /{path.parent.name}: {where}")
        for key, value in fields.items():
            meaning = WHAT_IT_DOES.get(key, "")
            lines.append(f"  {key}: {value}")
            if meaning and key != "description":
                lines.append(f"    {meaning}")
    for path in command_files(team):
        fields, _ = read_frontmatter(path.read_text(encoding="utf-8"))
        where = path.relative_to(team).as_posix()
        lines.append(f"Command /{path.stem}: {where}, the older form")
        for key, value in fields.items():
            lines.append(f"  {key}: {value}")
    findings = check_skills(team)
    lines.append(f"Findings: {len(findings)}")
    lines.extend(f"  {finding}" for finding in findings)
    return "\n".join(lines)


def main() -> int:
    print(report())
    return 1 if check_skills() else 0


if __name__ == "__main__":
    sys.exit(main())

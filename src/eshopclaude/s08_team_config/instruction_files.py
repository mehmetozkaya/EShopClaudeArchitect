"""A check of the instruction and settings files of the team.

Start it with: python -m eshopclaude.s08_team_config.instruction_files
It reads the folder team-setup and prints each file of the team: when
Claude Code loads it, and who enforces it. Then it prints the findings
of the check, or "no finding".

The check looks at the files only. It cannot prove what Claude Code
does with them: the scripted runs of this example show that.
"""

import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
TEAM_FOLDER = ROOT / "team-setup"
RULES = Path(".claude") / "rules"
SETTINGS = Path(".claude") / "settings.json"
MAX_LINES = 40  # our team rule: a CLAUDE.md is short
MAX_HOPS = 4  # Claude Code follows imports four hops deep
PROJECT_DIR = "${CLAUDE_PROJECT_DIR}/"
# @ and a path, but not inside a word, such as an email address
IMPORT = re.compile(r"(?<![\w@])@([^\s`]+)")
FENCE = re.compile(r"^```.*?^```", re.MULTILINE | re.DOTALL)
CODE_SPAN = re.compile(r"`[^`\n]*`")
RULE = re.compile(r"^[A-Za-z][A-Za-z0-9_]*(\(.+\))?$")
# A plain YAML value must not start with one of these signs.
YAML_SIGNS = "-?:,[]{}#&*!|>'\"%@`"


class FrontmatterError(ValueError):
    """The frontmatter of a file is not in the form of the team."""


def imports_of(text: str) -> list[str]:
    """The imports of a CLAUDE.md, as Claude Code reads them.

    Claude Code skips code blocks and code spans, so a path in
    backticks is only text.
    """
    text = CODE_SPAN.sub("", FENCE.sub("", text))
    return IMPORT.findall(text)


def import_target(holder: Path, reference: str) -> Path:
    """The file of one import: relative to the file that holds it."""
    if reference.startswith("~/"):
        return Path.home() / reference[2:]
    return (holder.parent / reference).resolve()


def plain_value(value: str, where: str) -> str | list[str]:
    """One value of the frontmatter: a string, or a list of strings.

    A list on one line is the form of the exam guide:
    paths: ["terraform/**/*"]
    """
    if len(value) >= 2 and value[0] == value[-1] and value[0] in "\"'":
        return value[1:-1]
    if value.startswith("[") and value.endswith("]"):
        items = [item.strip() for item in value[1:-1].split(",")]
        if all(len(i) >= 2 and i[0] == i[-1] == '"' for i in items):
            return [item[1:-1] for item in items]
        raise FrontmatterError(f"{where}: put each item in double quotes")
    if value[0] in YAML_SIGNS or ": " in value or " #" in value:
        raise FrontmatterError(
            f"{where}: put the value in double quotes: {value}"
        )
    return value


def read_frontmatter(text: str) -> tuple[dict[str, object], str]:
    """The fields of the frontmatter, and the text after it.

    The team writes frontmatter in one small form: a field with one
    value on its line, or a field with a list, one quoted item per
    line. The check accepts nothing else, so whatever it accepts is
    also valid YAML.
    """
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return {}, text
    try:
        end = lines.index("---", 1)
    except ValueError:
        raise FrontmatterError("the frontmatter has no closing ---")
    fields: dict[str, object] = {}
    key = None
    for number, line in enumerate(lines[1:end], start=2):
        where = f"line {number}"
        if not line.strip():
            continue
        if line.startswith("  - "):
            if key is None or not isinstance(fields[key], list):
                raise FrontmatterError(f"{where}: a list item with no field")
            item = line[4:].strip()
            if not (len(item) >= 2 and item[0] == item[-1] == '"'):
                raise FrontmatterError(
                    f"{where}: put the item in double quotes: {item}"
                )
            fields[key].append(item[1:-1])  # type: ignore[union-attr]
            continue
        match = re.fullmatch(r"([a-z][a-z_-]*):(?: (.*))?", line)
        if not match:
            raise FrontmatterError(f"{where}: not a field: {line}")
        key, value = match.group(1), (match.group(2) or "").strip()
        if key in fields:
            raise FrontmatterError(f"{where}: the field {key} comes twice")
        fields[key] = plain_value(value, where) if value else []
    return fields, "\n".join(lines[end + 1:])


def claude_files(team: Path) -> list[Path]:
    """Every CLAUDE.md of the team, the root file first."""
    found = sorted(team.rglob("CLAUDE.md"))
    return sorted(found, key=lambda path: len(path.parts))


def rule_files(team: Path) -> list[Path]:
    """Every rule file of the team: Claude Code reads them all."""
    return sorted((team / RULES).rglob("*.md"))


def matching_files(team: Path, pattern: str) -> list[Path]:
    """The files and folders of the team that a pattern matches."""
    return sorted(team.glob(pattern.lstrip("/")))


def check_imports(path: Path, team: Path, hops: int = 1) -> list[str]:
    """The findings of the imports of one file, and of their imports."""
    findings: list[str] = []
    name = path.relative_to(team).as_posix()
    for reference in imports_of(path.read_text(encoding="utf-8")):
        target = import_target(path, reference)
        if not target.is_relative_to(team):
            findings.append(
                f"{name}: @{reference} is outside the repository: a "
                "teammate does not have it"
            )
        elif not target.is_file():
            findings.append(f"{name}: @{reference} is not a file")
        elif hops > MAX_HOPS:
            findings.append(
                f"{name}: @{reference} is more than {MAX_HOPS} hops deep"
            )
        else:
            findings.extend(check_imports(target, team, hops + 1))
    return findings


def check_claude_files(team: Path) -> list[str]:
    """The findings of the CLAUDE.md files and of their imports."""
    findings: list[str] = []
    for path in claude_files(team):
        name = path.relative_to(team).as_posix()
        lines = path.read_text(encoding="utf-8").splitlines()
        if len(lines) > MAX_LINES:
            findings.append(
                f"{name}: {len(lines)} lines, more than {MAX_LINES}"
            )
        findings.extend(check_imports(path, team))
    return findings


def check_rules(team: Path) -> list[str]:
    """The findings of the rule files: their frontmatter."""
    findings: list[str] = []
    for path in rule_files(team):
        name = path.relative_to(team).as_posix()
        try:
            fields, _ = read_frontmatter(path.read_text(encoding="utf-8"))
        except FrontmatterError as error:
            findings.append(
                f"{name}: {error}. Claude Code would load it in every "
                "session"
            )
            continue
        for key in fields:
            if key != "paths":
                findings.append(
                    f"{name}: the field {key} does nothing in a rule"
                )
        if "paths" not in fields:
            continue
        paths = fields["paths"]
        if not isinstance(paths, list) or not paths:
            findings.append(f"{name}: paths needs a list of patterns")
            continue
        for pattern in paths:
            if not matching_files(team, pattern):
                findings.append(
                    f"{name}: the pattern {pattern} matches no file"
                )
    return findings


def check_settings(team: Path) -> list[str]:
    """The findings of the settings file of the team."""
    path = team / SETTINGS
    try:
        settings = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        return [f"{SETTINGS.as_posix()}: not valid JSON: {error}"]
    findings: list[str] = []
    rules = settings.get("permissions", {})
    for kind in ("allow", "ask", "deny"):
        for rule in rules.get(kind, []):
            if not isinstance(rule, str) or not RULE.match(rule):
                findings.append(f"{SETTINGS.as_posix()}: a bad rule: {rule}")
    for event, groups in settings.get("hooks", {}).items():
        for group in groups:
            for handler in group.get("hooks", []):
                for part in [handler.get("command", "")] + handler.get(
                    "args", []
                ):
                    if part.startswith(PROJECT_DIR):
                        script = team / part[len(PROJECT_DIR):]
                        if not script.is_file():
                            findings.append(
                                f"{SETTINGS.as_posix()}: the {event} hook "
                                f"runs {part}, which does not exist"
                            )
    return findings


def check_team_setup(team: Path = TEAM_FOLDER) -> list[str]:
    """Every finding of the check, or an empty list."""
    team = team.resolve()
    return check_claude_files(team) + check_rules(team) + check_settings(
        team
    )


def when_it_loads(path: Path, team: Path) -> str:
    """When Claude Code loads one instruction file of the team."""
    relative = path.relative_to(team)
    if path.name == "CLAUDE.md":
        if len(relative.parts) == 1:
            return "at launch"
        return f"when Claude works in {relative.parent.as_posix()}/"
    fields, _ = read_frontmatter(path.read_text(encoding="utf-8"))
    if "paths" in fields:
        patterns = ", ".join(fields["paths"])  # type: ignore[arg-type]
        return f"when Claude reads or edits a file of {patterns}"
    return "at launch"


def report(team: Path = TEAM_FOLDER) -> str:
    """The files of the team, the settings, and the findings."""
    team = team.resolve()
    lines = ["Instruction files: every developer gets them, with git"]
    for path in claude_files(team) + rule_files(team):
        name = path.relative_to(team).as_posix()
        lines.append(f"  {name}: {when_it_loads(path, team)}")
        for reference in imports_of(path.read_text(encoding="utf-8")):
            target = import_target(path, reference)
            shown = (
                target.relative_to(team).as_posix()
                if target.is_relative_to(team)
                else reference
            )
            lines.append(f"    imports {shown}: with this file")
    settings = json.loads((team / SETTINGS).read_text(encoding="utf-8"))
    lines.append("Settings: Claude Code enforces them, not the model")
    for rule in settings.get("permissions", {}).get("deny", []):
        lines.append(f"  deny {rule}")
    for event, groups in settings.get("hooks", {}).items():
        for group in groups:
            matcher = group.get("matcher", "*")
            for handler in group.get("hooks", []):
                script = Path(handler.get("args", ["?"])[-1]).name
                failure = handler.get("onFailure", "not set")
                lines.append(
                    f"  hook {event} {matcher}: {script}, onFailure "
                    f"{failure}"
                )
    findings = check_team_setup(team)
    lines.append(f"Findings: {len(findings)}")
    lines.extend(f"  {finding}" for finding in findings)
    return "\n".join(lines)


def main() -> int:
    print(report())
    return 1 if check_team_setup() else 0


if __name__ == "__main__":
    sys.exit(main())

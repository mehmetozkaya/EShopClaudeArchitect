"""Read an MCP configuration file, and look for a secret in it.

team-setup/.mcp.json is the project scope of Claude Code: the MCP
servers that the whole team gets, in version control. Claude Code
expands two forms in such a file: ${VAR}, and ${VAR:-default}.

This module expands nothing. It reads which variables a file needs,
and it looks for a secret that somebody typed into the file. It is
a check by names and shapes: it cannot prove that a file is clean.

Start it with: python -m eshopclaude.s07_mcp_config.mcp_config
"""

import json
import re
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[3]
# This folder stands for the root of the repository of the team.
TEAM_FOLDER = ROOT / "team-setup"
PROJECT_FILE = TEAM_FOLDER / ".mcp.json"
WRONG_EXAMPLE = (
    Path(__file__).parent / "wrong_example" / "mcp-literal-token.json"
)
# The fields of a server entry in which Claude Code expands variables.
EXPANDED_FIELDS = ("command", "args", "env", "url", "headers")
# The two forms: ${VAR} and ${VAR:-default}
REFERENCE = re.compile(r"\$\{([A-Za-z_][A-Za-z0-9_]*)(?::-([^}]*))?\}")
# A name whose last word is one of these names a secret.
SECRET_WORDS = ("TOKEN", "KEY", "SECRET", "PASSWORD", "AUTHORIZATION")
# The words of a name: API_KEY, api-key and apiKey have two each.
WORD = re.compile(r"[A-Z]+(?![a-z])|[A-Z]?[a-z]+")
# The word that names the kind of a credential in a header.
SCHEMES = ("bearer", "basic", "token")
# user:password@ in an address, such as a connection string
PASSWORD_IN_ADDRESS = re.compile(r"://[^/@\s:]*:([^/@\s]+)@")


def load(path: Path) -> dict[str, Any]:
    """The configuration of one file."""
    return json.loads(path.read_text(encoding="utf-8"))


def servers(config: dict[str, Any]) -> dict[str, dict[str, Any]]:
    """The server entries of a configuration, by name."""
    return config["mcpServers"]


def texts_of(entry: dict[str, Any]) -> list[tuple[str, str, str]]:
    """Each text of a server entry in which variables are expanded.

    Returns the field, the key under env or headers, and the text.
    """
    found: list[tuple[str, str, str]] = []
    for field in EXPANDED_FIELDS:
        value = entry.get(field)
        if isinstance(value, str):
            found.append((field, "", value))
        elif isinstance(value, list):
            found.extend((field, "", str(one)) for one in value)
        elif isinstance(value, dict):
            found.extend(
                (field, key, str(one)) for key, one in value.items()
            )
    return found


def references(text: str) -> list[tuple[str, str | None]]:
    """The variables that a text names, each with its default."""
    return [
        (match.group(1), match.group(2))
        for match in REFERENCE.finditer(text)
    ]


def variables(config: dict[str, Any]) -> dict[str, str | None]:
    """Every variable that a file needs. None: it has no default."""
    found: dict[str, str | None] = {}
    for entry in servers(config).values():
        for _field, _key, text in texts_of(entry):
            for name, default in references(text):
                found[name] = default
    return found


def is_secret_name(name: str) -> bool:
    """Does this name of a variable, or of a key, name a secret?

    The last word of the name decides. API_KEY and X-Api-Key name a
    secret. API_KEY_FILE, TOKEN_URL and MAX_TOKENS do not.
    """
    words = WORD.findall(name)
    return bool(words) and words[-1].upper() in SECRET_WORDS


def typed_text(text: str) -> str:
    """What somebody typed: the text without its variables."""
    words = REFERENCE.sub("", text).split()
    if words and words[0].lower() in SCHEMES:
        words = words[1:]
    return " ".join(words)


def passwords_in(text: str) -> list[str]:
    """The password part of each address in a text."""
    return [
        match.group(1) for match in PASSWORD_IN_ADDRESS.finditer(text)
    ]


def secret_variables(key: str, text: str) -> set[str]:
    """The variables of one text that carry a secret.

    By the key that the text stands under, by the name of the
    variable, or by its place: the password of an address.
    """
    names = {name for name, _default in references(text)}
    if is_secret_name(key):
        return names
    by_place = {
        name
        for password in passwords_in(text)
        for name, _default in references(password)
    }
    return {name for name in names if is_secret_name(name)} | by_place


def find_secrets(config: dict[str, Any]) -> list[str]:
    """Where a file holds a secret as plain text.

    A finding names the server and the place. It never repeats the
    value, so a report of this check can stand in a log.
    """
    findings: list[str] = []
    for server, entry in servers(config).items():
        for field, key, text in texts_of(entry):
            place = f"{server}: {field} {key}".strip()
            # 1. A key that names a secret gets its value from a
            #    variable, and from nothing else.
            if is_secret_name(key) and typed_text(text):
                findings.append(
                    f"{place} holds a value that somebody typed"
                )
            # 2. A default is text in the file. So a variable that
            #    carries a secret has no default.
            secret = secret_variables(key, text)
            for name, default in references(text):
                if default and name in secret:
                    findings.append(
                        f"{place} gives the secret {name} a default "
                        "value"
                    )
            # 3. A password inside an address, as in a connection
            #    string, comes from a variable too.
            for password in passwords_in(text):
                if not REFERENCE.fullmatch(password):
                    findings.append(
                        f"{place} holds a password inside an address"
                    )
    return findings


def hidden_variables(config: dict[str, Any]) -> set[str]:
    """The variables whose default a report must not show."""
    hidden: set[str] = set()
    for entry in servers(config).values():
        for _field, key, text in texts_of(entry):
            hidden |= secret_variables(key, text)
    return hidden


def describe(config: dict[str, Any]) -> list[str]:
    """A configuration for a reader: its variables, and its findings."""
    hidden = hidden_variables(config)
    lines = []
    for name, default in variables(config).items():
        if default is None:
            lines.append(f"  variable {name}: no default")
        elif name in hidden:
            lines.append(f"  variable {name}: a default, not shown")
        else:
            lines.append(f"  variable {name}: default {default}")
    findings = find_secrets(config)
    lines.append(f"  secrets found: {len(findings)}")
    lines.extend(f"  - {finding}" for finding in findings)
    return lines


def report(path: Path) -> str:
    """One file of this repository for a reader."""
    name = path.relative_to(ROOT).as_posix()
    return "\n".join([name, *describe(load(path))])


def main() -> None:
    """Print the report of the file of the team, and of the wrong one."""
    print("The MCP configuration of the team:")
    print(report(PROJECT_FILE))
    print()
    print("The wrong example, which Claude Code does not load:")
    print(report(WRONG_EXAMPLE))


if __name__ == "__main__":
    main()

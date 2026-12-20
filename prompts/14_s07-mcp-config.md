# Prompt 14: the MCP setup of a team (tag `s07-mcp-config`)

This prompt builds the example of Section 7: the MCP servers of a team in Claude Code. It starts from the last commit of the repository: the tag `s06-reviewer-subagent`. It changes no code of an earlier checkpoint.

The case: task statement 2.4 of the exam guide. A team shares its MCP servers through a file in version control, and that file must hold no secret. One developer tries a server that the team should not get. Here the case stands in real files of this repository:

1. `team-setup/.mcp.json`: the project scope of Claude Code. One server, `catalog`, for the whole team. The folder `team-setup/` stands for the root of the repository of the team.
2. `src/eshopclaude/s07_mcp_config/catalog_server.py`: the server behind that entry. It is a stand-in for the catalog server of the team: it answers from the sample data.
3. `src/eshopclaude/s07_mcp_config/notes_server.py`: one developer's experiment. It is not in `.mcp.json`: a command adds it to the user scope.

The example teaches six things:

1. A server for the whole team stands in `.mcp.json`, in version control. Claude Code asks a person before it uses such a server.
2. Claude Code expands `${VAR}` and `${VAR:-default}` in that file. A value that is no secret can have a default. A token has none: a default is text in the file.
3. When a variable is not set and has no default, Claude Code warns, and it starts the server with the text `${VAR}` as it stands. The server is connected, and its first call fails.
4. A personal server goes to the user scope, with one command. Claude Code keeps the user scope in the file `.claude.json` of the home folder.
5. The servers of both scopes are in one session together. By default, Claude Code keeps their tool definitions back until the model looks for them.
6. A small check reads `.mcp.json` and fails when somebody typed a secret into it.

**How it is proved.** With four scripted runs: the real Claude Code, which comes inside the package `claude-agent-sdk`, and no model. A run holds commands of Claude Code, such as `claude mcp list`. Three runs also hold one session, in which a script takes the place of the model. Every run gets a configuration folder of its own, so it reads and changes nothing in the configuration of this computer. Where a person would answer a question of Claude Code, the script writes the answer into that folder. No API key is needed.

This prompt has **two phases**. Between them I make the four scripted runs in my own terminal: one command, no key. You do not make the scripted runs yourself.

## Rules

1. Work only in this folder, the root of the repository. Change no file in `prompts/`, but the one row of step B3. Change no file of an earlier checkpoint, no file in `exercises/` and no file in `labs/`, except the files that this prompt names: `pyproject.toml`, `.gitignore`, `README.md`, `prompts/README.md` and `scripted/README.md`.
2. Create exactly the files of this prompt. **Copy every block "exact content" as it is.** These files were tested before this prompt was written, with `claude-agent-sdk` 0.2.200 and `mcp` 2.4.0 on Python 3.13, and with the Claude Code 2.1.353 inside that package, on Linux.
3. Keep every line of Python at 79 characters or less: the code is shown in a video.
4. **The installed packages decide the names.** If a name of this prompt does not exist in the installed package `claude_agent_sdk` or `mcp` (a class, a field, an option), do not guess and do not rewrite the file: stop, and tell me the name and what the package has instead.
5. Never read, print or write an API key, a token or the value of an environment variable. Never change a file in my home folder, such as `.claude.json`.
6. `team-setup/.mcp.json` is a project file of Claude Code. Create it, and nothing more: do not start `claude` in `team-setup/`, do not run a `claude mcp` command, do not approve the server, and do not start the two servers. The scripted run does all of this, in a folder of its own.
7. The Python command is `python`. When a command fails, stop and tell me the error.
8. Do not push.

# Phase A: the files, the servers, the check and the tests

## Step A1: check the starting point

Run `git status`, `git tag` (the last tag is `s06-reviewer-subagent`) and `python -m pytest -q` (`397 passed`). The only change that `git status` shows is in `prompts/`: the prompt file `14_s07-mcp-config.md`. It is mine: leave it as it is.

## Step A2: the packages

The two servers of this example are written with the package `mcp`, the Python SDK of the Model Context Protocol. The package `claude-agent-sdk` already needs it, so it is installed. This step brings both packages to the versions with which the files of this prompt were tested.

In `pyproject.toml`, change one line. It is now:

```text
dependencies = ["claude-agent-sdk>=0.2.193"]
```

Make it:

```text
dependencies = ["claude-agent-sdk>=0.2.200", "mcp>=2.4"]
```

Then run:

```text
python -m pip install "claude-agent-sdk==0.2.200" "mcp==2.4.0"
python -m pip install -e ".[dev]"
python -c "import claude_agent_sdk; print(claude_agent_sdk.__version__)"
python -c "import importlib.metadata as m; print(m.version('mcp'))"
```

The last two commands must print `0.2.200` and `2.4.0`. Tell me both. If pip cannot install these two versions, stop, and tell me what it says.

Then check these names in the installed packages, and stop if one is missing (rule 4): the class `MCPServer` in `mcp.server.mcpserver`; the classes `CallToolResult` and `TextContent` in `mcp.types`; the fields `cwd`, `env`, `setting_sources`, `allowed_tools`, `permission_mode` and `max_turns` of `ClaudeAgentOptions`; and the classes `AssistantMessage`, `UserMessage`, `SystemMessage`, `ResultMessage`, `TextBlock`, `ToolUseBlock` and `ToolResultBlock` of `claude_agent_sdk`.

Then run this. It must print `True`: the package holds its own Claude Code.

```text
python -c "import claude_agent_sdk, pathlib, platform; n = 'claude.exe' if platform.system() == 'Windows' else 'claude'; print((pathlib.Path(claude_agent_sdk.__file__).parent / '_bundled' / n).is_file())"
```

Then run `python -m pytest -q` again. It must still end with `397 passed`.

## Step A3: the folder of the team

Create the folder `team-setup/` in the root of the repository. It stands for the root of the repository of the team. The file `.mcp.json` is not in the root of this repository on purpose: Claude Code also reads a `.mcp.json` of a parent folder, so a file in the root would reach every session that starts in this repository.

### `team-setup/.mcp.json` (exact content)

```json
{
  "mcpServers": {
    "catalog": {
      "type": "stdio",
      "command": "python",
      "args": [
        "-m",
        "eshopclaude.s07_mcp_config.catalog_server"
      ],
      "env": {
        "CATALOG_DATA_FILE": "${CATALOG_DATA_FILE:-data/products.json}",
        "CATALOG_API_TOKEN": "${CATALOG_API_TOKEN}"
      }
    }
  }
}
```

### `team-setup/README.md` (exact content)

```markdown
# The team setup

This folder stands for the root of the repository of the EShopClaude team. It holds the files of Claude Code that the whole team gets through version control.

| File | What it is |
| --- | --- |
| `.mcp.json` | The MCP servers of the team: the project scope of Claude Code. One server, `catalog`, with its token from the environment |

Claude Code reads `.mcp.json` when you start it in this folder. A session that you start in the root of this repository does not get the server: so the examples of the other sections run as before.

How to try it, and what you should see: `src/eshopclaude/s07_mcp_config/README.md`.
```

Then add one line to `.gitignore` in the root, after the line `.claude/settings.local.json`:

```text
team-setup/.claude/settings.local.json
```

The reason: a local settings file, `.claude/settings.local.json`, can hold the approval of one developer for the server of `.mcp.json`. In a folder that a developer trusts, an approval in that file starts the server without the question. So it must never be committed: it would answer for everybody who clones the repository. Claude Code keeps the file out of git when it creates it, and this line is a second guard. The line that is already in `.gitignore` covers the root only, and on Windows Claude Code keeps the file in the folder where it was started. A test of step A5 checks both lines.

## Step A4: the package of the example

Create the folder `src/eshopclaude/s07_mcp_config/` with these files. The wrong example is in the folder `wrong_example/` of the package, and its name is not `.mcp.json`: so Claude Code does not load it. Its three "secrets" are made-up values.

### `src/eshopclaude/s07_mcp_config/__init__.py` (exact content)

```python
"""Section 7: the MCP setup of a team in Claude Code.

One server for the whole team in team-setup/.mcp.json, with its
token from the environment, and one personal server in the user
scope. Four kept runs show what Claude Code does with them.
"""
```

### `src/eshopclaude/s07_mcp_config/mcp_config.py` (exact content)

```python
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
```

### `src/eshopclaude/s07_mcp_config/wrong_example/mcp-literal-token.json` (exact content)

```json
{
  "mcpServers": {
    "catalog": {
      "type": "stdio",
      "command": "python",
      "args": [
        "-m",
        "eshopclaude.s07_mcp_config.catalog_server"
      ],
      "env": {
        "CATALOG_DATA_FILE": "data/products.json",
        "CATALOG_API_TOKEN": "not-a-real-token-0000"
      }
    },
    "issues": {
      "type": "http",
      "url": "https://issues.example.com/mcp",
      "headers": {
        "Authorization": "Bearer ${ISSUES_TOKEN:-not-a-real-token-1111}"
      }
    },
    "orders-db": {
      "type": "stdio",
      "command": "db-server",
      "args": [
        "--dsn",
        "postgresql://shop:not-a-real-password@localhost:5432/orders"
      ]
    }
  }
}
```

The two servers:

### `src/eshopclaude/s07_mcp_config/catalog_server.py` (exact content)

```python
"""A stand-in for the catalog server of the team, as an MCP server.

Claude Code starts it from team-setup/.mcp.json, as a local process.
It answers from the sample data of this repository. Like a real
server, it takes two settings from its environment:

CATALOG_DATA_FILE   where the catalog data is
CATALOG_API_TOKEN   the token of the catalog service

No service is behind it, so it cannot check a token. It checks what
this example is about: that a real value arrived, and not the text
of a variable that nobody set.
"""

import json
import os
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from mcp.server.mcpserver import MCPServer
from mcp.types import CallToolResult, TextContent

from eshopclaude.s07_mcp_config.mcp_config import ROOT

SERVER_NAME = "catalog"
DATA_VARIABLE = "CATALOG_DATA_FILE"
TOKEN_VARIABLE = "CATALOG_API_TOKEN"
DEFAULT_DATA_FILE = "data/products.json"
SCHEMA_URI = "catalog://schema"
INSTRUCTIONS = (
    "The product catalog of the EShopClaude shop. Search it for a "
    "product by a word. Read catalog://schema for the fields of a "
    "product."
)
TYPE_NAMES = {int: "integer", float: "number", str: "string"}

server = MCPServer(SERVER_NAME, instructions=INSTRUCTIONS)


def token_problem(environ: Mapping[str, str]) -> str | None:
    """Why the token cannot be used. None: a real value arrived."""
    token = environ.get(TOKEN_VARIABLE, "")
    if not token:
        return f"{TOKEN_VARIABLE} is not set: the server got no token."
    if token.startswith("${"):
        # Claude Code found no value for the variable. So it passed
        # on the text of the reference, as it stands in .mcp.json.
        return (
            f"{TOKEN_VARIABLE} is not set: the server got the text "
            f"{token} in the place of a token."
        )
    return None


def load_products(environ: Mapping[str, str]) -> list[dict[str, Any]]:
    """The products of the data file.

    A path that is not absolute starts at the root of this repository.
    """
    path = Path(environ.get(DATA_VARIABLE) or DEFAULT_DATA_FILE)
    if not path.is_absolute():
        path = ROOT / path
    return json.loads(path.read_text(encoding="utf-8"))


def find_products(
    query: str, products: list[dict[str, Any]]
) -> list[dict[str, Any]]:
    """The products whose name or description holds the text."""
    text = query.strip().lower()
    return [
        product
        for product in products
        if text in f"{product['name']} {product['description']}".lower()
    ]


def product_schema(products: list[dict[str, Any]]) -> dict[str, Any]:
    """The fields of a product record, read from the first record."""
    fields = [
        {
            "name": name,
            "type": TYPE_NAMES.get(type(value), "string"),
            "example": value,
        }
        for name, value in products[0].items()
    ]
    return {"record": "product", "fields": fields, "records": len(products)}


def permission_error(message: str) -> CallToolResult:
    """An error result with the structure of the tool errors."""
    body = {
        "errorCategory": "permission",
        "isRetryable": False,
        "message": message,
    }
    text = TextContent(type="text", text=json.dumps(body))
    return CallToolResult(is_error=True, content=[text])


@server.tool()
def search_products(query: str) -> Any:
    """Search the product catalog of the shop by a word.

    Use it when a task needs a product of the shop: its id, its name,
    its description or its price. Input: one word, or a part of a
    word, for example "keyboard". It is matched against the name and
    the description of each product, and the case does not matter.
    An empty text returns every product. Returns the products that
    match, each with its id, name, description and price, and their
    count. When no product matches, the list is empty: that is an
    answer, and not an error. For the fields of a product, read the
    resource catalog://schema. Prefer this tool to a text search in
    the files of the repository: it returns whole product records.
    """
    problem = token_problem(os.environ)
    if problem:
        return permission_error(problem)
    found = find_products(query, load_products(os.environ))
    return {"products": found, "count": len(found)}


@server.resource(SCHEMA_URI, mime_type="application/json")
def catalog_schema() -> str:
    """The fields of a product record of the catalog, with an example."""
    problem = token_problem(os.environ)
    if problem:
        raise ValueError(problem)
    return json.dumps(product_schema(load_products(os.environ)))


if __name__ == "__main__":
    server.run()  # the standard input and output: a stdio server
```

### `src/eshopclaude/s07_mcp_config/notes_server.py` (exact content)

```python
"""One developer's experiment, as an MCP server.

A developer of the team tries a search in the supplier documents.
The team does not get this server: it is not in team-setup/.mcp.json.
The developer adds it to the user scope of Claude Code, with one
command. Claude Code keeps the user scope in the file .claude.json
in the home folder of that developer.
"""

from typing import Any

from mcp.server.mcpserver import MCPServer

from eshopclaude.shop_data import (
    load_supplier_document,
    supplier_document_names,
)

SERVER_NAME = "supplier-notes"
INSTRUCTIONS = (
    "An experiment of one developer: a search for a word in the "
    "supplier documents of the EShopClaude shop."
)

server = MCPServer(SERVER_NAME, instructions=INSTRUCTIONS)


def find_lines(word: str) -> list[dict[str, str]]:
    """The lines of the supplier documents that hold the text."""
    text = word.strip().lower()
    if not text:
        return []
    found: list[dict[str, str]] = []
    for name in supplier_document_names():
        for line in load_supplier_document(name).splitlines():
            if text in line.lower():
                found.append({"document": name, "line": line.strip()})
    return found


@server.tool()
def search_notes(word: str) -> Any:
    """Search the supplier documents of the shop for a word.

    Use it when a task needs what a supplier wrote: a price, a lead
    time, a warranty. Input: a word or a few words, for example
    "lead time". The case does not matter. Returns each line that
    holds the text, with the file name of its document, and the count
    of the lines. When no line matches, the list is empty: that is an
    answer, and not an error. This tool finds lines. It does not read
    a whole document, and it does not compare suppliers.
    """
    found = find_lines(word)
    return {"lines": found, "count": len(found)}


if __name__ == "__main__":
    server.run()  # the standard input and output: a stdio server
```

The scripted runs. This file starts the Claude Code inside the package, and never the `claude` of my computer:

### `src/eshopclaude/s07_mcp_config/scripted_run.py` (exact content)

```python
"""Four runs of the real Claude Code on the MCP setup of the team.

Start it with: python -m eshopclaude.s07_mcp_config.scripted_run
It needs no API key and it calls no model. It starts the Claude Code
that comes inside the package claude-agent-sdk, in the folder
team-setup, with a configuration folder of its own for each run.
So it reads and changes nothing in the configuration of this
computer: a personal server goes into the folder of the run.

Where a person would answer a question of Claude Code, the script
writes the answer into the folder of the run: yes, use the server
of .mcp.json, and yes, trust this folder. Each kept run says which
answers it got.

A run holds commands of Claude Code, such as claude mcp list. Three
runs also hold one session, in which a script takes the place of the
model. The runs are kept in scripted/s07-mcp-config/: one JSON file
and one text file each.
"""

import asyncio
import json
import os
import platform
import re
import shutil
import subprocess
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import claude_agent_sdk
from claude_agent_sdk import (
    AssistantMessage,
    ClaudeAgentOptions,
    ResultMessage,
    SystemMessage,
    TextBlock,
    ToolResultBlock,
    ToolUseBlock,
    UserMessage,
)

from eshopclaude.s03_agentic_loops.live_run import result_text
from eshopclaude.s06_reviewer_subagent.scripted_run import (
    NOT_REACHED,
    OTHER_PROVIDERS,
    run_claude_code,
    scrub,
)
from eshopclaude.s06_reviewer_subagent.stand_in_api import (
    MAIN,
    StandIn,
    last_text,
    tool_call,
)
from eshopclaude.s07_mcp_config import catalog_server, notes_server
from eshopclaude.s07_mcp_config.mcp_config import ROOT, TEAM_FOLDER

COMMAND = "python -m eshopclaude.s07_mcp_config.scripted_run"
FOLDER = ROOT / "scripted" / "s07-mcp-config"
CATALOG = catalog_server.SERVER_NAME
NOTES = notes_server.SERVER_NAME
TOKEN_VARIABLE = catalog_server.TOKEN_VARIABLE
DATA_VARIABLE = catalog_server.DATA_VARIABLE
CATALOG_TOOL = f"mcp__{CATALOG}__search_products"
NOTES_TOOL = f"mcp__{NOTES}__search_notes"
RESOURCE_TOOL = "ReadMcpResourceTool"
# A value for the runs with a token. It is not a secret.
PLACEHOLDER_TOKEN = "not-a-real-token"
# No model is called. So no real key of this terminal is passed on.
PLACEHOLDER_KEY = "scripted-run-no-key"
END = "End of the script."
MAX_TURNS = 6
TIMEOUT_SECONDS = 120
TRUST_KEY = "hasTrustDialogAccepted"
APPROVAL_KEY = "enabledMcpjsonServers"
PROBE = "trust-probe"
# These run without a question, as in a pipeline with no person.
ALLOWED_TOOLS = [f"mcp__{CATALOG}__*", f"mcp__{NOTES}__*", RESOURCE_TOOL]

LIST = ["mcp", "list"]
# How one developer adds a personal server: the user scope.
ADD_PERSONAL = [
    "mcp",
    "add",
    "--transport",
    "stdio",
    "--scope",
    "user",
    NOTES,
    "--",
    "python",
    "-m",
    "eshopclaude.s07_mcp_config.notes_server",
]
# The words of a status line of claude mcp list, and our name for it.
STATUS_WORDS = (
    ("Pending approval", "pending approval"),
    ("Failed to connect", "failed to connect"),
    ("Not checked", "not checked"),
    ("Needs authentication", "needs authentication"),
    ("Connected", "connected"),
)
MISSING = re.compile(r"Missing environment variables?: ([A-Za-z0-9_, ]+)")
COLOUR = re.compile(r"\x1b\[[0-9;]*[A-Za-z]")
WRONG_PYTHON = (
    "The command python of this terminal is not the Python of this "
    "environment.\nThe two servers start with the command python. "
    "Activate the virtual\nenvironment of the repository, and start "
    "again. No run was kept."
)
NOT_CONNECTED = (
    "In the run {run}, the server {server} is not connected: its "
    "status is\n{status}. No run was kept."
)

RUNS: list[dict[str, Any]] = [
    {
        "name": "new_clone",
        "watch": (
            "A new clone of the repository: nobody has approved the "
            "server of .mcp.json, and the token is not set."
        ),
        "approved": False,
        "trusted": False,
        "token": False,
        "commands": [LIST],
        "session": None,
    },
    {
        "name": "token_not_set",
        "watch": (
            "The server of .mcp.json is approved, and the token is "
            "still not set. The script calls the tool of the server."
        ),
        "approved": True,
        "trusted": False,
        "token": False,
        "commands": [LIST],
        "session": {
            "tool_search": False,
            "connects": [CATALOG],
            "steps": [
                tool_call(CATALOG_TOOL, query="keyboard"),
                last_text(END),
            ],
        },
    },
    {
        "name": "both_servers",
        "watch": (
            "The token is set. One developer adds a personal server "
            "to the user scope. The script calls a tool of each "
            "server, and it reads the resource of the catalog."
        ),
        "approved": True,
        "trusted": True,
        "token": True,
        "commands": [ADD_PERSONAL, LIST],
        "session": {
            "tool_search": False,
            "connects": [CATALOG, NOTES],
            "steps": [
                tool_call(CATALOG_TOOL, query="keyboard"),
                tool_call(NOTES_TOOL, word="lead time"),
                tool_call(
                    RESOURCE_TOOL,
                    server=CATALOG,
                    uri=catalog_server.SCHEMA_URI,
                ),
                last_text(END),
            ],
        },
    },
    {
        "name": "tool_search_default",
        "watch": (
            "The same two servers, with the default of Claude Code: "
            "tool search is on. The script calls no tool."
        ),
        "approved": True,
        "trusted": True,
        "token": True,
        "commands": [ADD_PERSONAL],
        "session": {
            "tool_search": True,
            "connects": [CATALOG, NOTES],
            "steps": [last_text(END)],
        },
    },
]


def claude_code() -> Path:
    """The Claude Code that comes inside the package claude-agent-sdk."""
    name = "claude.exe" if platform.system() == "Windows" else "claude"
    return Path(claude_agent_sdk.__file__).parent / "_bundled" / name


def run_environment(config: Path, token: bool) -> dict[str, str]:
    """What a run sets, so that it uses nothing of this computer."""
    values = {
        # the configuration folder of the run, and not the one of
        # this computer: no login, and no server of the user
        "CLAUDE_CONFIG_DIR": str(config),
        "ANTHROPIC_API_KEY": PLACEHOLDER_KEY,
        "CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC": "1",
        "CLAUDE_CODE_DISABLE_AUTO_MEMORY": "1",
        "NO_PROXY": "127.0.0.1,localhost",
        "no_proxy": "127.0.0.1,localhost",
    }
    if token:
        values[TOKEN_VARIABLE] = PLACEHOLDER_TOKEN
    return values


def run_command(
    arguments: list[str], config: Path, token: bool
) -> dict[str, Any]:
    """Run one command of Claude Code in the folder team-setup."""
    done = subprocess.run(
        [str(claude_code()), *arguments],
        cwd=TEAM_FOLDER,
        env={**os.environ, **run_environment(config, token)},
        capture_output=True,
        encoding="utf-8",
        errors="replace",
        timeout=TIMEOUT_SECONDS,
    )
    output = COLOUR.sub("", done.stdout + done.stderr)
    return {
        "command": "claude " + " ".join(arguments),
        "exit_code": done.returncode,
        # one kind of line end on every system, and no empty end
        "output": "\n".join(output.splitlines()).strip(),
    }


def trust_the_folder(config: Path) -> None:
    """Say in the folder of the run: this folder is trusted.

    Claude Code keeps what it knows about a project under the path
    of the project, in its own spelling. A server of the local scope
    makes it write that path. So the run adds one and removes it
    again, and then it sets the answer yes to the trust question.
    """
    add = ["mcp", "add", "--scope", "local", PROBE, "--", "python"]
    run_command(add, config, False)
    run_command(["mcp", "remove", PROBE, "--scope", "local"], config, False)
    path = config / ".claude.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    for project in data["projects"].values():
        project[TRUST_KEY] = True
    path.write_text(json.dumps(data, indent=2), encoding="utf-8")


def prepare(config: Path, spec: dict[str, Any]) -> None:
    """Write into the folder of the run what a person would answer.

    Approved: the answer yes to the question of Claude Code about a
    server of .mcp.json, as the user settings keep it. Trusted: the
    answer yes to its trust question about the folder.
    """
    if spec["approved"]:
        settings = {APPROVAL_KEY: [CATALOG]}
        text = json.dumps(settings, indent=2)
        (config / "settings.json").write_text(text, encoding="utf-8")
    if spec["trusted"]:
        trust_the_folder(config)


def claude_code_version(config: Path) -> str:
    """The version, as claude --version prints it."""
    output = run_command(["--version"], config, False)["output"]
    return output.split()[0] if output else "unknown"


def status_in_list(output: str, server: str) -> str:
    """The status of one server in the output of claude mcp list."""
    for line in output.splitlines():
        if line.startswith(f"{server}:"):
            for words, status in STATUS_WORDS:
                if words in line:
                    return status
            return "another status"
    return "not listed"


def missing_variables(output: str) -> list[str]:
    """The variables that Claude Code names as missing."""
    found: list[str] = []
    for match in MISSING.finditer(output):
        found.extend(name.strip() for name in match.group(1).split(","))
    return sorted(name for name in set(found) if name)


def session_options(
    base_url: str, config: Path, spec: dict[str, Any]
) -> ClaudeAgentOptions:
    """The configuration of the session of one run."""
    env = run_environment(config, spec["token"])
    # every request for the model goes to the stand-in
    env["ANTHROPIC_BASE_URL"] = base_url
    # wait for the servers before the session starts, so that the
    # first message of the session holds their real status
    env["MCP_CONNECTION_NONBLOCKING"] = "0"
    env["MCP_CONNECT_TIMEOUT_MS"] = "30000"
    if not spec["session"]["tool_search"]:
        # two tools: send every tool definition with each request
        env["ENABLE_TOOL_SEARCH"] = "false"
    return ClaudeAgentOptions(
        cwd=str(TEAM_FOLDER),
        # user: the personal server. project: the file .mcp.json
        setting_sources=["user", "project"],
        allowed_tools=ALLOWED_TOOLS,
        permission_mode="dontAsk",  # never ask: deny what is not allowed
        max_turns=MAX_TURNS,  # a safety limit, not the way a run ends
        env=env,
    )


def collect(messages: list[Any]) -> dict[str, Any]:
    """The first message of a session, its events and its result."""
    events: list[dict[str, Any]] = []
    found: dict[str, Any] = {
        "servers": None,
        "mcp_tools": None,
        "claude_code": None,
        "events": events,
        "result": None,
    }
    for message in messages:
        if isinstance(message, SystemMessage):
            if message.subtype == "init":
                data = message.data
                found["claude_code"] = data.get("claude_code_version")
                found["servers"] = data.get("mcp_servers")
                found["mcp_tools"] = [
                    name
                    for name in data.get("tools") or []
                    if name.startswith("mcp__")
                ]
        elif isinstance(message, AssistantMessage):
            for block in message.content:
                if isinstance(block, ToolUseBlock):
                    events.append(
                        {
                            "kind": "tool call",
                            "id": block.id,
                            "tool": block.name,
                            "input": block.input,
                        }
                    )
                elif isinstance(block, TextBlock):
                    events.append({"kind": "text", "text": block.text})
        elif isinstance(message, UserMessage):
            if not isinstance(message.content, list):
                continue
            for block in message.content:
                if isinstance(block, ToolResultBlock):
                    text = result_text(block.content)
                    events.append(
                        {
                            "kind": "tool result",
                            "id": block.tool_use_id,
                            "is_error": bool(block.is_error),
                            "text": "\n".join(text.splitlines()),
                        }
                    )
        elif isinstance(message, ResultMessage):
            found["result"] = {
                "subtype": message.subtype,
                "num_turns": message.num_turns,
                "stop_reason": message.stop_reason,
            }
    return found


def make_session(spec: dict[str, Any], config: Path) -> dict[str, Any]:
    """One session of Claude Code, with a script as the model."""
    steps = spec["session"]["steps"]
    stand_in = StandIn(scripts={MAIN: steps}, markers={})
    stand_in.start()
    try:
        options = session_options(stand_in.base_url, config, spec)
        prompt = "Follow your script."
        messages, raised = asyncio.run(run_claude_code(prompt, options))
    finally:
        stand_in.stop()
    session = {
        "tool_search": spec["session"]["tool_search"],
        "options": {
            "setting_sources": options.setting_sources,
            "allowed_tools": options.allowed_tools,
            "permission_mode": options.permission_mode,
            "max_turns": options.max_turns,
            "env": sorted(options.env),
        },
        "script": steps,
        # the names of the tool definitions of each request
        "requests": [one["tools"] for one in stand_in.requests],
        "raised": raised,
    }
    session.update(collect(messages))
    return session


def call_outcomes(session: dict[str, Any]) -> list[dict[str, Any]]:
    """Each call of the script, and what came back."""
    results = {
        event["id"]: event
        for event in session["events"]
        if event["kind"] == "tool result"
    }
    calls = []
    for event in session["events"]:
        if event["kind"] != "tool call":
            continue
        result = results.get(event["id"])
        if result is None:
            outcome = "no result"
        elif result["is_error"]:
            outcome = "error"
        else:
            outcome = "ran"
        values = event["input"]
        what = values.get("query") or values.get("word") or values.get("uri")
        calls.append(
            {"tool": event["tool"], "what": what or "", "outcome": outcome}
        )
    return calls


def run_checks(run: dict[str, Any]) -> dict[str, Any]:
    """What happened, counted by code and not by a reader."""
    listed = None
    missing: list[str] = []
    for command in run["commands"]:
        if command["command"] == "claude " + " ".join(LIST):
            listed = {
                server: status_in_list(command["output"], server)
                for server in (CATALOG, NOTES)
            }
            missing = missing_variables(command["output"])
    checks: dict[str, Any] = {
        "listed": listed,
        "missing_variables": missing,
        "session": None,
    }
    session = run["session"]
    if session is not None:
        first = session["requests"][0] if session["requests"] else []
        calls = call_outcomes(session)
        errors = [
            event["text"]
            for event in session["events"]
            if event["kind"] == "tool result" and event["is_error"]
        ]
        reference = "${" + TOKEN_VARIABLE + "}"
        checks["session"] = {
            "servers": {
                one["name"]: [one.get("status"), one.get("source")]
                for one in session["servers"] or []
            },
            "mcp_tools": session["mcp_tools"],
            "first_request_tools": len(first),
            "first_request_mcp_tools": [
                name for name in first if name.startswith("mcp__")
            ],
            "first_request_has_tool_search": "ToolSearch" in first,
            "calls": calls,
            "reference_reached_the_server": any(
                reference in text for text in errors
            ),
        }
    return checks


def run_to_text(run: dict[str, Any]) -> str:
    """The run for a reader."""
    yes_no = {True: "yes", False: "no"}
    answer = {True: "yes", False: "not answered"}
    token = "a placeholder value" if run["token"] else "not set"
    lines = [
        f"Scripted run of {run['date']}: Claude Code "
        f"{run['claude_code']} inside claude-agent-sdk {run['sdk']}",
        "Claude Code is real. No model is called.",
        f"Command: {run['command']}",
        f"Run: {run['name']}",
        f"Watch: {run['watch']}",
        "Folder of the run: team-setup, with a configuration folder "
        "of its own",
        "Answers that the script wrote in the place of a person:",
        f"  use the server of .mcp.json: {answer[run['approved']]}",
        f"  trust this folder: {answer[run['trusted']]}",
        f"{TOKEN_VARIABLE} in the environment: {token}",
    ]
    for command in run["commands"]:
        lines.append(f"$ {command['command']}")
        lines.extend(
            f"  {line}".rstrip() for line in command["output"].splitlines()
        )
        lines.append(f"  (exit code {command['exit_code']})")
    if run["user_scope"] is not None:
        entry = json.dumps(run["user_scope"])
        lines.append(f"User scope, the entry that Claude Code wrote: {entry}")
    session = run["session"]
    checks = run["checks"]
    if session is not None:
        search = "on, the default" if session["tool_search"] else "off"
        lines.append(
            "Session: the model is a script. Tool search: " + search
        )
        for one in session["servers"] or []:
            lines.append(
                f"Session, first message: server {one['name']}, "
                f"status {one.get('status')}, source {one.get('source')}"
            )
        lines.append(
            f"Session, first message: MCP tools {session['mcp_tools']}"
        )
        inside = checks["session"]
        lines.append(
            f"Claude Code, first request: "
            f"{inside['first_request_tools']} tool definitions. Of MCP "
            f"servers: {inside['first_request_mcp_tools']}"
        )
        for event in session["events"]:
            if event["kind"] == "tool call":
                arguments = json.dumps(event["input"])
                lines.append(f"Script, tool call: {event['tool']} {arguments}")
            elif event["kind"] == "tool result":
                mark = ", error" if event["is_error"] else ""
                text = event["text"].rstrip()
                lines.append(f"Claude Code, tool result{mark}: {text}")
            else:
                lines.append(f"Script, text: {event['text']}")
        result = session["result"]
        if result is not None:
            lines.append(
                f"Result: subtype={result['subtype']}, "
                f"num_turns={result['num_turns']}, "
                f"stop_reason={result['stop_reason']}"
            )
        if session["raised"] is not None:
            lines.append(f"Raised: {session['raised']}")
    if checks["listed"] is not None:
        for server, status in checks["listed"].items():
            if status != "not listed":
                lines.append(f"Check: claude mcp list, {server}: {status}")
        missing = ", ".join(checks["missing_variables"]) or "none"
        lines.append(
            f"Check: variables that Claude Code names as missing: {missing}"
        )
    if session is not None:
        inside = checks["session"]
        for server, (status, source) in inside["servers"].items():
            lines.append(
                f"Check: session, {server}: {status}, source {source}"
            )
        has = yes_no[inside["first_request_has_tool_search"]]
        lines.extend(
            [
                "Check: MCP tool definitions in the first request: "
                f"{len(inside['first_request_mcp_tools'])}",
                f"Check: ToolSearch in the first request: {has}",
            ]
        )
        for call in inside["calls"]:
            lines.append(
                f"Check: {call['tool']}, {call['what']}: {call['outcome']}"
            )
        if not run["token"]:
            reached = yes_no[inside["reference_reached_the_server"]]
            lines.append(
                "Check: the text ${" + TOKEN_VARIABLE + "} reached "
                f"the server: {reached}"
            )
    return "\n".join(lines) + "\n"


def make_run(spec: dict[str, Any], work: Path) -> dict[str, Any]:
    """Make one run and return what it held."""
    config = work / f"config-{spec['name']}"
    config.mkdir()
    prepare(config, spec)
    date = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    commands = [
        run_command(arguments, config, spec["token"])
        for arguments in spec["commands"]
    ]
    user_scope = None
    if ADD_PERSONAL in spec["commands"]:
        text = (config / ".claude.json").read_text(encoding="utf-8")
        user_scope = json.loads(text).get("mcpServers")
    session = None
    if spec["session"] is not None:
        session = make_session(spec, config)
    run = {
        "kind": "scripted run",
        "date": date,
        "command": COMMAND,
        "python": platform.python_version(),
        "sdk": claude_agent_sdk.__version__,
        "claude_code": claude_code_version(config),
        "name": spec["name"],
        "watch": spec["watch"],
        "approved": spec["approved"],
        "trusted": spec["trusted"],
        "token": spec["token"],
        "commands": commands,
        "user_scope": user_scope,
        "session": session,
    }
    run["checks"] = run_checks(run)
    return run


def keep(run: dict[str, Any], work: Path) -> str:
    """Keep the two files of a run, and return its text."""
    plain = json.loads(scrub(json.dumps(run), work))
    text = run_to_text(plain)
    kept = json.dumps(plain, indent=2, ensure_ascii=False) + "\n"
    FOLDER.mkdir(parents=True, exist_ok=True)
    (FOLDER / f"{run['name']}.json").write_text(kept, encoding="utf-8")
    (FOLDER / f"{run['name']}.txt").write_text(text, encoding="utf-8")
    home = Path.home()
    if str(home) in kept or home.as_posix() in kept or home.name in kept:
        print(f"WARNING: {run['name']} holds a path of this computer.")
    return text


def python_of_the_path() -> str | None:
    """The environment of the command python of this terminal.

    Claude Code starts the two servers with the command python, as
    .mcp.json says. None: the terminal has no such command.
    """
    command = shutil.which("python")
    if command is None:
        return None
    try:
        done = subprocess.run(
            [command, "-c", "import sys; print(sys.prefix)"],
            capture_output=True,
            encoding="utf-8",
            errors="replace",
            timeout=TIMEOUT_SECONDS,
        )
    except OSError:
        return None
    return done.stdout.strip() if done.returncode == 0 else None


def is_this_python(prefix: str | None) -> bool:
    """Is that the environment in which this script runs?"""
    return (
        prefix is not None
        and os.path.isdir(prefix)
        and os.path.samefile(prefix, sys.prefix)
    )


def problem_of(run: dict[str, Any], spec: dict[str, Any]) -> str | None:
    """Why the runs must not be kept. None: this run is as planned."""
    session = run["session"]
    if session is None:
        return None
    if not session["requests"]:
        return NOT_REACHED
    servers = run["checks"]["session"]["servers"]
    for server in spec["session"]["connects"]:
        status = servers.get(server, [None])[0]
        if status != "connected":
            return NOT_CONNECTED.format(
                run=run["name"], server=server, status=status
            )
    return None


def main() -> int:
    """Make the four runs. Keep and print them when all are as planned."""
    # a terminal that cannot show a sign of the output prints "?"
    sys.stdout.reconfigure(errors="replace")
    for name in (*OTHER_PROVIDERS, TOKEN_VARIABLE, DATA_VARIABLE):
        if os.environ.get(name):
            print(f"{name} is set in this terminal. Start again without it.")
            return 1
    if not claude_code().is_file():
        print(f"The package claude-agent-sdk holds no {claude_code().name}.")
        return 1
    if not is_this_python(python_of_the_path()):
        print(WRONG_PYTHON)
        return 1
    work = Path(tempfile.mkdtemp(prefix="eshopclaude-scripted-"))
    try:
        runs = []
        for spec in RUNS:
            run = make_run(spec, work)
            problem = problem_of(run, spec)
            if problem is not None:
                print(problem)
                return 1
            runs.append(run)
        for run in runs:
            print(keep(run, work))
    finally:
        shutil.rmtree(work, ignore_errors=True)
    print(f"Kept: scripted/s07-mcp-config/ ({len(RUNS)} runs)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
```

The README of the example:

### `src/eshopclaude/s07_mcp_config/README.md` (exact content)

````markdown
# Section 7: the MCP setup of a team

This example belongs to task statement 2.4 of the exam guide: MCP servers in Claude Code. It shows one server that the whole team gets, with its token from the environment, and one personal server of a single developer. Four kept runs show what Claude Code does with them.

| File | What it is |
| --- | --- |
| `team-setup/.mcp.json` | The project scope: one server, `catalog`, for the whole team. It is in version control, and it holds no secret |
| `catalog_server.py` | The server behind that entry: a stand-in for the catalog server of the team. One tool, `search_products`, and one resource, `catalog://schema` |
| `notes_server.py` | One developer's experiment: a search in the supplier documents. It is not in `.mcp.json`: the developer adds it to the user scope |
| `mcp_config.py` | Reads an MCP configuration file: which variables it needs, and whether somebody typed a secret into it |
| `wrong_example/mcp-literal-token.json` | A wrong example, for comparison: a token that somebody typed, a default value for a token, and a password inside an address. It is not named `.mcp.json`, so Claude Code does not load it |
| `scripted_run.py` | Four runs of the real Claude Code, without a model |

## Run it yourself

Set up the repository once, as the README in the root says. Then:

```text
git checkout s07-mcp-config
python -m pip install -e ".[dev]"
python -m pytest tests/s07_mcp_config -q
python -m eshopclaude.s07_mcp_config.mcp_config
```

The tests pass without an API key, and they start no Claude Code. They read the two configuration files, they call the two servers as Python code, and they read the four kept runs in `scripted/s07-mcp-config/`. The last command prints the variables of each file, and what the check found.

## The two variables of `.mcp.json`

Claude Code expands two forms in `.mcp.json`: `${VAR}` and `${VAR:-default}`.

- `CATALOG_DATA_FILE` has a default: `${CATALOG_DATA_FILE:-data/products.json}`. Where the data is, is no secret, so the default can stand in the file. Without the variable, the server reads the sample data of this repository.
- `CATALOG_API_TOKEN` has no default: `${CATALOG_API_TOKEN}`. A default is text in the file. So a default for a token is a token in version control.

## Try it in Claude Code

Start a terminal in which the virtual environment of this repository is active: the servers start with the command `python`. Then go to the folder of the team:

```text
cd team-setup
claude mcp list
```

You should see the server `catalog` with `Pending approval`, and a warning that names `CATALOG_API_TOKEN`. Claude Code asks about a server of `.mcp.json` before it uses it: start `claude` in this folder once, and say yes. Then set the token for this terminal. The stand-in takes any value.

Your answer is yours: never commit it. A local settings file, `.claude/settings.local.json`, can hold such an approval. In a folder that a developer trusts, an approval in that file is enough: Claude Code then starts the server without the question. So a committed approval would answer for everybody who clones the repository. Claude Code keeps its local settings file out of git when it creates the file. As a second guard, the `.gitignore` of this repository names the file in both places where it can stand: in the root, and in `team-setup/`, where Claude Code keeps it on Windows. A test checks both lines.

Windows (PowerShell):

```text
$env:CATALOG_API_TOKEN = "local-only"
```

macOS and Linux:

```text
export CATALOG_API_TOKEN=local-only
```

Now `claude mcp list` shows `catalog` as connected, without a warning.

To add the personal server to your own user scope:

```text
claude mcp add --transport stdio --scope user supplier-notes -- python -m eshopclaude.s07_mcp_config.notes_server
```

This writes into the file `.claude.json` in your home folder. To take it out again: `claude mcp remove supplier-notes --scope user`.

If `claude mcp list` shows the personal server with `Not checked`, the folder is not trusted yet: start `claude` in `team-setup` once, and answer its trust question. Until then the list does not start a personal server in this folder.

## What the four kept runs show

These are the runs of this checkpoint: the Claude Code inside the package `claude-agent-sdk`, with the versions that the first line of each kept file names. A later version can behave in another way: make the runs again, and compare.

- **`new_clone`: Claude Code asks first.** Nobody has approved the server, so `claude mcp list` shows it with `Pending approval`, and Claude Code does not start it. The same output warns that `CATALOG_API_TOKEN` is missing. It does not warn about `CATALOG_DATA_FILE`: that variable has a default.
- **`token_not_set`: a warning, and the text as it stands.** The server is approved, and the token is still not set. Claude Code warns, and it starts the server all the same: the list says `Connected`. The server got the text `${CATALOG_API_TOKEN}` in the place of a token. Its first tool call fails with a permission error that says so. So "connected" does not mean "configured": read the warning.
- **`both_servers`: two scopes, one session.** The token is set. One command adds the personal server to the user scope, and the run keeps the entry that Claude Code wrote. `claude mcp list` shows both servers as connected. In one session, Claude Code names both servers with their source, `project` and `user`, and the request for the model holds the tools of both. The script calls a tool of each server, and it reads the resource `catalog://schema`: the fields of a product, without a search.
- **`tool_search_default`: today's default.** The same two servers, with nothing switched off. Both servers are connected, and the first message of the session names the tools of both. But the request for the model holds no tool definition of an MCP server: it holds the tool `ToolSearch`. Claude Code keeps the definitions back until the model looks for them. In the other sessions the example switches this off, with `ENABLE_TOOL_SEARCH=false`: with two tools, every definition can go with each request.

To make the four runs yourself:

```text
python -m eshopclaude.s07_mcp_config.scripted_run
```

This needs no API key and costs nothing. Start it in a terminal in which the virtual environment of this repository is active: Claude Code starts the two servers with the command `python`, and the script checks this before the first run. Every run gets a configuration folder of its own: it does not read your own configuration, and the personal server goes into the folder of the run, not into your home folder. A new run writes over the kept files: use `git diff` to compare. The script stops before the first run when `CATALOG_API_TOKEN` or `CATALOG_DATA_FILE` is set in your terminal, and it keeps no run when a server of a session did not connect.

### The answers of a person, written by the script

Claude Code asks a person two questions in the folder of the team: may it use the server of `.mcp.json`, and does the person trust this folder? In a scripted run nobody is there. So the script writes the answers into the configuration folder of the run, and every kept file says which answers it got, under "Answers that the script wrote in the place of a person". "Not answered" means that nobody said yes: this is the state of a new clone.

- **The approval** goes into the user settings of the run, under the key `enabledMcpjsonServers`.
- **The trust** goes into the file `.claude.json` of the run, under a key that Claude Code keeps for itself. It is not a setting of the documentation: do not write it into your own file by hand. Answer the question of Claude Code instead.

Two runs get the trust, because the personal server needs it: without it, `claude mcp list` shows a personal server with `Not checked`.

## A session without a person gets no question

In a terminal, Claude Code asks before it uses a server of `.mcp.json`. A run with `claude -p`, and a session of the Agent SDK, cannot show that question: there Claude Code loads the servers of `.mcp.json` without asking. The documentation of Claude Code says so under "Project scope". So what a team commits to `.mcp.json` also runs in its pipeline. This is why the file of this example is in `team-setup/`, and not in the root of the repository.

## What this example does not do

- **The catalog server is a stand-in.** A team with a real catalog database takes an existing server for that database. The stand-in is here because this repository runs no database.
- **It cannot check a token.** No service is behind it. It only checks that a value arrived, and not the text `${CATALOG_API_TOKEN}` or nothing.
- **The check for secrets goes by names and shapes.** It finds a typed value under a key that names a secret, a default value for a variable that carries a secret, and a password inside an address. The last word of a name decides: `API_KEY` and `Authorization` name a secret, and `API_KEY_FILE` and `MAX_TOKENS` do not. It does not look at a value after an option of `args`, such as `--api-key`, and not at a parameter of an address, such as `?api_key=`. It cannot prove that a file holds no secret. A secret scanner in the pipeline is the tool for that.
- **A scripted run proves nothing about a model.** The calls in the sessions are ours. What the runs prove is on the other side: what Claude Code listed, sent and answered.
````

## Step A5: the tests

Create the folder `tests/s07_mcp_config/` with these four files. It has no `__init__.py`, as the other test folders.

### `tests/s07_mcp_config/test_mcp_config.py` (exact content)

```python
"""The MCP configuration of the team: its variables, and no secret."""

import json

import pytest

from eshopclaude.s07_mcp_config import catalog_server
from eshopclaude.s07_mcp_config.mcp_config import (
    PROJECT_FILE,
    ROOT,
    TEAM_FOLDER,
    WRONG_EXAMPLE,
    describe,
    find_secrets,
    hidden_variables,
    is_secret_name,
    load,
    references,
    report,
    servers,
    typed_text,
    variables,
)


def config_with(env: dict[str, str]) -> dict:
    """A configuration with one server and this env block."""
    return {"mcpServers": {"one": {"command": "python", "env": env}}}


def test_project_file_is_in_the_folder_of_the_team() -> None:
    assert PROJECT_FILE == ROOT / "team-setup" / ".mcp.json"
    assert PROJECT_FILE.parent == TEAM_FOLDER
    assert PROJECT_FILE.is_file()


def test_root_of_the_repository_has_no_mcp_file() -> None:
    # A file .mcp.json in the root would reach every session that
    # starts in this repository, also the agents of other sections.
    assert not (ROOT / ".mcp.json").exists()


def test_an_approval_of_one_developer_stays_out_of_version_control() -> None:
    # In a trusted folder, an approval in this file starts the server
    # without the question. So it must never be committed.
    ignored = (ROOT / ".gitignore").read_text(encoding="utf-8").splitlines()
    # the two places where Claude Code can keep the file
    assert ".claude/settings.local.json" in ignored
    assert "team-setup/.claude/settings.local.json" in ignored


def test_project_file_has_one_server_for_the_catalog() -> None:
    assert list(servers(load(PROJECT_FILE))) == [catalog_server.SERVER_NAME]


def test_project_file_starts_the_catalog_server_as_a_process() -> None:
    entry = servers(load(PROJECT_FILE))["catalog"]
    assert entry["type"] == "stdio"
    assert entry["command"] == "python"
    assert entry["args"] == ["-m", "eshopclaude.s07_mcp_config.catalog_server"]
    assert set(entry) == {"type", "command", "args", "env"}


def test_project_file_names_two_variables() -> None:
    assert variables(load(PROJECT_FILE)) == {
        "CATALOG_DATA_FILE": "data/products.json",
        "CATALOG_API_TOKEN": None,
    }


def test_project_file_gets_every_env_value_from_a_variable() -> None:
    env = servers(load(PROJECT_FILE))["catalog"]["env"]
    assert env == {
        "CATALOG_DATA_FILE": "${CATALOG_DATA_FILE:-data/products.json}",
        "CATALOG_API_TOKEN": "${CATALOG_API_TOKEN}",
    }
    assert set(env) == {
        catalog_server.DATA_VARIABLE,
        catalog_server.TOKEN_VARIABLE,
    }


def test_default_of_the_file_is_the_default_of_the_server() -> None:
    names = variables(load(PROJECT_FILE))
    default = names[catalog_server.DATA_VARIABLE]
    assert default == catalog_server.DEFAULT_DATA_FILE
    assert (ROOT / default).is_file()


def test_project_file_holds_no_secret() -> None:
    assert find_secrets(load(PROJECT_FILE)) == []


def test_wrong_example_is_not_where_claude_code_reads() -> None:
    assert WRONG_EXAMPLE.is_file()
    assert WRONG_EXAMPLE.name != ".mcp.json"
    assert TEAM_FOLDER not in WRONG_EXAMPLE.parents


def test_wrong_example_has_three_findings() -> None:
    assert find_secrets(load(WRONG_EXAMPLE)) == [
        "catalog: env CATALOG_API_TOKEN holds a value that somebody typed",
        "issues: headers Authorization gives the secret ISSUES_TOKEN "
        "a default value",
        "orders-db: args holds a password inside an address",
    ]


def test_a_finding_never_repeats_the_secret() -> None:
    text = WRONG_EXAMPLE.read_text(encoding="utf-8")
    assert "not-a-real-token-0000" in text
    said = "\n".join(find_secrets(load(WRONG_EXAMPLE)))
    said += report(WRONG_EXAMPLE)
    assert "not-a-real" not in said


def test_references_reads_both_forms() -> None:
    assert references("${A}") == [("A", None)]
    assert references("${A:-b c}") == [("A", "b c")]
    assert references("x ${A}/${B:-}/y") == [("A", None), ("B", "")]
    assert references("no variable, and $A is not a form") == []


def test_typed_text_is_what_is_left_without_the_variables() -> None:
    assert typed_text("${TOKEN}") == ""
    assert typed_text("Bearer ${TOKEN}") == ""
    assert typed_text("bearer ${TOKEN:-abc}") == ""
    assert typed_text("abc") == "abc"
    assert typed_text("Bearer abc") == "abc"
    assert typed_text("${TOKEN}abc") == "abc"


@pytest.mark.parametrize(
    "name",
    [
        "CATALOG_API_TOKEN",
        "API_KEY",
        "db_password",
        "Authorization",
        "X-Api-Key",
        "apiKey",
        "CLIENT_SECRET",
    ],
)
def test_names_of_a_secret(name: str) -> None:
    assert is_secret_name(name)


@pytest.mark.parametrize(
    "name",
    [
        "CATALOG_DATA_FILE",
        "API_BASE_URL",
        # the last word decides, so these four are plain settings
        "MAX_TOKENS",
        "KEYBOARD_LAYOUT",
        "TOKEN_URL",
        "API_KEY_FILE",
        "",
    ],
)
def test_names_that_are_not_a_secret(name: str) -> None:
    assert not is_secret_name(name)


def test_a_typed_token_is_found() -> None:
    assert find_secrets(config_with({"API_TOKEN": "abc123"})) == [
        "one: env API_TOKEN holds a value that somebody typed"
    ]


def test_a_token_with_text_beside_its_variable_is_found() -> None:
    assert len(find_secrets(config_with({"API_TOKEN": "abc${T}"}))) == 1


def test_a_default_for_a_secret_is_found() -> None:
    assert find_secrets(config_with({"API_TOKEN": "${API_TOKEN:-abc}"})) == [
        "one: env API_TOKEN gives the secret API_TOKEN a default value"
    ]


def test_an_empty_default_for_a_secret_is_not_a_finding() -> None:
    assert find_secrets(config_with({"API_TOKEN": "${API_TOKEN:-}"})) == []


def test_a_default_for_an_address_is_not_a_finding() -> None:
    env = {"API_BASE_URL": "${API_BASE_URL:-https://api.example.com}"}
    assert find_secrets(config_with(env)) == []


def test_a_typed_value_under_a_plain_name_is_not_a_finding() -> None:
    assert find_secrets(config_with({"LOG_LEVEL": "debug"})) == []


def test_a_plain_setting_with_a_secret_word_in_it_is_not_a_finding() -> None:
    env = {
        "MAX_TOKENS": "4096",
        "KEYBOARD_LAYOUT": "us",
        "TOKEN_URL": "https://login.example.com/token",
        "API_KEY_FILE": "/run/secrets/key",
    }
    assert find_secrets(config_with(env)) == []


def test_a_default_under_a_secret_key_is_found_for_any_variable() -> None:
    # The variable has a plain name, and it still carries the token.
    assert find_secrets(config_with({"API_TOKEN": "${CATALOG:-abc}"})) == [
        "one: env API_TOKEN gives the secret CATALOG a default value"
    ]
    entry = {
        "type": "http",
        "url": "https://issues.example.com/mcp",
        "headers": {"Authorization": "Bearer ${ISSUES:-abc}"},
    }
    assert find_secrets({"mcpServers": {"one": entry}}) == [
        "one: headers Authorization gives the secret ISSUES a default value"
    ]


def test_a_password_in_an_address_is_found_in_every_field() -> None:
    address = "postgresql://shop:abc@localhost:5432/orders"
    for entry in (
        {"command": "db", "args": ["--dsn", address]},
        {"type": "http", "url": address},
        {"command": "db", "env": {"DSN": address}},
    ):
        config = {"mcpServers": {"one": entry}}
        assert len(find_secrets(config)) == 1


def test_a_password_from_a_variable_is_not_a_finding() -> None:
    address = "postgresql://shop:${DB_PASSWORD}@localhost:5432/orders"
    entry = {"command": "db", "args": ["--dsn", address]}
    assert find_secrets({"mcpServers": {"one": entry}}) == []


def test_a_password_without_a_user_name_is_found() -> None:
    entry = {"command": "cache", "args": ["redis://:abc@localhost:6379"]}
    assert find_secrets({"mcpServers": {"one": entry}}) == [
        "one: args holds a password inside an address"
    ]


def test_a_default_for_a_password_in_an_address_is_found_once() -> None:
    for variable in ("DBPW", "DB_PASSWORD"):
        address = "postgresql://shop:${%s:-abc}@localhost/orders" % variable
        entry = {"command": "db", "args": ["--dsn", address]}
        assert find_secrets({"mcpServers": {"one": entry}}) == [
            f"one: args gives the secret {variable} a default value"
        ]


def test_a_port_in_an_address_is_not_a_password() -> None:
    entry = {"type": "http", "url": "https://mcp.example.com:8443/mcp"}
    assert find_secrets({"mcpServers": {"one": entry}}) == []


def test_a_default_that_carries_a_secret_is_hidden_in_a_report() -> None:
    by_key = config_with({"API_TOKEN": "${CATALOG:-abc}"})
    assert hidden_variables(by_key) == {"CATALOG"}
    said = describe(by_key)
    assert said[0] == "  variable CATALOG: a default, not shown"
    assert "abc" not in "\n".join(said)
    address = "postgresql://shop:${DBPW:-abc}@localhost/orders"
    by_place = {"mcpServers": {"one": {"command": "db", "args": [address]}}}
    assert hidden_variables(by_place) == {"DBPW"}
    assert hidden_variables(load(PROJECT_FILE)) == {"CATALOG_API_TOKEN"}


def test_what_the_check_does_not_look_at() -> None:
    # The README of the example names both: a value after an option
    # of args, and a parameter of an address.
    option = {"command": "search", "args": ["--api-key", "abc123"]}
    parameter = {
        "type": "http",
        "url": "https://search.example.com/mcp?api_key=abc123",
    }
    for entry in (option, parameter):
        assert find_secrets({"mcpServers": {"one": entry}}) == []


def test_report_names_the_variables_and_the_findings() -> None:
    assert report(PROJECT_FILE).splitlines() == [
        "team-setup/.mcp.json",
        "  variable CATALOG_DATA_FILE: default data/products.json",
        "  variable CATALOG_API_TOKEN: no default",
        "  secrets found: 0",
    ]
    lines = report(WRONG_EXAMPLE).splitlines()
    assert "  variable ISSUES_TOKEN: a default, not shown" in lines
    assert "  secrets found: 3" in lines


def test_both_files_are_json_with_the_key_of_claude_code() -> None:
    for path in (PROJECT_FILE, WRONG_EXAMPLE):
        config = json.loads(path.read_text(encoding="utf-8"))
        assert list(config) == ["mcpServers"]
```

### `tests/s07_mcp_config/test_servers.py` (exact content)

```python
"""The two MCP servers of the example, without Claude Code."""

import asyncio
import json

import pytest

from eshopclaude.s07_mcp_config import catalog_server, notes_server
from eshopclaude.s07_mcp_config.catalog_server import (
    TOKEN_VARIABLE,
    find_products,
    load_products,
    permission_error,
    product_schema,
    token_problem,
)
from eshopclaude.s07_mcp_config.notes_server import find_lines
from eshopclaude.shop_data import load_products as shop_products

REFERENCE = "${" + TOKEN_VARIABLE + "}"


def test_no_token_is_a_problem() -> None:
    assert token_problem({}) == (
        "CATALOG_API_TOKEN is not set: the server got no token."
    )
    assert token_problem({TOKEN_VARIABLE: ""}) is not None


def test_the_text_of_the_reference_is_a_problem_and_is_named() -> None:
    problem = token_problem({TOKEN_VARIABLE: REFERENCE})
    assert problem is not None
    assert REFERENCE in problem
    assert TOKEN_VARIABLE in problem


def test_a_value_is_no_problem_and_is_never_repeated() -> None:
    assert token_problem({TOKEN_VARIABLE: "abc"}) is None


def test_products_come_from_the_default_data_file() -> None:
    assert load_products({}) == shop_products()


def test_products_come_from_the_file_of_the_variable(tmp_path) -> None:
    other = tmp_path / "other.json"
    record = {"id": 9, "name": "Cable", "description": "USB", "price": 5.0}
    other.write_text(json.dumps([record]), encoding="utf-8")
    environ = {catalog_server.DATA_VARIABLE: str(other)}
    assert load_products(environ) == [record]


def test_a_relative_data_file_starts_at_the_root_of_the_repository(
    tmp_path, monkeypatch
) -> None:
    # Claude Code starts the server in the folder of the session.
    monkeypatch.chdir(tmp_path)
    assert load_products({}) == shop_products()
    relative = {catalog_server.DATA_VARIABLE: "data/products.json"}
    assert load_products(relative) == shop_products()


def test_search_matches_name_and_description_without_case() -> None:
    products = shop_products()
    assert [p["id"] for p in find_products("KEYBOARD", products)] == [2]
    assert [p["id"] for p in find_products("bluetooth", products)] == [5]
    assert len(find_products("", products)) == len(products)
    assert find_products("no such thing", products) == []


def test_schema_names_the_fields_of_a_product() -> None:
    schema = product_schema(shop_products())
    assert schema["record"] == "product"
    assert schema["records"] == 8
    assert [(f["name"], f["type"]) for f in schema["fields"]] == [
        ("id", "integer"),
        ("name", "string"),
        ("description", "string"),
        ("price", "number"),
    ]


def test_permission_error_has_the_structure_of_the_tool_errors() -> None:
    result = permission_error("a message")
    assert result.is_error is True
    assert json.loads(result.content[0].text) == {
        "errorCategory": "permission",
        "isRetryable": False,
        "message": "a message",
    }


def test_tool_answers_with_products_when_a_token_arrived(
    monkeypatch,
) -> None:
    monkeypatch.setenv(TOKEN_VARIABLE, "abc")
    monkeypatch.delenv(catalog_server.DATA_VARIABLE, raising=False)
    answer = catalog_server.search_products("keyboard")
    assert answer["count"] == 1
    assert answer["products"][0]["name"] == "Mechanical Keyboard"
    assert catalog_server.search_products("no such thing") == {
        "products": [],
        "count": 0,
    }


def test_tool_answers_with_a_permission_error_without_a_token(
    monkeypatch,
) -> None:
    monkeypatch.setenv(TOKEN_VARIABLE, REFERENCE)
    result = catalog_server.search_products("keyboard")
    assert result.is_error is True
    body = json.loads(result.content[0].text)
    assert body["errorCategory"] == "permission"
    assert body["isRetryable"] is False
    assert REFERENCE in body["message"]


def test_resource_needs_the_token_too(monkeypatch) -> None:
    monkeypatch.delenv(TOKEN_VARIABLE, raising=False)
    with pytest.raises(ValueError, match=TOKEN_VARIABLE):
        catalog_server.catalog_schema()
    monkeypatch.setenv(TOKEN_VARIABLE, "abc")
    monkeypatch.delenv(catalog_server.DATA_VARIABLE, raising=False)
    schema = json.loads(catalog_server.catalog_schema())
    assert schema == product_schema(shop_products())


def test_catalog_server_offers_one_tool_and_one_resource() -> None:
    tools = asyncio.run(catalog_server.server.list_tools())
    assert [tool.name for tool in tools] == ["search_products"]
    resources = asyncio.run(catalog_server.server.list_resources())
    assert [str(one.uri) for one in resources] == ["catalog://schema"]
    assert catalog_server.server.name == "catalog"


def test_description_of_the_catalog_tool_answers_the_five_questions() -> None:
    tools = asyncio.run(catalog_server.server.list_tools())
    text = tools[0].description
    for part in (
        "Search the product catalog",  # what it does
        "Use it when",  # when to use it
        'for example "keyboard"',  # the input, with an example
        "the list is empty",  # what comes back when nothing is found
        "Prefer this tool to a text search",  # the neighbour
        "catalog://schema",  # where the fields are
    ):
        assert part in text
    assert len([s for s in text.split(". ") if s.strip()]) >= 4


def test_notes_server_offers_one_tool_and_no_resource() -> None:
    tools = asyncio.run(notes_server.server.list_tools())
    assert [tool.name for tool in tools] == ["search_notes"]
    assert asyncio.run(notes_server.server.list_resources()) == []
    assert notes_server.server.name == "supplier-notes"
    assert "Use it when" in tools[0].description


def test_notes_search_finds_lines_with_their_document() -> None:
    found = find_lines("LEAD TIME")
    assert [one["document"] for one in found] == [
        "alder_offer.md",
        "harbor_dock_terms.md",
        "lotus_port_price_list.md",
    ]
    assert all("lead time" in one["line"].lower() for one in found)
    assert find_lines("no such thing") == []
    assert find_lines("  ") == []
    assert notes_server.search_notes("lead time")["count"] == 3
```

The tests of the script of the runs. They start no Claude Code: they check what the script sets before a run, and when it keeps nothing:

### `tests/s07_mcp_config/test_scripted_run.py` (exact content)

```python
"""The script of the runs: what it sets before it starts Claude Code.

These tests start no Claude Code. The kept runs have their own tests.
"""

import sys
from pathlib import Path
from typing import Any

import pytest

from eshopclaude.s07_mcp_config import scripted_run
from eshopclaude.s07_mcp_config.mcp_config import TEAM_FOLDER
from eshopclaude.s07_mcp_config.scripted_run import (
    CATALOG,
    DATA_VARIABLE,
    NOT_REACHED,
    NOTES,
    OTHER_PROVIDERS,
    PLACEHOLDER_KEY,
    PLACEHOLDER_TOKEN,
    RUNS,
    TOKEN_VARIABLE,
    claude_code,
    is_this_python,
    problem_of,
    run_command,
    run_environment,
    session_options,
)

SPECS = {spec["name"]: spec for spec in RUNS}
SESSIONS = [spec for spec in RUNS if spec["session"]]
CONFIG = Path("folder-of-the-run")


def made_up_run(name: str, status: str = "connected") -> dict[str, Any]:
    """What make_run returns, as far as problem_of reads it."""
    if SPECS[name]["session"] is None:
        return {"name": name, "session": None}
    servers = {CATALOG: ["connected", "project"], NOTES: [status, "user"]}
    return {
        "name": name,
        "session": {"requests": [["ToolSearch"]]},
        "checks": {"session": {"servers": servers}},
    }


def clean_terminal(monkeypatch) -> None:
    for name in (*OTHER_PROVIDERS, TOKEN_VARIABLE, DATA_VARIABLE):
        monkeypatch.delenv(name, raising=False)


def test_a_run_gets_its_own_configuration_folder_and_no_real_key() -> None:
    env = run_environment(CONFIG, False)
    # without this line a run would read and change ~/.claude.json
    assert env["CLAUDE_CONFIG_DIR"] == str(CONFIG)
    assert env["ANTHROPIC_API_KEY"] == PLACEHOLDER_KEY
    assert TOKEN_VARIABLE not in env


def test_a_run_with_a_token_gets_the_placeholder_value() -> None:
    assert run_environment(CONFIG, True)[TOKEN_VARIABLE] == PLACEHOLDER_TOKEN


def test_a_command_starts_the_bundled_claude_code_in_the_team_folder(
    monkeypatch,
) -> None:
    seen: dict[str, Any] = {}

    class Done:
        returncode = 0
        stdout = "ok\n"
        stderr = ""

    def fake_run(argv: list[str], **options: Any) -> Done:
        seen["argv"] = argv
        seen.update(options)
        return Done()

    monkeypatch.setenv("ANTHROPIC_API_KEY", "a-key-of-this-terminal")
    monkeypatch.setattr(scripted_run.subprocess, "run", fake_run)
    answer = run_command(["mcp", "list"], CONFIG, False)
    assert seen["argv"] == [str(claude_code()), "mcp", "list"]
    assert seen["cwd"] == TEAM_FOLDER
    assert seen["env"]["CLAUDE_CONFIG_DIR"] == str(CONFIG)
    assert seen["env"]["ANTHROPIC_API_KEY"] == PLACEHOLDER_KEY
    assert answer == {
        "command": "claude mcp list",
        "exit_code": 0,
        "output": "ok",
    }


@pytest.mark.parametrize("spec", SESSIONS, ids=[s["name"] for s in SESSIONS])
def test_a_session_uses_the_folder_of_the_run_and_the_stand_in(
    spec: dict[str, Any],
) -> None:
    options = session_options("http://127.0.0.1:9", CONFIG, spec)
    assert options.cwd == str(TEAM_FOLDER)
    assert options.setting_sources == ["user", "project"]
    assert options.permission_mode == "dontAsk"
    assert options.env["CLAUDE_CONFIG_DIR"] == str(CONFIG)
    assert options.env["ANTHROPIC_API_KEY"] == PLACEHOLDER_KEY
    assert options.env["ANTHROPIC_BASE_URL"] == "http://127.0.0.1:9"
    has_switch = "ENABLE_TOOL_SEARCH" in options.env
    assert has_switch is not spec["session"]["tool_search"]
    assert (TOKEN_VARIABLE in options.env) is spec["token"]


def test_every_session_names_the_servers_that_must_connect() -> None:
    planned = {s["name"]: s["session"]["connects"] for s in SESSIONS}
    assert planned == {
        "token_not_set": [CATALOG],
        "both_servers": [CATALOG, NOTES],
        "tool_search_default": [CATALOG, NOTES],
    }


def test_a_run_as_planned_has_no_problem() -> None:
    for name in SPECS:
        assert problem_of(made_up_run(name), SPECS[name]) is None


def test_a_server_that_did_not_connect_is_a_problem() -> None:
    spec = SPECS["both_servers"]
    problem = problem_of(made_up_run("both_servers", "failed"), spec)
    assert problem is not None
    assert NOTES in problem and "failed" in problem
    assert "No run was kept" in problem
    # the session does not name the server at all
    run = made_up_run("both_servers")
    del run["checks"]["session"]["servers"][NOTES]
    assert NOTES in (problem_of(run, spec) or "")


def test_a_session_that_reached_no_stand_in_is_a_problem() -> None:
    run = made_up_run("token_not_set")
    run["session"]["requests"] = []
    assert problem_of(run, SPECS["token_not_set"]) == NOT_REACHED


def test_only_the_environment_of_this_script_is_this_python(tmp_path) -> None:
    assert is_this_python(sys.prefix)
    assert not is_this_python(None)
    assert not is_this_python(str(tmp_path))
    assert not is_this_python(str(tmp_path / "no-such-folder"))


def test_the_script_stops_before_the_first_run_with_another_python(
    monkeypatch, tmp_path, capsys
) -> None:
    def no_run(spec: dict[str, Any], work: Path) -> dict[str, Any]:
        raise AssertionError("a run was started")

    clean_terminal(monkeypatch)
    monkeypatch.setattr(scripted_run, "python_of_the_path", lambda: None)
    monkeypatch.setattr(scripted_run, "make_run", no_run)
    monkeypatch.setattr(scripted_run, "FOLDER", tmp_path / "kept")
    assert scripted_run.main() == 1
    said = capsys.readouterr().out
    assert "Activate the virtual" in said and "No run was kept" in said
    assert not (tmp_path / "kept").exists()


def test_no_run_is_kept_when_one_run_has_a_problem(
    monkeypatch, tmp_path, capsys
) -> None:
    made: list[str] = []

    def fake_run(spec: dict[str, Any], work: Path) -> dict[str, Any]:
        made.append(spec["name"])
        failed = spec["name"] == "both_servers"
        return made_up_run(spec["name"], "failed" if failed else "connected")

    clean_terminal(monkeypatch)
    monkeypatch.setattr(scripted_run, "python_of_the_path", lambda: sys.prefix)
    monkeypatch.setattr(scripted_run, "make_run", fake_run)
    monkeypatch.setattr(scripted_run, "FOLDER", tmp_path / "kept")
    assert scripted_run.main() == 1
    # the run after the problem is not made, and no earlier run is kept
    assert made == ["new_clone", "token_not_set", "both_servers"]
    assert "No run was kept" in capsys.readouterr().out
    assert not (tmp_path / "kept").exists()
```

The tests of the kept runs. They pass only after my scripted runs:

### `tests/s07_mcp_config/test_kept_runs.py` (exact content)

```python
"""The four kept scripted runs: what must hold in each of them.

The runs are made with the real Claude Code, and no model:
python -m eshopclaude.s07_mcp_config.scripted_run
"""

import json
import re
from typing import Any

import pytest

from eshopclaude.s07_mcp_config.catalog_server import product_schema
from eshopclaude.s07_mcp_config.scripted_run import (
    ADD_PERSONAL,
    CATALOG,
    CATALOG_TOOL,
    FOLDER,
    NOTES,
    NOTES_TOOL,
    PLACEHOLDER_TOKEN,
    RUNS,
    TOKEN_VARIABLE,
    run_checks,
    run_to_text,
)
from eshopclaude.shop_data import load_products

NAMES = [spec["name"] for spec in RUNS]
SPECS = {spec["name"]: spec for spec in RUNS}
WITH_SESSION = [name for name in NAMES if SPECS[name]["session"]]
REFERENCE = "${" + TOKEN_VARIABLE + "}"
# A path of the computer of the run, or something that looks like a key.
PRIVATE = re.compile(
    r"(?<![A-Za-z])[A-Za-z]:\\|/Users/|/home/|AppData|sk-ant|/tmp/"
)


def kept_json(name: str) -> dict[str, Any]:
    text = (FOLDER / f"{name}.json").read_text(encoding="utf-8")
    return json.loads(text)


def kept_text(name: str) -> str:
    return (FOLDER / f"{name}.txt").read_text(encoding="utf-8")


def results(name: str) -> list[dict[str, Any]]:
    return [
        event
        for event in kept_json(name)["session"]["events"]
        if event["kind"] == "tool result"
    ]


@pytest.mark.parametrize("name", NAMES)
def test_kept_run_text_says_what_the_json_holds(name: str) -> None:
    assert run_to_text(kept_json(name)) == kept_text(name)


@pytest.mark.parametrize("name", NAMES)
def test_kept_run_checks_are_counted_from_the_kept_output(
    name: str,
) -> None:
    run = kept_json(name)
    assert run_checks(run) == run["checks"]


@pytest.mark.parametrize("name", NAMES)
def test_kept_run_is_a_run_of_claude_code_with_todays_plan(
    name: str,
) -> None:
    run = kept_json(name)
    spec = SPECS[name]
    assert run["kind"] == "scripted run"
    assert re.fullmatch(r"\d+\.\d+\.\d+.*", run["claude_code"])
    for key in ("watch", "approved", "trusted", "token"):
        assert run[key] == spec[key]
    wanted = ["claude " + " ".join(one) for one in spec["commands"]]
    assert [one["command"] for one in run["commands"]] == wanted
    assert all(one["exit_code"] == 0 for one in run["commands"])


@pytest.mark.parametrize("name", WITH_SESSION)
def test_kept_run_session_followed_todays_script(name: str) -> None:
    session = kept_json(name)["session"]
    spec = SPECS[name]["session"]
    assert session["script"] == spec["steps"]
    assert session["tool_search"] == spec["tool_search"]
    assert session["raised"] is None
    assert session["result"]["subtype"] == "success"
    assert len(session["requests"]) == len(spec["steps"])
    has_switch = "ENABLE_TOOL_SEARCH" in session["options"]["env"]
    assert has_switch is not spec["tool_search"]


@pytest.mark.parametrize("name", NAMES)
def test_kept_run_holds_no_path_no_key_and_no_token(name: str) -> None:
    for text in (kept_text(name), json.dumps(kept_json(name))):
        assert PRIVATE.search(text) is None
        assert PLACEHOLDER_TOKEN not in text


def test_kept_run_new_clone_waits_for_an_approval() -> None:
    run = kept_json("new_clone")
    assert run["checks"]["listed"][CATALOG] == "pending approval"
    assert run["checks"]["listed"][NOTES] == "not listed"
    assert run["session"] is None


def test_kept_run_new_clone_names_the_missing_variable() -> None:
    run = kept_json("new_clone")
    assert run["checks"]["missing_variables"] == [TOKEN_VARIABLE]
    assert "CATALOG_DATA_FILE" not in run["commands"][0]["output"]


def test_kept_run_token_not_set_is_connected_with_a_warning() -> None:
    checks = kept_json("token_not_set")["checks"]
    assert checks["listed"][CATALOG] == "connected"
    assert checks["missing_variables"] == [TOKEN_VARIABLE]
    assert checks["session"]["servers"] == {
        CATALOG: ["connected", "project"]
    }


def test_kept_run_token_not_set_the_reference_reached_the_server() -> None:
    run = kept_json("token_not_set")
    inside = run["checks"]["session"]
    assert inside["calls"] == [
        {"tool": CATALOG_TOOL, "what": "keyboard", "outcome": "error"}
    ]
    assert inside["reference_reached_the_server"] is True
    (result,) = results("token_not_set")
    assert result["is_error"] is True
    body = json.loads(result["text"])
    assert body["errorCategory"] == "permission"
    assert body["isRetryable"] is False
    assert REFERENCE in body["message"]


def test_kept_run_both_servers_the_user_scope_holds_the_personal_one() -> None:
    run = kept_json("both_servers")
    assert run["commands"][0]["command"] == "claude " + " ".join(ADD_PERSONAL)
    assert "to user config" in run["commands"][0]["output"]
    assert list(run["user_scope"]) == [NOTES]
    entry = run["user_scope"][NOTES]
    assert entry["command"] == "python"
    assert entry["args"] == ["-m", "eshopclaude.s07_mcp_config.notes_server"]


@pytest.mark.parametrize("name", ["both_servers", "tool_search_default"])
def test_kept_run_the_personal_server_went_into_the_folder_of_the_run(
    name: str,
) -> None:
    output = kept_json(name)["commands"][0]["output"]
    (line,) = [
        one for one in output.splitlines() if one.startswith("File modified:")
    ]
    path = line.split(": ", 1)[1]
    assert path.startswith("<folder of the run>")
    assert path.endswith(".claude.json")


def test_kept_run_both_servers_are_connected_in_the_list() -> None:
    checks = kept_json("both_servers")["checks"]
    assert checks["listed"] == {CATALOG: "connected", NOTES: "connected"}
    assert checks["missing_variables"] == []


def test_kept_run_both_servers_are_in_one_session_by_their_scope() -> None:
    inside = kept_json("both_servers")["checks"]["session"]
    assert inside["servers"] == {
        CATALOG: ["connected", "project"],
        NOTES: ["connected", "user"],
    }
    assert sorted(inside["mcp_tools"]) == [CATALOG_TOOL, NOTES_TOOL]
    assert sorted(inside["first_request_mcp_tools"]) == [
        CATALOG_TOOL,
        NOTES_TOOL,
    ]
    assert inside["first_request_has_tool_search"] is False


def test_kept_run_both_servers_every_call_ran() -> None:
    run = kept_json("both_servers")
    calls = run["checks"]["session"]["calls"]
    assert [call["outcome"] for call in calls] == ["ran", "ran", "ran"]
    catalog, notes, schema = results("both_servers")
    found = json.loads(catalog["text"])
    assert [one["name"] for one in found["products"]] == [
        "Mechanical Keyboard"
    ]
    assert json.loads(notes["text"])["count"] == 3
    content = json.loads(schema["text"])["contents"][0]
    assert content["uri"] == "catalog://schema"
    assert json.loads(content["text"]) == product_schema(load_products())


def test_kept_run_tool_search_keeps_the_definitions_back() -> None:
    inside = kept_json("tool_search_default")["checks"]["session"]
    assert inside["servers"] == {
        CATALOG: ["connected", "project"],
        NOTES: ["connected", "user"],
    }
    assert sorted(inside["mcp_tools"]) == [CATALOG_TOOL, NOTES_TOOL]
    assert inside["first_request_mcp_tools"] == []
    assert inside["first_request_has_tool_search"] is True
    assert inside["calls"] == []
```

## Step A6: build and test without the kept runs

```text
python -m compileall -q src
python -m pytest -q --deselect tests/s07_mcp_config/test_kept_runs.py
python -m eshopclaude.s07_mcp_config.mcp_config
```

The second command must end with `471 passed, 30 deselected`. The third command must print exactly this:

```text
The MCP configuration of the team:
team-setup/.mcp.json
  variable CATALOG_DATA_FILE: default data/products.json
  variable CATALOG_API_TOKEN: no default
  secrets found: 0

The wrong example, which Claude Code does not load:
src/eshopclaude/s07_mcp_config/wrong_example/mcp-literal-token.json
  variable ISSUES_TOKEN: a default, not shown
  secrets found: 3
  - catalog: env CATALOG_API_TOKEN holds a value that somebody typed
  - issues: headers Authorization gives the secret ISSUES_TOKEN a default value
  - orders-db: args holds a password inside an address
```

**If a test fails, do not weaken the test and do not change a block "exact content".** Stop, and tell me the name of the test and its error.

## Step A7: stop

Do not commit. Do not start the scripted run: I start it in my own terminal, where no session of Claude Code is around it, with the virtual environment of this repository active. Tell me, in a few lines: the versions of the two packages, the files that you created, the last line of the test run, anything that differs from this prompt, and then this sentence: **"Phase A is done. Make the scripted runs now, then tell me to do phase B."**

# Phase B: after my scripted runs

I start phase B with the words "The scripted runs are done. Do phase B." Then:

## Step B1: look at the kept runs

The folder `scripted/s07-mcp-config/` now holds eight files: a `.txt` and a `.json` file for each of the four runs (`new_clone`, `token_not_set`, `both_servers`, `tool_search_default`). Read the four text files. Do not change them, and do not change the JSON files.

Check three things, and stop and tell me if one does not hold:

1. No file under `scripted/s07-mcp-config/` holds anything that looks like a key or a token, or a path of this computer (for example the name of my user folder, or a drive letter with a backslash).
2. The first line of each text file names `Claude Code 2.1.353 inside claude-agent-sdk 0.2.200`. If it names other versions, tell me both versions, and go on only when I say so.
3. The file `team-setup/.mcp.json` is still as step A3 has it, and the folder `team-setup/` holds no other new file. If it holds a folder `.claude/`, I started `claude` there myself: leave it, check that `git status` does not list it, and tell me.

## Step B2: all tests

```text
python -m compileall -q src
python -m pytest -q
```

It must end with `501 passed`. **If a test of the kept runs fails, do not change the kept files and do not weaken the test.** Stop. Tell me which test failed, and copy from the text file of that run every line from the first line that starts with `$ claude` to the end of the file.

## Step B3: the README files

1. In `README.md` in the root, add one row at the end of the table "Checkpoints": the tag `s07-mcp-config`, and the text ``Section 7: the MCP setup of a team: one server in `.mcp.json` with its token from the environment, one personal server in the user scope, a check for secrets, and four kept scripted runs``.
2. In `README.md` in the root, add one row to the table "Folders", after the row of `s06_reviewer_subagent`: the folder `src/eshopclaude/s07_mcp_config/`, and the text `Section 7: the MCP setup of a team. Its own README says how to run it`.
3. In `README.md` in the root, add one row to the table "Folders", after the row of `.claude/`: the folder `team-setup/`, and the text ``The folder that stands for the root of the repository of the team: its `.mcp.json`, the MCP servers that the whole team gets``.
4. In `README.md` in the root, the line under the table "Folders" says: ``More folders come with the later sections: `team-setup/` and `ci/`.`` Make it: ``One more folder comes with a later section: `ci/`.``
5. In `prompts/README.md`, add one row at the end of the table: the file `14_s07-mcp-config.md`, the tag `s07-mcp-config`, and the text ``Section 7: `team-setup/.mcp.json` with two variables, two small MCP servers, a check for secrets, and four kept scripted runs with their tests``.
6. In `scripted/README.md`, add one row at the end of the table: the folder `s07-mcp-config/`, the text `Section 7: the MCP setup of a team, four runs`, and the command `python -m eshopclaude.s07_mcp_config.scripted_run`.
7. In `scripted/README.md`, in the part "How to read a kept run", put this block before the line that starts with "Where a path of the computer of the run stood", with one empty line before the block and one after it:

```markdown
The runs of Section 7 also hold commands of Claude Code, and three of them hold a session:

- `Answers that the script wrote in the place of a person:` Claude Code asks a person whether it may use a server of `.mcp.json`, and whether the folder is trusted. In a scripted run the script writes each answer into the configuration folder of the run. `not answered`: nobody said yes, as in a new clone.
- `$ claude mcp list`: a command of Claude Code, with its output as it came, indented. No model takes part in a command.
- `Session, first message:` what Claude Code said at the start of a session: each MCP server with its status and its source, and the names of the MCP tools.
- `Claude Code, first request:` how many tool definitions Claude Code sent to the model, and which of them come from an MCP server.
- `Script, tool call:` and `Claude Code, tool result:` a call that the script made in the place of the model, and what Claude Code answered.
```

## Step B4: keep the output, commit and tag

Create `test-runs/s07-mcp-config.txt` with: the date and time, the output of `python --version`, the versions of `claude_agent_sdk` and of `mcp`, the two commands of step B2 and the command `python -m eshopclaude.s07_mcp_config.mcp_config`, each with its exit code and its full output, as this computer printed it.

```text
git add -A
git commit -m "s07-mcp-config: the MCP setup of a team: one server in .mcp.json with its token from the environment, a personal server in the user scope, a check for secrets, and four kept scripted runs"
git tag s07-mcp-config
```

Do not push.

## Step B5: report

Tell me, in a few lines: the last line of the test run, the output of `git log --oneline -3` and of `git tag`, every line `Check:` of the four kept text files, and anything that did not go as this prompt says.

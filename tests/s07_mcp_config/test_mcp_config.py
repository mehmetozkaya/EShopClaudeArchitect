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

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

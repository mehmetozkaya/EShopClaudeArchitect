# Prompt 04: a first agent with the Claude Agent SDK (tag `s03-sdk-agent`)

This prompt builds the second example of Section 3: the same support task as in `s03-loop`, now as one agent of the Claude Agent SDK. It starts from the tag `s03-loop`, and from the commit of the coding exercise CE01 after it.

The example teaches three things:

1. With the Agent SDK the loop is built in: one `query()` call lets the agent take as many turns as it needs.
2. A custom tool is defined with the `@tool` decorator and reaches the agent through an MCP server that runs inside the program. Its full name is `mcp__<server>__<tool>`.
3. `allowed_tools` pre-approves tools. It does not limit the agent to them. `tools` decides which built-in tools the agent has.

This prompt has **two phases**. Between them I make one live run with my API key, in my own terminal. You never need the key, and you never run the live run yourself.

## Rules

1. Work only in this folder, the root of the repository. Change no file in `data/` and no file in `prompts/`. Change no file of `s03-loop` and no file in `exercises/`, except the README files that this prompt names.
2. Create exactly the files of this prompt.
3. Type hints and short docstrings. **Keep every line at 79 characters or less:** the code is shown in a video. Plain code, no tricks.
4. **The installed package decides the names.** This prompt was written from the documentation of 12 Dec 2026. Before you write code, look at the installed package `claude_agent_sdk` (its version, the fields of `ClaudeAgentOptions`, the message classes and their fields, what `@tool` returns). If a name of this prompt does not exist in the package, use the name of the package, and list each such change in your report. Do not guess a name.
5. Never read, print or write an API key, a token or the value of an environment variable. `live_run.py` may only test whether `ANTHROPIC_API_KEY` is set.
6. The Python command is `python`. When a command fails, stop and tell me the error.
7. Do not push.

# Phase A: the code and its tests

## Step A1: check the starting point

Run `git status`, `git tag` (it lists `s00-start` and `s03-loop`) and `python -m pytest -q` (`20 passed`). The only changes that `git status` shows are in `prompts/`: the prompt file of this step and its row in `prompts/README.md`. They are mine: leave them as they are, and commit them with your work.

## Step A2: the package

In `pyproject.toml`, change `dependencies = []` to `dependencies = ["claude-agent-sdk"]`. Then run:

```text
python -m pip install -e ".[dev]"
python -c "import claude_agent_sdk; print(claude_agent_sdk.__version__)"
```

Tell me the version. Then set the dependency to `claude-agent-sdk>=<that version>`.

## Step A3: the tools as SDK tools

Create `src/eshopclaude/s03_agentic_loops/sdk_tools.py`.

- It imports `TOOLS`, `get_customer` and `lookup_order` from `tools.py` of the same folder. The two SDK tools reuse the name, the description and the input schema of the two definitions in `TOOLS`: the same tools, one definition. Build a small dictionary `DEFINITIONS` from `TOOLS`, by name.
- Two tools, each defined with the decorator `@tool(name, description, input_schema)` of `claude_agent_sdk`, and each an `async` function that takes `args: dict[str, Any]` and returns `{"content": [{"type": "text", "text": <the result as a JSON string>}]}`:
  - `get_customer_tool`: calls `get_customer(args["email"])`.
  - `lookup_order_tool`: calls `lookup_order(args["order_id"])`.
- `SERVER_NAME = "ordering"`.
- `ordering_server = create_sdk_mcp_server(name=SERVER_NAME, version="1.0.0", tools=[get_customer_tool, lookup_order_tool])`.

## Step A4: the agent

Create `src/eshopclaude/s03_agentic_loops/sdk_agent.py`. It imports `SYSTEM_PROMPT` from `loop.py`: the agent has the same system prompt as the loop.

The heart of it is this code (exact content, with the imports and the docstrings around it; keep the comments):

```python
ALLOWED_TOOLS = [
    "mcp__ordering__get_customer",
    "mcp__ordering__lookup_order",
]
MAX_TURNS = 8


def build_options(max_turns: int = MAX_TURNS) -> ClaudeAgentOptions:
    """The configuration of the support agent."""
    return ClaudeAgentOptions(
        system_prompt=SYSTEM_PROMPT,
        mcp_servers={SERVER_NAME: ordering_server},
        tools=[],  # no built-in tool: only the tools of our server
        allowed_tools=ALLOWED_TOOLS,  # these run without a prompt
        permission_mode="dontAsk",  # never ask: deny what is not allowed
        max_turns=max_turns,  # a safety limit, not the way a run ends
    )


async def run_support_agent(
    question: str, max_turns: int = MAX_TURNS
) -> tuple[list[Any], str | None]:
    """Run the agent. Return its messages and the error text, if any."""
    messages: list[Any] = []
    try:
        options = build_options(max_turns)
        async for message in query(prompt=question, options=options):
            messages.append(message)
    except Exception as error:  # query() raises after an error result
        return messages, str(error)
    return messages, None
```

## Step A5: the live run script

Create `src/eshopclaude/s03_agentic_loops/live_run.py`. I start it with `python -m eshopclaude.s03_agentic_loops.live_run`. It calls the real model, so it costs a little money. You do not run it.

- First it tests whether the environment variable `ANTHROPIC_API_KEY` is set. If not, it prints `ANTHROPIC_API_KEY is not set. Set it in this terminal first. See live/README.md.` and ends with exit code 1. It never prints the value.
- It makes two runs with `run_support_agent`, one after the other, with this question (exact content): `Hi, I am Anna Keller, anna.keller@example.com. Where is my order 5001?`
  - Run 1, the order question: the default turn limit. It is kept as `live/s03-sdk-agent/order_question.json` and `live/s03-sdk-agent/order_question.txt`.
  - Run 2, the turn limit: `max_turns=1`. It is kept as `live/s03-sdk-agent/turn_limit.json` and `live/s03-sdk-agent/turn_limit.txt`.
- The JSON file of a run holds:
  - `"kind": "live run"`, `"date"` (UTC, ISO format), `"command"` (the command above), `"python"` (the version), `"sdk"` (the version of `claude_agent_sdk`), `"question"`.
  - `"options"`: `tools`, `allowed_tools`, `permission_mode`, `max_turns`, the names of the MCP servers, and the system prompt.
  - `"model"`: the model that the run itself reports, taken from its messages. Not a name typed in the code.
  - `"messages"`: every message of the run, in order. Each one is a dictionary with `"type"` (the class name of the message) and its fields, with every content block as a dictionary with its own `"type"`. Use `dataclasses.asdict` where it fits. For the first system message (the subtype `init`), keep only these keys of its data, when they exist: `model`, `tools`, `mcp_servers`, `permissionMode`, `apiKeySource`, `claude_code_version`. Leave out everything else of it, such as paths and the session id.
  - `"raised"`: the error text that `run_support_agent` returned, or `null`.
- The text file of a run is the same run for a reader, one line per event, in this form:

```text
Live run of 2026-12-12T10:05:00Z, model <model>, claude-agent-sdk <version>
Command: python -m eshopclaude.s03_agentic_loops.live_run
Options: tools=[], allowed_tools=[...], permission_mode=dontAsk, max_turns=8
Tools that the run reports: [...]
User: Hi, I am Anna Keller, anna.keller@example.com. Where is my order 5001?
Assistant, tool call: mcp__ordering__get_customer {"email": "..."}
Tool result: {...}
Assistant, text: ...
Result: subtype=success, num_turns=3, stop_reason=end_turn, cost=0.0123 USD
Result text: ...
```

  A thinking block is one line `Assistant, thinking (not kept)`, without its text. When the run raised an error, the last line is `Raised: <the error text>`.
- The script prints each text file to the terminal after its run, and at the end the line `Kept: live/s03-sdk-agent/ (2 runs)`.
- It writes nothing else, and it never writes into `tests/`.

Create `live/README.md` (exact content):

````markdown
# Live runs

A live run is one real call of a Claude model with the code of a lecture. Its output is kept here as it came, with its date, its model and its command. Nothing in this folder is typed by hand.

Compare: the tests of this repository use prepared responses, in `tests/`. A prepared response proves the code. Only a live run shows what a model did.

| Folder | Lecture | Command |
| --- | --- | --- |
| `s03-sdk-agent/` | Section 3: a first agent with the Agent SDK | `python -m eshopclaude.s03_agentic_loops.live_run` |

## Make a live run yourself

You do not need to: the kept runs are here. If you want to, you need an API key from the Claude Console. A live run is billed to that key.

Set the key in your terminal, for this terminal only, and start the run.

Windows (PowerShell):

```text
$env:ANTHROPIC_API_KEY = "your-api-key"
python -m eshopclaude.s03_agentic_loops.live_run
```

macOS and Linux:

```text
export ANTHROPIC_API_KEY=your-api-key
python -m eshopclaude.s03_agentic_loops.live_run
```

Never write the key into a file of the repository. A new run writes over the kept files of its folder: use `git diff` to compare, and `git checkout live/` to get the kept runs back.
````

## Step A6: the tests of phase A

Create `tests/s03_agentic_loops/test_sdk_agent.py`. No test calls a model. One test function for each line. Where a handler is async, run it with `asyncio.run`.

1. The two SDK tools have the names, the descriptions and the input schemas of the two definitions in `TOOLS`.
2. The handler of `get_customer_tool` returns one text block, and its JSON holds the buyerId `buyer-1001` for `anna.keller@example.com`.
3. The handler of `lookup_order_tool` returns one text block, and its JSON holds the status `Shipped` for the order 5001.
4. The options hold exactly one MCP server, under the name `ordering`.
5. The options have no built-in tool (`tools` is an empty list), they pre-approve exactly `mcp__ordering__get_customer` and `mcp__ordering__lookup_order`, and the permission mode is `dontAsk`.
6. The options hold the system prompt of the loop and the turn limit 8, and `build_options(1)` holds the turn limit 1.

Create `tests/s03_agentic_loops/test_kept_runs.py`. It reads the JSON files in `live/s03-sdk-agent/`. Every test name holds the words `kept_run`.

7. `test_kept_run_of_the_order_question_names_date_model_and_command`: the three fields are not empty, and `kind` is `live run`.
8. `test_kept_run_of_the_order_question_ends_with_a_success_result`: the last message with the type `ResultMessage` has the subtype `success`, and `raised` is null.
9. `test_kept_run_of_the_order_question_calls_lookup_order_by_its_full_name`: one tool call of the run has the name `mcp__ordering__lookup_order`.
10. `test_kept_run_with_turn_limit_one_ends_with_error_max_turns`: the result message of `turn_limit.json` has the subtype `error_max_turns`.

## Step A7: build and test, without the kept runs

```text
python -m compileall -q src
python -m pytest -q -k "not kept_run"
```

The second command must end with `26 passed, 4 deselected`.

## Step A8: stop

Do not commit. Tell me, in a few lines: the version of the SDK, the files that you created, the last line of the test run, every name that differs from this prompt (rule 4), and then this sentence: **"Phase A is done. Make the live run now, then tell me to do phase B."**

# Phase B: after my live run

I start phase B with the words "The live run is done. Do phase B." Then:

## Step B1: look at the kept runs

Read the two text files in `live/s03-sdk-agent/`. Do not change them, and do not change the JSON files. Check that no file under `live/` holds anything that looks like a key or a token (for example a string that starts with `sk-`). If one does, stop and tell me.

## Step B2: all tests

```text
python -m compileall -q src
python -m pytest -q
```

It must end with `30 passed`. **If a test of the kept runs fails, do not change the kept files and do not weaken the test.** Stop, and tell me which test failed and what the kept run shows instead. The lecture shows what the run did.

## Step B3: the README files

In the root `README.md`, add one row to the table "Checkpoints" and one row to the table "Folders", and remove `live/` from the sentence "More folders come with the later sections":

```text
| `s03-sdk-agent` | Section 3: the same support task as one agent of the Claude Agent SDK, with two custom tools and a kept live run |
```

```text
| `live/` | The kept output of every live run, with its date, its model and its command |
```

In `src/eshopclaude/s03_agentic_loops/README.md`, add this part at the end (exact content):

````markdown
## The same task with the Claude Agent SDK

- `sdk_tools.py`: the same two tools as SDK tools. Each has a name, a description, an input schema and a handler. One MCP server holds both, and it runs inside the program.
- `sdk_agent.py`: the configuration of the agent, and one `query()` call. The loop is built in.
- `live_run.py`: one live run with a real model. Its kept output is in `live/s03-sdk-agent/`.

```text
git checkout s03-sdk-agent
python -m pip install -e ".[dev]"
python -m pytest tests/s03_agentic_loops -q
```

You should see the tests pass. They need no API key: they check the tools, the options and the kept runs.

Read the kept runs in `live/s03-sdk-agent/`: `order_question.txt` ends with a result of the subtype `success`, and `turn_limit.txt`, with a turn limit of 1, ends with `error_max_turns`. To make a live run yourself, see `live/README.md`.

What the kept runs show, as they came on 12 Dec 2026:

- The agent had only the two tools of our server: `tools=[]` removed every built-in tool.
- The answer in `order_question.txt` gives the prices in euro. No tool result holds a currency, so the model guessed one. A tool result should carry its unit.
- With a turn limit of 1, `turn_limit.txt` reports `num_turns=2` and the stop reason `tool_use`: the run ended at its limit, in the middle of the work, and `query()` raised an error after the result.
- Both runs start with two messages of a `SessionStart` hook. They come from the set-up of the computer where the run was made, not from this code.
- The field `model_usage` of each result names a second, small model beside the model of the run. The run does not say what it was used for.
````

## Step B4: keep the output, commit and tag

Create `test-runs/s03-sdk-agent.txt` with: the date and time, the output of `python --version`, the version of `claude_agent_sdk`, and the two commands of step B2 with their exit codes and their full output, as this computer printed it.

```text
git add -A
git commit -m "s03-sdk-agent: the support agent with the Agent SDK, two custom tools and a kept live run"
git tag s03-sdk-agent
```

Do not push.

## Step B5: report

Tell me, in a few lines: the last line of the test run, the output of `git log --oneline -3` and of `git tag`, the result line of each of the two kept runs, and anything that did not go as this prompt says.

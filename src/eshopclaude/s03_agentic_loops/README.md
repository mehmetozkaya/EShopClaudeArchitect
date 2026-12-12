# Section 3: the agentic loop (task statement 1.1)

The support agent of the EShopClaude shop answers one question: "Where is my order?" It needs two tools for it: `get_customer` and `lookup_order`.

## What the example shows

- `loop.py`: the loop. It goes on while `stop_reason` is `tool_use`. Any other stop reason ends it, and only `end_turn` counts as a completed answer. After every tool turn it adds two messages to the history: the content of the assistant, and one `tool_result` block for each `tool_use` block. A tool that fails gets its `tool_result` too, with `is_error`: it does not end the loop.
- `tools.py`: the two tool definitions, each with a name, a description and an input schema, and the code that runs them on the shop data.
- `wrong_loop.py`: a loop with the wrong stop condition. It ends at the first response that holds text. Here that is the first response, so it ends before any tool has run.
- `../scripted_model.py`: the model as a script. The tests use prepared responses in the shape of the API. No model is called, so you need no API key.

## Run it yourself

Set up the repository once, as the README in the root says. Then:

```text
git checkout s03-loop
python -m pytest tests/s03_agentic_loops -q
python -m eshopclaude.s03_agentic_loops.demo
```

## What you should see

- The tests pass.
- The demo prints three responses for the correct loop: two with `stop_reason=tool_use`, then one with `stop_reason=end_turn`. It ends after 2 tool turns.
- The wrong loop ends after response 1, with no tool result and no answer about the order.

The responses in the demo are prepared responses. They show how the code works, not what a model answers.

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

# Section 3: the agentic loop (task statement 1.1)

The support agent of the EShopClaude shop answers one question: "Where is my order?" It needs two tools for it: `get_customer` and `lookup_order`.

## What the example shows

- `loop.py`: the loop. It goes on while `stop_reason` is `tool_use`. Any other stop reason ends it, and only `end_turn` counts as a completed answer. After every tool turn it adds two messages to the history: the content of the assistant, and one `tool_result` block for each `tool_use` block. A tool that fails gets its `tool_result` too, with `is_error`: it does not end the loop. The content goes back unchanged for a reason: today's models can also send thinking blocks, and the API needs them back as they came, together with the tool results.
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

## Your own loop with a real model (optional)

`run_support_loop` gets the function that calls the model as an argument. In the tests and in the demo this function is a script. `live_loop.py` gives it the real call, `client.messages.create` of the package `anthropic`, the Client SDK. Nothing in the loop changes.

This part is on `main`, and not at the tags of Section 3. It needs an API key, and it costs a few cents. Set the key first, as `live/README.md` says. Then:

```text
git checkout main
python -m pip install -e ".[live]"
python -m eshopclaude.s03_agentic_loops.live_loop
```

You should see one line for each response with its stop reason, the tool calls and their results, and at the end `Result: stop_reason=end_turn` and `Kept: live/s03-own-loop/ (1 run)`. If you write your own version of `run_support_loop` first (step 2 of lab 1), this command runs your loop.

Our kept run is in `live/s03-own-loop/`: `order_question.txt` for a reader, and `order_question.json` with every block.

What the kept run shows, as it came:

- Three responses: two with `stop_reason=tool_use`, then one with `stop_reason=end_turn`, after 2 tool turns. The loop read only the stop reason, as in the tests.
- The model called `get_customer` first and then `lookup_order`. The system prompt asks for this order, and nothing in the loop forces it.
- The input grows with each call: 755, 868 and 1,151 tokens. Each request holds the whole history.
- The answer gives the prices without a currency, because no tool result names one. In the kept run of the SDK agent (the next part) the model guessed euro. Each one is a single run, and it proves nothing about the next one.
- No response of this run held a thinking block. Another run can hold one, and the loop sends it back unchanged.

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

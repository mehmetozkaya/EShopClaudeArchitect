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

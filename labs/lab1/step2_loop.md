# Lab 1, step 2: the agentic loop

**The exercise of the guide:** implement an agentic loop that checks `stop_reason`: it goes on at `"tool_use"`, and it ends at `"end_turn"`.

## Goal

The agent answers an order question with its tools. The loop decides by the stop reason of each response, and not by the text.

## What you build

1. The loop by hand, on the Messages API: send the request, run the tools when the stop reason is `"tool_use"`, add the results to the history, and stop when the stop reason is `"end_turn"`.
2. The same task as one agent of the Claude Agent SDK. There the loop is built in.

## Reference code

- `src/eshopclaude/s03_agentic_loops/loop.py`: the loop by hand. Its tests run it with prepared responses.
- `src/eshopclaude/s06_tool_design/support_agent.py`: the options of the SDK agent, with the four tools of step 1.

## Check, without a key

```text
python -m pytest tests/s03_agentic_loops -q
python -m eshopclaude.s03_agentic_loops.demo
```

## Recorded output

`recorded/step2_order_status.txt` and `recorded/step2_order_status.json`: a kept live run. The customer asks where a keyboard is, and gives no order number.

## Look at

- The order of the tool calls. `get_customer` returns `orderIds`, and `lookup_order` reads an order.
- The line `Result:` at the end: the run ends with `stop_reason=end_turn`.
- The run has no ending by a text such as "done": the SDK loop ends when the model calls no tool.

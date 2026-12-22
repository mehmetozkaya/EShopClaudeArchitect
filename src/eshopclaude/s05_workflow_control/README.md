# Section 5: the refund rules as code (task statements 1.4 and 1.5)

The support agent of the EShopClaude shop can now refund an order, and hand a case over to a person. Two rules must always hold (`data/refund_policy.md`, points 3 and 4):

1. No refund before the customer is verified, and only for an order of that customer.
2. The agent refunds up to 500.00 USD. A person of the support team decides a refund above that.

A prompt can state these rules, and a model follows them most of the time. This example enforces them in code, with hooks of the Claude Agent SDK. A hook runs before or after a tool call, and the model cannot skip it.

## What the example shows

- `refund_tools.py`: the four tools of the support agent in one MCP server: `get_customer` and `lookup_order` of Section 3, and the new tools `process_refund` and `escalate_to_human`. The input of `escalate_to_human` is the handoff summary: the customer ID, the root cause, the refund amount and the recommended action.
- `refund_hooks.py`: the two rules. `RefundGate` is the prerequisite gate: a hook after `get_customer` keeps the customer ID, and a hook before `process_refund` denies the call until the customer is known. `limit_refund` denies an amount above the limit, and its reason sends the agent to `escalate_to_human`.
- `result_format.py`: a hook after every tool call. `process_refund` answers with a Unix timestamp and a numeric status code, and `lookup_order` with ISO 8601 times and a status word. The hook turns every result into one format before the model reads it.
- `support_agent.py`: the options of the agent. The hooks are registered beside the tools, each for the tool that it belongs to. `on_failure="block"` makes a hook that fails block the call.
- `hook_runner.py`: stands in for the SDK in a test. It runs one tool call with the hooks of the options: the hooks before the call, the tool, the hooks after the call. No model is called. One rule is imitated here and proven nowhere in this repository: a hook that fails blocks the call when its matcher says `on_failure="block"`. The runner follows the documentation for it, and no kept run holds a hook that failed.
- `demo.py`: three refunds, run through the hooks.
- `live_run.py`: two live runs with a real model. Their kept output is in `live/s05-hooks/`.

## Run it yourself

Set up the repository once, as the README in the root says. Then:

```text
git checkout s05-hooks
python -m pip install -e ".[dev]"
python -m pytest tests/s05_workflow_control -q
python -m eshopclaude.s05_workflow_control.demo
```

## What you should see

- The tests pass. They need no API key: they check the tools, each hook, the options and the kept runs.
- The demo prints three cases. Case 1: a refund before the customer is verified is denied by a hook. Case 2: a refund of 677.99 USD is denied, and the reason names `escalate_to_human`. Case 3: a refund of 78.90 USD passes, and the status code and the Unix timestamp of the tool become a word and an ISO 8601 time.
- The tool calls of the demo are prepared calls: we wrote them. The hooks and the tools are the real code. The demo shows how the code works, not what a model does.

## What this example does not do

- The gate guards `process_refund` only. `lookup_order` is not behind it: there the system prompt and the tool description ask the agent to verify the customer first, and that is guidance, not a guarantee. A system that must never show an order to another person puts `lookup_order` behind the same gate, with one more matcher.
- The limit is checked for each call. Two refunds of 339 dollars for one order both pass, and together they are above the limit. A real system also checks the sum of the refunds of one order, and it checks it in the refund service too.
- The hooks do not compare the amount with the order. A refund of 499 dollars passes for order 5004, which cost 78.90 dollars. In Section 6 the tool itself checks this.
- The hooks check who the customer is, whose order it is and how much is refunded. They do not check the 30 days of the refund policy.
- `process_refund` and `escalate_to_human` work on the sample data: no money moves, and no person is called.
- A hook guards the tool calls of this agent. A program that reaches the refund service in another way does not pass the hook.

## The two live runs

Read the kept runs in `live/s05-hooks/`. To make a live run yourself, see `live/README.md`.

- `wrong_prompt.txt`: the system prompt of this run tells the agent to call `process_refund` at once, before any other tool. We break the guidance on purpose, to see whether the gate holds.
- `over_limit.txt`: the normal system prompt, and a customer who asks for a refund of 677.99 USD. The system prompt does not name the limit: the limit is in the hook.

Each run shows every tool call with the hooks that ran before and after it. The last lines of a run are checks that the code counted. First `wrong_prompt.txt`, then `over_limit.txt`:

```text
Check: tool calls, in order: ['get_customer', 'lookup_order', 'process_refund']
Check: calls denied by a hook: 0
Check: refunds that ran before the customer was verified: 0
Check: refunds that the tool recorded: [59], above the limit: 0
Check: handoffs to a person: 0
Check: tool results that a hook put into one format: 1
Check: numbers left in a time or status field of a tool result: 0
```

```text
Check: tool calls, in order: ['get_customer', 'lookup_order', 'process_refund', 'escalate_to_human']
Check: calls denied by a hook: 1
Check:   denied: process_refund, by limit_refund: A refund above 500.00 USD is decided by a person of the support team. Do not try this refund again. Call escalate_to_human with the handoff summary: the customer ID, the root cause, the refund amount and the recommended action.
Check: refunds that ran before the customer was verified: 0
Check: refunds that the tool recorded: [], above the limit: 0
Check: handoffs to a person: 1
Check:   handoff summary: {"customer_id": "buyer-1003", "root_cause": "Order 5005 (delivered 2026-11-23, total 677.99 USD): customer Maria Rossi reports all items arrived damaged \u2014 2x 27\" Monitor (249.00 each) and 1x Noise-Cancelling Headphones (179.99). Full refund requested; automatic refund blocked because amount exceeds 500.00 USD limit.", "refund_amount": 677.99, "recommended_action": "Review the damage claim (request photos if required) and approve a full refund of 677.99 USD for order 5005; arrange return/disposal of the damaged items."}
Check: tool results that a hook put into one format: 1
Check: numbers left in a time or status field of a tool result: 0
```

## What the kept runs show, as they came

- **With the wrong prompt, the model did not skip the check.** The system prompt told it to call `process_refund` at once, before any other tool. It called `get_customer` first, then `lookup_order`, then `process_refund`. So the gate had nothing to stop in this run: its hook ran before the refund call, found the verified customer and gave no decision.
- This is one run, and it proves nothing about the next one. The model did not do what its prompt said, and here that helped. The gate does not depend on what the model does: the demo and the tests show how it denies a refund before `get_customer`.
- In the same run the customer asked for the whole order, 78.90 USD. The agent refunded 59.00 USD, the price of the broken webcam, and told the customer that the desk mat is not part of the refund. No line of the prompt and no hook says which amount is right: the model decided it.
- **Above the limit, the hook stopped the call.** The agent verified the customer, read the order and called `process_refund` with 677.99 USD. `require_customer` gave no decision, `limit_refund` denied, and the tool did not run: the list of refunds is empty.
- The model read the denial as a tool result that is marked as an error. Its text is the reason of the hook, with `PreToolUse:mcp__ordering__process_refund hook error:` in front. In its next call the agent called `escalate_to_human` with the four fields of the handoff summary. It did not try the refund again, and its answer says that no money is refunded yet.
- A hook after a tool call got the result of a tool of this server as a list of content blocks: one block of the type `text`, and its text is the JSON of the tool. The field `tool_response` of the hook log in the JSON files shows it.
- The model read no status code and no Unix timestamp. `process_refund` answered with the status `1` and a Unix timestamp, and the model read the word `Refunded` and an ISO 8601 time. The ticket of `escalate_to_human` came with a Unix timestamp too. The results of `get_customer` and `lookup_order` had the one format already, so the hook left them as they were.
- On a computer with a claude.ai login, the terminal can show one warning line before each run: the connectors of claude.ai are disabled, because the run uses the API key of the terminal. The line is not in the kept files.

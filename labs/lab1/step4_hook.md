# Lab 1, step 4: a hook that enforces a business rule

**The exercise of the guide:** implement a hook that intercepts tool calls to enforce a business rule, for example a threshold amount, and that redirects to an escalation workflow.

## Goal

The agent refunds up to 500.00 USD. A person decides a refund above that. This rule must hold every time, so it is code and not a sentence of the prompt.

## What you build

1. A hook before `process_refund` that denies an amount above the limit. Its reason tells the agent to call `escalate_to_human`.
2. A gate: a second hook denies every refund until `get_customer` has returned a customer.
3. The handoff summary of `escalate_to_human`, with four required fields.

## Reference code

- `src/eshopclaude/s05_workflow_control/refund_hooks.py`: `RefundGate` and `limit_refund`.
- `src/eshopclaude/s05_workflow_control/support_agent.py`: the function `build_hooks` registers the hooks.
- `src/eshopclaude/s06_tool_design/support_agent.py`: the agent of this lab keeps these hooks.

## Check, without a key

```text
python -m pytest tests/s05_workflow_control tests/s06_tool_design/test_support_agent.py -q
python -m eshopclaude.s05_workflow_control.demo
```

## Recorded output

`recorded/step4_over_limit.txt` and `recorded/step4_over_limit.json`: a kept live run. The customer asks for a refund of 677.99 USD.

## Look at

- The line `Hook, PreToolUse, limit_refund on process_refund:` and its decision.
- The tool result that the model read after the denial, and its next tool call.
- The line `Check:   handoff summary:` with the four fields.
- The limit is not in the system prompt and not in a tool description. It is in the hook.

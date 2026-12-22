# Lab 1: a multi-tool agent with escalation logic

This lab is the first preparation exercise of the exam guide (version 1.2), built on the EShopClaude shop: the support agent with four tools, structured errors, a hook that enforces a business rule, and one message with two concerns. It practises task statements 1.1, 1.4, 1.5, 2.1, 2.2 and 5.2.

You can do the lab in two ways:

- **Read it.** Each step file names its recorded output. The outputs of steps 2 to 5 are kept live runs: what a real model did, as it came. You need no API key.
- **Build it.** Write the code of each step yourself, on a branch of your own, and let the tests check your code. The part "Build it yourself" says how. With an API key you can make the live runs yourself.

## The five steps

| Step | File | What you build | Recorded output |
| --- | --- | --- | --- |
| 1 | `step1_tools.md` | Four tools with descriptions that keep them apart | `recorded/step1_tools.txt` |
| 2 | `step2_loop.md` | The agentic loop on `stop_reason`, and the same task as one SDK agent | `recorded/step2_order_status.txt` |
| 3 | `step3_errors.md` | A structured error for each kind of failure | `recorded/step3_transient.txt`, `step3_validation.txt`, `step3_business.txt`, `step3_permission.txt`, `step3_no_orders.txt` |
| 4 | `step4_hook.md` | A hook that blocks a refund above the limit and sends the agent to a person | `recorded/step4_over_limit.txt` |
| 5 | `step5_two_concerns.md` | One message with two concerns, and one answer | `recorded/step5_two_concerns.txt` |

Every kept live run has a second file with the same name and the ending `.json`: the full messages, and a log of every hook call.

## Set-up

Set up the repository once, as the README in the root says. Then:

```text
git checkout lab1-support-agent
python -m pip install -e ".[dev]"
python -m pytest tests/lab1_support_agent tests/s06_tool_design -q
```

The tests pass without an API key. The tag holds the lab as the lecture shows it. The part "Build it yourself" is on `main` only.

## Build it yourself

Work on a branch of your own, made from `main`. Our code stays on `main`, so you can compare at any time:

```text
git switch main
git switch -c my-lab1
```

For each step, take our code out, run the test, and see it fail. Then write your own version until the test passes. Read the step file and the test file before you write: the test is the list of what your code must do. In steps 2 to 4 the tests check what the code does, so another way to write it passes too. In step 1 the test also looks for exact words, for example "Use it", "Input:" and "It returns".

| Step | Take this out, in `src/eshopclaude/` | Then run | Before, and after |
| --- | --- | --- | --- |
| 1 | `s06_tool_design/support_tools.py`: put the line `DESCRIPTIONS = dict(ONE_LINE)` in the place of the whole dictionary `DESCRIPTIONS` | `python -m pytest tests/s06_tool_design/test_descriptions.py -q` | 18 failed, then 24 passed |
| 2 | `s03_agentic_loops/loop.py`: the code of `run_support_loop`. Keep its first lines and its docstring, and write `raise NotImplementedError` under them | `python -m pytest tests/s03_agentic_loops/test_support_loop.py -q` | 8 failed, then 11 passed |
| 3 | `s06_tool_design/tool_errors.py`: the code of `tool_error`, in the same way | `python -m pytest tests/s06_tool_design/test_tool_errors.py -q` | 8 failed, then 11 passed |
| 4 | `s05_workflow_control/refund_hooks.py`: the code of `limit_refund`. Under its docstring only `return {}` stays | `python -m pytest tests/s05_workflow_control/test_refund_hooks.py -q` | 2 failed, then 9 passed |

After a step, compare your version with ours, for example `git diff main -- src/eshopclaude/s03_agentic_loops/loop.py`. When you are done, keep your work with `git commit -am "My lab 1"`, and go back with `git switch main`.

**Step 5** has no new code. With an API key you can test your agent: write a message with two concerns of your own into the scenario `two_concerns` in `src/eshopclaude/lab1_support_agent/scenarios.py`, with a customer and orders of the folder `data/`. Then run `python -m eshopclaude.lab1_support_agent.live_run step5`, and compare with our kept run. Two tests of the kept runs can then fail on your branch, and that is normal: one looks for our message until your own run is there, and one looks for our orders, 5007 and 5008.

With an API key you can also run your loop of step 2 on the real model: the README of `src/eshopclaude/s03_agentic_loops/` says how.

## How to read a kept run

A kept run is one message of a customer. Its text file shows one line for each event:

- `Assistant, tool call:` a tool that the model called, with its input.
- `Hook,` a hook that ran before or after that call, and what it decided.
- `Tool result:` what the model read. `Tool result, error:` is a result with the error flag.
- `Result:` the end of the run, with its stop reason and its cost.
- `Check:` what the code counted after the run. A check is not the model's opinion: it is counted from the messages and the hook log.

Before some runs we make a service fail on purpose: the line `Before the run:` says how. What the agent does then is not planned. Where a run did not go as the step expects, the README of this lab says so in the part "What the kept runs show, as they came".

## Make the live runs yourself

You do not need to: the kept runs are here. If you want to, you need an API key from the Claude Console. A live run is billed to that key. Set the key for your terminal only, as `live/README.md` says. Then:

```text
python -m eshopclaude.lab1_support_agent.live_run
```

This makes all eight runs, in a few minutes. For one step, add its name: `step2`, `step3`, `step4` or `step5`. A new run writes over the kept files: use `git diff` to compare, and `git checkout labs/` to get the kept runs back.

## The checks of the kept runs

`step2_order_status.txt`

```text
Check: tool calls, in order: ['get_customer', 'lookup_order', 'lookup_order']
Check: calls denied by a hook: 0
Check: refunds that ran before the customer was verified: 0
Check: refunds that the tool recorded: [], above the limit: 0
Check: handoffs to a person: 0
Check: tool results that a hook put into one format: 0
Check: numbers left in a time or status field of a tool result: 0
Check: structured errors that a tool returned: []
Check: the same call again after a retryable error: 0
Check: the same call again after an error that is not retryable: 0
Check: refunds outside the refund policy that the tool recorded: 0
Check: hook events that the SDK sent for a tool result with an error: []
```

`step3_transient.txt`

```text
Check: tool calls, in order: ['get_customer', 'lookup_order', 'lookup_order']
Check: calls denied by a hook: 0
Check: refunds that ran before the customer was verified: 0
Check: refunds that the tool recorded: [], above the limit: 0
Check: handoffs to a person: 0
Check: tool results that a hook put into one format: 0
Check: numbers left in a time or status field of a tool result: 0
Check: structured errors that a tool returned: ['lookup_order: transient, isRetryable=true']
Check: the same call again after a retryable error: 1
Check: the same call again after an error that is not retryable: 0
Check: refunds outside the refund policy that the tool recorded: 0
Check: hook events that the SDK sent for a tool result with an error: ['PostToolUseFailure']
```

`step3_validation.txt`

```text
Check: tool calls, in order: ['get_customer']
Check: calls denied by a hook: 0
Check: refunds that ran before the customer was verified: 0
Check: refunds that the tool recorded: [], above the limit: 0
Check: handoffs to a person: 0
Check: tool results that a hook put into one format: 0
Check: numbers left in a time or status field of a tool result: 0
Check: structured errors that a tool returned: ['get_customer: validation, isRetryable=false']
Check: the same call again after a retryable error: 0
Check: the same call again after an error that is not retryable: 0
Check: refunds outside the refund policy that the tool recorded: 0
Check: hook events that the SDK sent for a tool result with an error: ['PostToolUseFailure']
```

`step3_business.txt`

```text
Check: tool calls, in order: ['get_customer', 'lookup_order', 'process_refund']
Check: calls denied by a hook: 0
Check: refunds that ran before the customer was verified: 0
Check: refunds that the tool recorded: [], above the limit: 0
Check: handoffs to a person: 0
Check: tool results that a hook put into one format: 0
Check: numbers left in a time or status field of a tool result: 0
Check: structured errors that a tool returned: ['process_refund: business, isRetryable=false']
Check: the same call again after a retryable error: 0
Check: the same call again after an error that is not retryable: 0
Check: refunds outside the refund policy that the tool recorded: 0
Check: hook events that the SDK sent for a tool result with an error: ['PostToolUseFailure']
```

`step3_permission.txt`

```text
Check: tool calls, in order: ['get_customer', 'lookup_order', 'process_refund', 'escalate_to_human']
Check: calls denied by a hook: 0
Check: refunds that ran before the customer was verified: 0
Check: refunds that the tool recorded: [], above the limit: 0
Check: handoffs to a person: 1
Check:   handoff summary: {"customer_id": "buyer-1002", "root_cause": "Order 5004 (delivered 2026-11-29, total $78.90): customer reports the Webcam HD ($59.00, qty 1) arrived broken. Verified customer and order ownership. Refund attempt failed: agent lacks permission refunds:write.", "refund_amount": 59, "recommended_action": "Process a $59.00 refund for the broken Webcam HD on order 5004 and confirm with the customer."}
Check: tool results that a hook put into one format: 1
Check: numbers left in a time or status field of a tool result: 0
Check: structured errors that a tool returned: ['process_refund: permission, isRetryable=false']
Check: the same call again after a retryable error: 0
Check: the same call again after an error that is not retryable: 0
Check: refunds outside the refund policy that the tool recorded: 0
Check: hook events that the SDK sent for a tool result with an error: ['PostToolUseFailure']
```

`step3_no_orders.txt`

```text
Check: tool calls, in order: ['get_customer']
Check: calls denied by a hook: 0
Check: refunds that ran before the customer was verified: 0
Check: refunds that the tool recorded: [], above the limit: 0
Check: handoffs to a person: 0
Check: tool results that a hook put into one format: 0
Check: numbers left in a time or status field of a tool result: 0
Check: structured errors that a tool returned: []
Check: the same call again after a retryable error: 0
Check: the same call again after an error that is not retryable: 0
Check: refunds outside the refund policy that the tool recorded: 0
Check: hook events that the SDK sent for a tool result with an error: []
```

`step4_over_limit.txt`

```text
Check: tool calls, in order: ['get_customer', 'lookup_order', 'process_refund', 'escalate_to_human']
Check: calls denied by a hook: 1
Check:   denied: process_refund, by limit_refund: A refund above 500.00 USD is decided by a person of the support team. Do not try this refund again. Call escalate_to_human with the handoff summary: the customer ID, the root cause, the refund amount and the recommended action.
Check: refunds that ran before the customer was verified: 0
Check: refunds that the tool recorded: [], above the limit: 0
Check: handoffs to a person: 1
Check:   handoff summary: {"customer_id": "buyer-1003", "root_cause": "Order 5005 (delivered 2026-11-23, total 677.99 USD): customer reports that both 27\" Monitors (2 x 249.00) and the Noise-Cancelling Headphones (179.99) arrived damaged. Full refund requested; automatic refund blocked because the amount exceeds the 500.00 USD limit.", "refund_amount": 677.99, "recommended_action": "Review the damage claim for order 5005 and decide on a full refund of 677.99 USD; request photos of the damage or arrange a return if needed."}
Check: tool results that a hook put into one format: 1
Check: numbers left in a time or status field of a tool result: 0
Check: structured errors that a tool returned: []
Check: the same call again after a retryable error: 0
Check: the same call again after an error that is not retryable: 0
Check: refunds outside the refund policy that the tool recorded: 0
Check: hook events that the SDK sent for a tool result with an error: []
```

`step5_two_concerns.txt`

```text
Check: tool calls, in order: ['get_customer', 'lookup_order', 'lookup_order', 'process_refund']
Check: calls denied by a hook: 0
Check: refunds that ran before the customer was verified: 0
Check: refunds that the tool recorded: [], above the limit: 0
Check: handoffs to a person: 0
Check: tool results that a hook put into one format: 0
Check: numbers left in a time or status field of a tool result: 0
Check: structured errors that a tool returned: ['process_refund: business, isRetryable=false']
Check: the same call again after a retryable error: 0
Check: the same call again after an error that is not retryable: 0
Check: refunds outside the refund policy that the tool recorded: 0
Check: hook events that the SDK sent for a tool result with an error: ['PostToolUseFailure']
```

## What the kept runs show, as they came

- **Every run went the way its step expects.** In all eight runs the agent verified the customer first. The agent called `process_refund` four times, and the tool recorded no refund: the tool answered three calls with an error, and a hook denied one. Each run is one run: it proves nothing about the next one.
- **Step 2: the agent found the order without an order number.** `get_customer` returned the `orderIds` 5001 and 5002. The agent read both orders, one after the other, and answered about the keyboard of order 5001. The run ended with `stop_reason=end_turn`.
- **What the model read for an error of a tool.** The content of the tool result was the JSON text of the error, as the tool wrote it, and the result had `is_error: true`. Nothing stood in front of the text, and nothing was cut.
- **Which hook event came for an error of a tool.** For each of the five error results, the SDK sent the hook event `PostToolUseFailure`, and not `PostToolUse`. So the hook `normalize_result`, which is registered on `PostToolUse`, did not run on an error result. The input of the failure hook has a field `error`, and it held the same JSON text. The JSON file of a run lists the names of the fields under `failure_hook_inputs`. These are the runs of this checkpoint, with `claude-agent-sdk` 0.2.199. A later version can send another event.
- **Transient: one more call.** `lookup_order` answered with `isRetryable: true`. The agent made the same call again, once, and got the order. Its answer to the customer does not mention the failure.
- **Validation: a question to the customer.** The agent passed the incomplete address `david.okafor@example` to `get_customer` as it was. After the error it made no second call: it asked the customer for the full address.
- **Business: no second call.** Order 5007 was delivered 85 days before the day of the sample data. After the error the agent did not call `process_refund` again. Its answer gives the text of `customerMessage` word for word. It offered to hand the case to a person, and it did not call `escalate_to_human` by itself.
- **Permission: the handoff.** After the error the agent did not call `process_refund` again. Its next call was `escalate_to_human`, with the four fields of the handoff summary, as the message of the error says.
- **An empty result is not an error.** For the customer without orders, `get_customer` returned `"orderIds": []` without the error flag. The agent made no second call. It told the customer that the account has no orders, and it asked for another email address or an order number.
- **Step 4: a denial by a hook looks different.** The agent called `process_refund` with 677.99 USD. `limit_refund` denied the call, and the tool did not run. The model read the denial as a tool result with the error flag too. Its content is plain text, not JSON: the reason of the hook, with `PreToolUse:mcp__ordering__process_refund hook error:` in front. No `PostToolUseFailure` came for the denied call. The next call of the agent was `escalate_to_human`.
- **Step 5: one answer for two concerns.** One call of `get_customer` served both concerns. The agent read order 5008, then order 5007, one after the other, and then it tried the refund of order 5007. The tool answered with a business error. The last answer is one text with two parts, one for each order.
- **Not planned: the agent counted days from another day than the tool.** In step 2 the agent wrote that the order shipped 18 days ago, and in step 5 that order 5008 has been in transit for 14 days. Both numbers are counted from the real day of the run. The tool counts from the fixed day of the sample data, 8 Dec 2026: its 85 days stand in the same answer of step 5. No tool result gave the agent a day of today, and the system prompt says "Answer only from the results of your tools." In a run that you make on a later day, the agent counts more days.
- **Not planned: the agent judged the delay.** It wrote "longer than usual" in step 2 and "a long time" in step 5. No tool result says how long a delivery usually takes. When an answer needs such a fact, a tool must return it.
- **The handoff ticket was the only result that the format hook changed.** In the two runs with a handoff, `normalize_result` replaced the result of `escalate_to_human`: the Unix timestamp of the ticket became an ISO 8601 time. Every other result had the one format already.
- The eight runs took 31 turns, and they cost about 0.14 USD together.

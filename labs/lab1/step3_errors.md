# Lab 1, step 3: structured errors

**The exercise of the guide:** add structured error responses to the tools, with an error category, a retry flag and a readable description. Test that the agent handles each kind of error in the right way.

## Goal

A tool that fails still answers. Its result says what kind of failure it was, whether the same call can work later, and what to do next.

## What you build

One error builder, and four kinds of failure:

| Kind | Example in the shop | `isRetryable` | What the agent should do |
| --- | --- | --- | --- |
| `transient` | The order service times out | `true`, once | Call again with the same input |
| `validation` | An email address that is not complete | `false` | Correct the input, or ask the customer |
| `business` | A refund more than 30 days after the delivery | `false` | Explain the rule to the customer |
| `permission` | The account of the agent may not refund | `false` | Not try again; hand the case over |

A customer without orders is not a failure: `get_customer` returns an empty list `orderIds`, with no error flag.

The Claude Agent SDK checks every input against the input schema of the tool before your code runs. An input of the wrong type gets the SDK's own error text. So your validation errors cover what a schema cannot say: an email address that is not complete, an amount above the total of the order.

## Reference code

- `src/eshopclaude/s06_tool_design/tool_errors.py`: the builder `tool_error`.
- `src/eshopclaude/s06_tool_design/support_tools.py`: the function `answer` turns each failure into its error result.
- `src/eshopclaude/s06_tool_design/ordering_service.py`: stands in for the services of the shop, so that a run can make one fail.

## Check, without a key

```text
python -m pytest tests/s06_tool_design -q
python -m eshopclaude.s06_tool_design.demo
```

## Recorded output

Five kept live runs, each with a `.txt` and a `.json` file in `recorded/`:

- `recorded/step3_transient.txt`: the order service times out once.
- `recorded/step3_validation.txt`: the customer gives an email address that is not complete.
- `recorded/step3_business.txt`: a refund for an order that was delivered more than 30 days ago.
- `recorded/step3_permission.txt`: the account of the agent has no permission to refund.
- `recorded/step3_no_orders.txt`: a customer without orders.

## Look at

- The line `Tool result, error:` of each run, with `errorCategory`, `isRetryable` and `message`.
- The next tool call of the agent after the error, and its last answer to the customer.
- The lines `Check:` at the end: how often the agent made the same call again after a retryable error, and after an error that is not retryable.

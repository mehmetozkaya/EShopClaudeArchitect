# Section 6: tool descriptions and structured errors (task statements 2.1 and 2.2)

The support agent of the EShopClaude shop has four tools and the hooks of Section 5. This example designs the interface of the tools:

1. **A full description for each tool.** The description is what the model reads to choose a tool. It says what the tool does, when to use it, what it takes and returns, and when to use the other tool.
2. **A structured error for each kind of failure.** A tool that fails still answers. Its result says what kind of failure it was, whether the same call can work later, and what to do next.

## What the example shows

- `support_tools.py`: the four tools. `DESCRIPTIONS` holds the full description of each tool, and `ONE_LINE` a one-line version for comparison, which no server uses. The function `answer` runs one tool and turns each kind of failure into its error result.
- `tool_errors.py`: the error builder `tool_error`. An error result is one text block of JSON with `errorCategory`, `isRetryable` and `message`, and the error flag. A business error also has `customerMessage`, a text for the customer. `uniform_error` is the anti-pattern, for comparison: one text for every failure.
- `ordering_service.py`: stands in for the services of the shop. The sample data is a set of files, and a file never times out. So a test, the demo or a lab run tells this class to time out, or takes one permission away.
- `support_agent.py`: the options of the agent. The hooks of Section 5 stay: the refund gate, the limit and the one format for tool results. One line is new: every tool definition is loaded at the start of a run.
- `demo.py`: four kinds of failure and one empty result, with prepared tool calls.

## The four kinds of failure

| Kind | Example here | `isRetryable` | What the message tells the agent |
| --- | --- | --- | --- |
| `transient` | The order service times out | `true` for the first timeout, `false` for the second one in a row | Call again with the same input; after the second timeout, stop and tell the customer |
| `validation` | An email address that is not complete; an amount above the total of the order; an empty field of the handoff summary | `false` | How to correct the input |
| `business` | A refund before the delivery, or more than 30 days after it (`data/refund_policy.md`, points 1 and 2) | `false` | Not to call again for this order; `customerMessage` is the text for the customer |
| `permission` | The account of the agent has no permission `refunds:write` | `false` | Not to call again; to hand the case over |

`isRetryable` answers one question: can the same call work later? Only a transient error can. After a validation error the agent corrects the input, and that is a new call.

**Not a failure:** a customer without orders. `get_customer` returns `found=true` with an empty list `orderIds`, and no error flag. An unknown email or order number returns `found=false`, and no error flag. "We could not ask" and "we asked, and there is nothing" are two different answers.

## The names: the exam guide, MCP and Python

- The flag of a failed tool call is `isError` in the MCP specification, and the exam guide uses this name. A Python handler of the Claude Agent SDK writes it as `"is_error": True`.
- `errorCategory` and `isRetryable` are example names of the exam guide. The guide also writes `retriable`. They are not fields of the MCP specification: they are JSON in the text of the result.
- `customerMessage`, `policyPoint`, `attempt`, `maxAttempts` and `missingPermission` are names of this example.

## Run it yourself

Set up the repository once, as the README in the root says. Then:

```text
git checkout s06-tool-errors
python -m pip install -e ".[dev]"
python -m pytest tests/s06_tool_design -q
python -m eshopclaude.s06_tool_design.demo
```

## What you should see

- The tests pass. They need no API key. There is one test for each kind of failure, and one for the empty result.
- The demo prints five cases. Cases 1 to 4 show the line `ERROR` with the category and the retry flag: transient (and the same call again, which answers), validation, business (with the text for the customer) and permission. Case 5 is no error: a customer with `"orderIds": []`.
- The tool calls of the demo are prepared calls: we wrote them. The tools are the real code. The demo shows how the code works, not what a model does. Lab 1, from the tag `lab1-support-agent`, runs these failures with a real model.

## What this example does not do

- **The SDK checks the input first.** In a run, the Claude Agent SDK checks every input against the input schema of the tool before it calls our code. An input of the wrong type, such as `"#5004"` for the order number, or an input without a required field, gets the SDK's own answer: an error result with a plain text that starts with `Input validation error:`, and without our fields. Our validation errors cover what a schema cannot say: an email address that is not complete, an amount above the total of the order. The tools also check the types themselves, for a caller that does not go through the SDK. (Read in the package, version 0.2.199: the documentation says that a handler receives validated arguments.)
- No test can say which tool a model chooses. The tests of the descriptions check a list: what a description holds. Only a run with a model shows the choice.
- The services are not real. `ordering_service.py` makes a timeout and a missing permission on request. In a real system these errors come from the network and from the service.
- **A timeout of a real refund.** The stand-in times out before the refund is booked, so a second call is safe here. In a real shop the refund can be booked, and only the answer is lost. Then the service needs an idempotency key, or the agent reads the order again before it tries again. The example also does not check whether an order was refunded before.
- The count of timeouts is kept in this process, for one call with the same input. A real system keeps such a count where every instance of the agent can read it.
- An error that the code does not expect is not caught by `answer`. The SDK then gives the model the raw error text, with the error flag. A real tool logs such an error.
- The sample data has its own calendar: in the shop it is always 8 Dec 2026 (`SHOP_TODAY`). So the 30 days of the refund policy give the same result whenever you run the example.
- The limit of 500.00 USD is not in a tool description and not in the system prompt. It is in the hook of Section 5.
- The data has one more customer than in Section 5: Lena Novak, who has no orders. The course added her for the empty result.

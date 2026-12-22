# CE03: The refund gate

A coding exercise of the course, for the Udemy coding exercise tool. It follows the lecture "In Practice: The Refund Gate and the 500-Dollar Hook". Language: Python 3.10. Standard library only. No model is called, and no API key is needed.

| File | What it is in Udemy |
| --- | --- |
| `exercise.py` | The file that the student gets |
| `solution.py` | The solution file. In Udemy it has the name `exercise.py` too |
| `evaluate.py` | The evaluation file: nine unit tests, each with a message for the student |

## The texts for Udemy

**Title:** The refund gate

**Learning objective:** Enforce two business rules in code, with a hook that runs before a tool call: a prerequisite, and a limit that hands the case over to a person.

**Instructions:**

The support agent of the EShopClaude shop can refund money with the tool `process_refund`. The policy of the shop must always hold:

1. A refund needs a customer who was verified in this session. The tool `get_customer` verifies a customer.
2. The agent refunds up to 500.00 USD. Above that, a person of the support team decides, and the handoff to this person needs the ID of the verified customer.

A rule in the system prompt is a request: the model follows it most of the time. Here "most of the time" is not enough, so the rules go into a hook. A hook is code that runs before a tool call, and the model cannot skip it.

Complete the function `refund_gate(hook_input, verified_customers)`.

- `hook_input` is a dictionary with the keys `session_id`, `tool_name` and `tool_input`. For the tool `process_refund`, `tool_input` has the keys `order_id`, `amount` and `reason`.
- `verified_customers` is a dictionary. Its keys are session ids. The value is the customer ID that `get_customer` returned in that session.
- The file gives you the tool `REFUND_TOOL`, the limit `REFUND_LIMIT_USD`, and two reasons for a blocked call: `NOT_VERIFIED` and `ABOVE_LIMIT`.

The function returns the answer of the hook:

- `deny(reason)` blocks the call. The function `deny` is given. The model reads the reason, so the reason says what to do next.
- `{}` makes no decision: the call goes on.

This text does not say what the function checks first: decide it yourself. Two facts help you. The hook runs before every tool call of the agent, and not only before a refund. And the hook only blocks: it never approves a call.

Before you write code, answer one question: what happens to the agent when the hook also stops `get_customer`?

How this exercise differs from the code of the lecture: in the lecture a hook is an async function with three arguments, and a matcher chooses the tool for it. Here the hook is a plain function with two arguments, and the function itself tests the tool name, so that the exercise needs only the standard library. In the lecture the gate and the limit are two hooks. Here they are one function, so the order of the checks matters. And this function does not check whose order it is.

**Hints:**

1. `hook_input["session_id"] in verified_customers` is true when a customer was verified in the session of this call.
2. The amount is in `hook_input["tool_input"]["amount"]`.
3. The agent may refund exactly 500.00 USD. Block only an amount that is above the limit.
4. Do not block `get_customer`. If the gate blocks the tool that verifies a customer, the gate can never open.
5. Every path returns a dictionary. For a call that is fine, return `{}`: the hook blocks, and it does not approve.
6. Check the tool name first. Only a call of `process_refund` has an amount, so read the amount after that check.

**Solution explanation:**

The solution has four short steps. It lets every tool but `process_refund` pass, because a gate that also stops `get_customer` can never open. It blocks a refund while the session has no verified customer: this is a prerequisite gate. The customer comes before the amount, because the handoff to a person needs the ID of a verified customer. It blocks a refund above the limit, and its reason sends the agent to `escalate_to_human`: the hook stops the call and shows the other way. In every other case it returns an empty dictionary.

A prompt can state the same two rules. But a prompt gives no guarantee: in some conversations the model can still skip a step. The hook runs every time, before the tool, so the rule holds also when the model is wrong.

The hook returns `{}` for a good call, and not the decision "allow". A hook that only blocks leaves every other check in place.

## Check your own answer here

Write your answer into `exercise.py` in this folder. Then run the evaluation file:

```text
cd exercises/ce03_the_refund_gate
python -m unittest evaluate
```

You should see `Ran 9 tests` and `OK`. A test that fails shows one sentence that says what to change. To go back to the root of the repository: `cd ../..`.

The tests of the repository check something else: that our solution passes, and that the unsolved file fails. So `python -m pytest tests/exercises -q` fails after you have solved the exercise in this folder. That is no fault of your answer.

## What the tests of the repository prove

`tests/exercises/test_ce03.py` runs the evaluation file against the solution, which must pass. It runs it against the file of the student, which must fail, and against seven wrong solutions, which must fail too: a limit that blocks 500.00 USD, a gate that any session opens, a gate that blocks every tool, the amount checked before the customer, a hook that approves the call, a path that returns nothing, and an amount that is read before the check of the tool name.

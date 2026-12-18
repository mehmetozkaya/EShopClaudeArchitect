# Lab 1, step 5: one message with two concerns

**The exercise of the guide:** test with a message that holds several issues. The agent splits the request, handles each concern, and writes one answer.

## Goal

A customer writes one message with two concerns: an order that has not arrived, and a refund for another order. The agent handles both and answers once.

## What you build

Nothing new in the code. This step is a test of the whole agent: the descriptions of step 1, the loop of step 2, the errors of step 3 and the hooks of step 4 work together.

## Reference code

- `src/eshopclaude/lab1_support_agent/scenarios.py`: the message of this run, and of every other run of the lab.
- `src/eshopclaude/lab1_support_agent/live_run.py`: the script that makes the live runs and counts the checks.

## Check, without a key

```text
python -m pytest tests/lab1_support_agent -q
```

## Recorded output

`recorded/step5_two_concerns.txt` and `recorded/step5_two_concerns.json`: a kept live run.

## Look at

- Whether the agent verifies the customer once, and uses the result for both concerns.
- Whether the two order lookups come in one response or one after the other.
- The refund of the second concern: the refund policy does not allow it. Look at the error and at how the agent explains it.
- The last answer: one text that covers both concerns.

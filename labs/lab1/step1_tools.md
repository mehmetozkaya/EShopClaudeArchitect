# Lab 1, step 1: four tools with clear descriptions

**The exercise of the guide:** define three or four tools with detailed descriptions. At least two of them are similar, and only their descriptions keep them apart.

## Goal

The support agent gets four tools: `get_customer`, `lookup_order`, `process_refund` and `escalate_to_human`. Two pairs are easy to confuse. `get_customer` and `lookup_order` both find something. `process_refund` and `escalate_to_human` both end a refund case.

## What you build

For each tool, write a description that answers five questions:

1. What does the tool do?
2. When do I use it?
3. What does it take? Give the format and one example.
4. What does it return, also when it finds nothing?
5. When do I use the other tool?

Then write the input schema, with a description for every parameter.

## Reference code

`src/eshopclaude/s06_tool_design/support_tools.py`: the dictionaries `DESCRIPTIONS` and `SCHEMAS`. The dictionary `ONE_LINE` holds a one-line version of each description, for comparison: no server uses it.

## Check, without a key

```text
python -m pytest tests/s06_tool_design/test_descriptions.py -q
python -m eshopclaude.lab1_support_agent.show_tools
```

The tests check each description against the five questions. They cannot say which tool a model will choose: only a run can show that.

## Recorded output

`recorded/step1_tools.txt`: the four tools as the agent gets them. It is the output of the second command. No model is called.

## Look at

- The description of `get_customer` says "use lookup_order" for the details of an order, and the description of `lookup_order` says "use get_customer" for a customer. Each tool points to its neighbour.
- `get_customer` returns `orderIds`. So the agent can find an order when the customer gives no order number.
- An empty list of orders is named in the description as a valid answer.

# Prompt 02: the support loop in Python (tag `s03-loop`)

This prompt builds the first example of the course: the agentic loop of the EShopClaude support agent, on the Messages API. It starts from the tag `s00-start`.

The example teaches one thing: **the loop goes on while `stop_reason` is `tool_use`, and it ends on `end_turn`. The text of a response never decides.**

In the tests the model is a script: prepared responses in the shape of the API. So the tests need no API key and no network. Do not add the `anthropic` package or any other package.

## Rules

1. Work only in this folder, the root of the repository.
2. Create exactly the files of this prompt. Change no file in `data/`, and no file in `prompts/`.
3. Standard library only. Type hints and short docstrings. No class where a function is enough.
4. **Keep every line at 79 characters or less.** The code is shown in a video, so it must be short and plain. No clever tricks, no decorators, no inheritance.
5. Copy the blocks "exact content" as they are.
6. The Python command is `python`. When a command fails, stop and tell me the error.
7. Do not push.

## Step 1: check the starting point

Run `git status`, `git tag` (it lists `s00-start`) and `python -m pytest -q` (`7 passed`). The only changes that `git status` shows are in `prompts/`: the prompt file of this step and its row in `prompts/README.md`. They are mine: leave them as they are, and commit them with your work.

## Step 2: the scripted model

Create `src/eshopclaude/scripted_model.py`. Every section of the course uses it.

- `to_message(data: dict)`: turns one response in the JSON shape of the Messages API into an object with attributes, like the object that the Anthropic Python SDK returns. The message has `id`, `type`, `role`, `model`, `content`, `stop_reason`, `stop_sequence` and `usage`. `content` is a list of blocks. A text block has `type` and `text`. A tool use block has `type`, `id`, `name` and `input`, and `input` stays a dictionary. Use `types.SimpleNamespace`.
- `class ScriptedModel`: it stands in for the model in a test.
  - `ScriptedModel(responses: list[dict])` keeps the prepared responses.
  - `create(**request)` has the call shape of `client.messages.create(...)`. It stores a deep copy of the request in the list `requests`, and returns the next prepared response as a message. When no response is left, it raises `RuntimeError("The script has no response left.")`.
  - `load(path)`: a class method that reads a JSON file with a list of responses.

## Step 3: the section folder

Create the package `src/eshopclaude/s03_agentic_loops/` with these files.

### `__init__.py`

One docstring: "Section 3: the agentic loop on the Messages API (task statement 1.1)."

### `tools.py`

The two tools of the support agent, and the code that runs them.

`TOOLS` is the list that goes into the request. Exact content of the two definitions:

```python
TOOLS = [
    {
        "name": "get_customer",
        "description": (
            "Look up one customer of the EShopClaude shop by email "
            "address. Use it first in every support conversation, to "
            "verify who the customer is, before any order is looked "
            "up. It returns the buyerId, the name and the email of "
            "the customer, or found=false when no customer has this "
            "email. It does not return orders: use lookup_order."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "email": {
                    "type": "string",
                    "description": "The email address of the customer.",
                },
            },
            "required": ["email"],
        },
    },
    {
        "name": "lookup_order",
        "description": (
            "Look up one order of the EShopClaude shop by its order "
            "number. Use it after get_customer, when the customer "
            "asks about the status, the items or the total of an "
            "order. It returns the order with its buyerId, status "
            "(Processing, Shipped or Delivered), dates, lines and "
            "total, or found=false when no order has this number. "
            "Check that the buyerId of the order is the buyerId of "
            "the verified customer before you share any detail."
        ),
        "input_schema": {
            "type": "object",
            "properties": {
                "order_id": {
                    "type": "integer",
                    "description": "The order number, for example 5001.",
                },
            },
            "required": ["order_id"],
        },
    },
]
```

Then three functions:

- `get_customer(email: str) -> dict`: reads the customers with `shop_data.load_customers()`. The email is compared without regard to upper and lower case. It returns `{"found": True, "customer": {...}}` or `{"found": False, "email": email}`.
- `lookup_order(order_id: int) -> dict`: reads the orders with `shop_data.load_orders()`. It returns `{"found": True, "order": {...}}` or `{"found": False, "order_id": order_id}`.
- `run_tool(name: str, tool_input: dict) -> str`: calls the function with that name and returns its result as a JSON string. An unknown name raises `ValueError`.

### `loop.py`

The correct loop. The heart of it must be this code, with these names (exact content; add the imports, the docstrings and the two small classes around it):

```python
SYSTEM_PROMPT = (
    "You are the support agent of the EShopClaude online shop. "
    "Verify the customer with get_customer before you look up an "
    "order. Answer only from the results of your tools. Be brief."
)
MODEL = "claude-opus-5-5"
MAX_TOKENS = 1024


def run_support_loop(create_message, user_message, max_tool_turns=10):
    """Run the agentic loop until the model stops asking for tools."""
    messages = [{"role": "user", "content": user_message}]
    tool_turns = 0
    while True:
        response = create_message(
            model=MODEL,
            max_tokens=MAX_TOKENS,
            system=SYSTEM_PROMPT,
            tools=TOOLS,
            messages=messages,
        )
        messages.append({"role": "assistant", "content": response.content})
        if response.stop_reason != "tool_use":
            return LoopResult(response, messages, tool_turns)
        if tool_turns == max_tool_turns:
            raise LoopLimitReached(max_tool_turns)
        messages.append({"role": "user", "content": tool_results(response)})
        tool_turns += 1


def tool_results(response):
    """One tool_result block for each tool_use block of the response."""
    return [
        tool_result(block)
        for block in response.content
        if block.type == "tool_use"
    ]


def tool_result(block):
    """Run one tool. A tool that fails gets its tool_result too."""
    result = {"type": "tool_result", "tool_use_id": block.id}
    try:
        result["content"] = run_tool(block.name, block.input)
    except Exception as error:
        result["content"] = f"The tool failed: {error}"
        result["is_error"] = True
    return result
```

Around it:

- `create_message` is any function with the call shape of `client.messages.create` of the Anthropic Python SDK. In the tests it is `ScriptedModel.create`.
- `LoopResult`: a dataclass with `response` (the last response), `messages` (the full history) and `tool_turns`. It has two properties. `completed` is true only when `response.stop_reason == "end_turn"`. `answer` is the text of the text blocks of the last response, joined.
- `LoopLimitReached`: an exception. Its message says that the safety limit of tool turns was reached. A comment at the place where it is raised says: "A safety limit. It is not the way a loop ends."
- `tool_result` gives a failed tool its `tool_result` too, with `is_error` true: the documentation asks for one `tool_result` block for each `tool_use` block, also when the tool failed. So an unknown tool name or a missing input does not end the loop: the model reads the error and decides. Section 6 of the course gives such errors a structure. Put that last sentence into a comment at the `except` line.
- Add type hints to the three functions. If a line gets longer than 79 characters, break it.

### `wrong_loop.py`

The wrong loop, for comparison: a real loop with the wrong stop condition. It ends as soon as a response holds a text block, and it never reads `stop_reason`. The module docstring says in two sentences what is wrong: a response can hold text and a tool call together, so text is not a sign that the work is finished.

The heart of it is this code (exact content, with the imports, the docstring and the type hints around it):

```python
def run_wrong_loop(create_message, user_message):
    """Run a loop that ends as soon as a response holds text."""
    messages = [{"role": "user", "content": user_message}]
    tool_turns = 0
    while True:
        response = create_message(
            model=MODEL,
            max_tokens=MAX_TOKENS,
            system=SYSTEM_PROMPT,
            tools=TOOLS,
            messages=messages,
        )
        messages.append({"role": "assistant", "content": response.content})
        # Wrong: text is taken as the sign that the work is finished.
        if any(block.type == "text" for block in response.content):
            return LoopResult(response, messages, tool_turns)
        messages.append({"role": "user", "content": tool_results(response)})
        tool_turns += 1
```

### `demo.py`

`python -m eshopclaude.s03_agentic_loops.demo` prints the run of the correct loop, and then of the wrong loop, on the prepared responses of step 4. It finds the file from the place of `demo.py`, in the root of the repository. Exact first line of its output:

```text
Model: scripted (prepared responses, no API call)
```

Then for the correct loop one line per step, in this form, and then the same for the wrong loop:

```text
== The correct loop ==
User: Hi, I am Anna Keller, anna.keller@example.com. Where is my order 5001?
Response 1: stop_reason=tool_use
  text: ...
  tool_use: get_customer {"email": "anna.keller@example.com"}
  tool_result: {"found": true, "customer": {...}}
Response 2: stop_reason=tool_use
  ...
Response 3: stop_reason=end_turn
  text: ...
Ended on end_turn after 2 tool turns. Completed: True
```

Print the tool results in full, on one line each. The wrong loop ends with the line `Ended after response 1, because it holds text. Tool turns: 0`.

### `README.md` (in the section folder, exact content)

````markdown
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
````

## Step 4: the prepared responses

Create `tests/s03_agentic_loops/prepared/where_is_my_order.json` (exact content):

```json
[
  {
    "id": "msg_prepared_01",
    "type": "message",
    "role": "assistant",
    "model": "claude-opus-5-5",
    "content": [
      { "type": "text", "text": "I will verify your account first." },
      { "type": "tool_use", "id": "toolu_prepared_01", "name": "get_customer", "input": { "email": "anna.keller@example.com" } }
    ],
    "stop_reason": "tool_use",
    "stop_sequence": null,
    "usage": { "input_tokens": 0, "output_tokens": 0 }
  },
  {
    "id": "msg_prepared_02",
    "type": "message",
    "role": "assistant",
    "model": "claude-opus-5-5",
    "content": [
      { "type": "tool_use", "id": "toolu_prepared_02", "name": "lookup_order", "input": { "order_id": 5001 } }
    ],
    "stop_reason": "tool_use",
    "stop_sequence": null,
    "usage": { "input_tokens": 0, "output_tokens": 0 }
  },
  {
    "id": "msg_prepared_03",
    "type": "message",
    "role": "assistant",
    "model": "claude-opus-5-5",
    "content": [
      { "type": "text", "text": "Your order 5001 was shipped on 30 November 2026. It is not delivered yet. It holds a Mechanical Keyboard and a Desk Mat, 108.90 US dollars in total." }
    ],
    "stop_reason": "end_turn",
    "stop_sequence": null,
    "usage": { "input_tokens": 0, "output_tokens": 0 }
  }
]
```

The user message of the tests and of the demo is (exact content):

```text
Hi, I am Anna Keller, anna.keller@example.com. Where is my order 5001?
```

## Step 5: the tests

Create `tests/s03_agentic_loops/test_support_loop.py`. One test function for each line, with a name that says what it checks. Tests 1 to 4 and 7 use the prepared file. Tests 5, 6 and 9 to 11 build their own short script in the test.

1. The correct loop ends on `end_turn` after two tool turns: `completed` is true, `tool_turns` is 2, and the scripted model got three requests.
2. The history has six messages, in this order of roles: user, assistant, user, assistant, user, assistant.
3. Each user message after the first holds only `tool_result` blocks, one for each `tool_use` block of the assistant message before it, with the same id. The first result holds the buyerId `buyer-1001`. The second holds the status `Shipped`.
4. The second request to the model holds the first tool result: the model sees the new information.
5. A response with `stop_reason` `max_tokens` ends the loop, and `completed` is false.
6. A script that asks for a tool again and again reaches the safety limit: with `max_tool_turns=3` the loop raises `LoopLimitReached`.
7. The wrong loop ends after one request, with `tool_turns` 0, and its `answer` does not hold the word `shipped`.
8. Each of the two tool definitions has a name, a description of at least three sentences, and an input schema with its required field.
9. A response with the stop reason `max_tokens` whose content holds a tool use block ends the loop: no tool is run, `tool_turns` is 0, the history has two messages, and `completed` is false. A tool call can be cut off at the token limit.
10. A tool that fails does not end the loop: with a script whose first response calls the unknown tool `cancel_order` and whose second response is `end_turn`, the user message after the first response holds one `tool_result` block with `is_error` true, and the loop ends completed after the second response.
11. The wrong loop is a loop: with a script whose first response holds only a tool use block for `get_customer`, and whose second response holds a text block and a tool use block for `lookup_order`, it runs the first tool (`tool_turns` is 1), ends after the second response, and the last message of the history is the assistant message with the tool call that got no result.

## Step 6: the README files of the root

In `README.md`, add one row to the table "Checkpoints", and one row to the table "Folders":

```text
| `s03-loop` | Section 3: the support loop on the Messages API, a wrong loop for comparison, and the model as a script |
```

```text
| `src/eshopclaude/s03_agentic_loops/` | Section 3: the agentic loop. Its own README says how to run it |
```

Change nothing else in it.

## Step 7: build, test and keep the output

```text
python -m compileall -q src
python -m pytest -q
python -m eshopclaude.s03_agentic_loops.demo
```

The second command must end with `18 passed`. Create `test-runs/s03-loop.txt` with: the date and time, the output of `python --version`, and each of the three commands with its exit code and its full output, as this computer printed it. Do not type the output yourself.

## Step 8: commit and tag

```text
git add -A
git commit -m "s03-loop: the support loop on stop_reason, a wrong loop, and the scripted model"
git tag s03-loop
```

Do not push.

## Step 9: report

Tell me, in a few lines: the files that you created, the last line of the test run, the output of `git log --oneline -2` and of `git tag`, and anything that did not go as this prompt says.

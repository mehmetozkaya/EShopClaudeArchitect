# CE01: Run the support loop

A coding exercise of the course, for the Udemy coding exercise tool. It follows the lecture "In Practice: The Support Loop in Python". Language: Python 3.10. Standard library only. No model is called, and no API key is needed.

| File | What it is in Udemy |
| --- | --- |
| `exercise.py` | The file that the student gets |
| `solution.py` | The solution file. In Udemy it has the name `exercise.py` too |
| `evaluate.py` | The evaluation file: nine unit tests, each with a message for the student |

## The texts for Udemy

**Title:** Run the support loop

**Learning objective:** Write an agentic loop that goes on while the stop reason is tool_use, and ends on any other stop reason.

**Instructions:**

The support agent of the EShopClaude shop gets the question "Where is my order?". The model needs two tools to answer it. Your job is the loop around the model.

Complete the function `run_support_loop(create_message, user_message)`.

- `create_message(messages)` stands in for the Claude API. It returns a response: a dictionary with `stop_reason` and `content`. The content is a list of blocks. A text block is `{"type": "text", "text": "..."}`. A tool use block is `{"type": "tool_use", "id": "...", "name": "...", "input": {...}}`.
- `run_tool(name, tool_input)` is given. It runs one tool and returns its result as a string.

A response and its blocks are dictionaries here. Read them with square brackets, for example `response["stop_reason"]` and `block["type"]`.

The loop does four things:

1. It calls `create_message` with the history.
2. It adds the content of the response to the history, unchanged, as an assistant message.
3. When the stop reason is `tool_use`: it adds one user message with one block for each tool use block of the response, `{"type": "tool_result", "tool_use_id": <the id of the tool use block>, "content": <the result of run_tool>}`. Then it calls the model again.
4. When the stop reason is anything else: it stops, and returns the history.

No model is called. The tests feed prepared responses.

**Hint 1:** `while True:` with a `return` inside is a good shape for this loop.

**Hint 2:** Do not look at the text of a response. A response can hold text and a tool call together. Only the stop reason decides.

**Hint 3:** All tool results of one response go into one user message, in the order of the tool calls.

**Hint 4:** Write `response["stop_reason"]`, not `response.stop_reason`. In this exercise a response is a plain dictionary.

**Solution explanation:** The loop reads one field, `stop_reason`. While it is `tool_use`, the loop adds two messages to the history and calls the model again: the content of the assistant, and one user message with a tool result for each tool call. Any other stop reason ends the loop. The text of a response never decides: the first response of the tests holds text and a tool call together. In a real system this loop also has a safety limit, as in the lecture: `while True` alone can run, and cost money, without end.

## Check your own answer here

Write your answer into `exercise.py` in this folder. Then run the evaluation file:

```text
cd exercises/ce01_run_the_support_loop
python -m unittest evaluate
```

You should see `Ran 9 tests` and `OK`. A test that fails shows one sentence that says what to change. To go back to the root of the repository: `cd ../..`.

The tests of the repository check something else: that our solution passes, and that the unsolved file fails. So `python -m pytest tests/exercises -q` fails after you have solved the exercise in this folder. That is no fault of your answer.

## What the tests of the repository prove

`tests/exercises/test_ce01.py` runs the evaluation file against the solution, which must pass all nine tests. It runs it against the file of the student, which must fail, and against five wrong loops, which must fail too, each with the message that explains its fault: a loop that goes on until `end_turn`, a loop that ends at the first text, a loop that sends one message for each tool result, a result block with a wrong key, and a loop that does not add the last response.

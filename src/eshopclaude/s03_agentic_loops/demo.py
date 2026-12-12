"""Print a run of the correct loop and of the wrong loop.

Run it with: python -m eshopclaude.s03_agentic_loops.demo
"""

import json
from pathlib import Path
from typing import Any, Callable

from eshopclaude.scripted_model import ScriptedModel
from eshopclaude.s03_agentic_loops.loop import LoopResult, run_support_loop
from eshopclaude.s03_agentic_loops.wrong_loop import run_wrong_loop

ROOT = Path(__file__).resolve().parents[3]
PREPARED = (
    ROOT / "tests" / "s03_agentic_loops" / "prepared"
    / "where_is_my_order.json"
)
USER_MESSAGE = (
    "Hi, I am Anna Keller, anna.keller@example.com. "
    "Where is my order 5001?"
)


def print_run(title: str, run: Callable[..., LoopResult]) -> LoopResult:
    """Run one loop on the prepared responses and print every step."""
    model = ScriptedModel.load(PREPARED)
    responses: list[Any] = []

    def create_message(**request: Any) -> Any:
        response = model.create(**request)
        responses.append(response)
        return response

    result = run(create_message, USER_MESSAGE)
    print(f"== {title} ==")
    print(f"User: {USER_MESSAGE}")
    for number, response in enumerate(responses, start=1):
        print(f"Response {number}: stop_reason={response.stop_reason}")
        for block in response.content:
            if block.type == "text":
                print(f"  text: {block.text}")
            elif block.type == "tool_use":
                tool_input = json.dumps(block.input)
                print(f"  tool_use: {block.name} {tool_input}")
        index = 2 * number
        if index < len(result.messages):
            for item in result.messages[index]["content"]:
                print(f"  tool_result: {item['content']}")
    return result


def main() -> None:
    """Print the run of the correct loop, then of the wrong loop."""
    print("Model: scripted (prepared responses, no API call)")
    result = print_run("The correct loop", run_support_loop)
    print(
        f"Ended on {result.response.stop_reason} after "
        f"{result.tool_turns} tool turns. Completed: {result.completed}"
    )
    print()
    result = print_run("The wrong loop", run_wrong_loop)
    print(
        "Ended after response 1, because it holds text. "
        f"Tool turns: {result.tool_turns}"
    )


if __name__ == "__main__":
    main()

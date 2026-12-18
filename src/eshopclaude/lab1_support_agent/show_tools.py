"""Step 1 of lab 1: the four tools, as the agent gets them.

Start it with: python -m eshopclaude.lab1_support_agent.show_tools
It prints the name, the description and the input schema of each
tool, and it keeps the same text in labs/lab1/recorded/. No model is
called, and no API key is needed.
"""

import json
import textwrap
from pathlib import Path

from eshopclaude.s06_tool_design.support_tools import (
    ONE_LINE,
    SERVER_NAME,
    SUPPORT_TOOLS,
)

ROOT = Path(__file__).resolve().parents[3]
KEPT = ROOT / "labs" / "lab1" / "recorded" / "step1_tools.txt"


def tools_text() -> str:
    """The four tool definitions, for a reader."""
    lines = [
        "Step 1 of lab 1: the tools of the support agent.",
        "No model is called. This is what the agent gets for each tool.",
    ]
    for tool in SUPPORT_TOOLS:
        lines += ["", f"Tool: mcp__{SERVER_NAME}__{tool.name}"]
        short = ONE_LINE[tool.name]
        lines.append(f"  The one-line version, not used: {short}")
        lines.append("  Description:")
        lines += textwrap.wrap(
            tool.description,
            width=76,
            initial_indent="    ",
            subsequent_indent="    ",
        )
        lines.append("  Input schema:")
        schema = json.dumps(tool.input_schema, indent=2)
        lines += [f"    {line}" for line in schema.splitlines()]
    return "\n".join(lines) + "\n"


def main() -> None:
    """Print the text and keep it."""
    text = tools_text()
    KEPT.parent.mkdir(parents=True, exist_ok=True)
    KEPT.write_text(text, encoding="utf-8", newline="\n")
    print(text, end="")
    print("Kept: labs/lab1/recorded/step1_tools.txt")


if __name__ == "__main__":
    main()

"""The formatter of the team: it runs after every edit of Claude.

Claude Code starts this script after each call of Edit or Write, and
sends the call as JSON on standard input. The script removes the
spaces at the end of each line of the file, and it ends the file
with exactly one line end. Line ends stay as they are.

Exit code 0: done, or nothing to do. Exit code 1: the input could not
be read. The settings of the team set onFailure "block", so Claude
sees that the formatter failed.
"""

import json
import sys
from pathlib import Path

FORMATTED = (".py", ".md", ".json", ".txt")


def formatted(text: str) -> str:
    """The text with no space at a line end, and one line end last."""
    lines = text.splitlines(keepends=True)
    out = []
    for line in lines:
        body = line.rstrip("\r\n")
        end = line[len(body):]
        out.append(body.rstrip(" \t") + end)
    result = "".join(out).rstrip("\r\n \t")
    end = "\r\n" if "\r\n" in text else "\n"
    return result + end if result else ""


def main() -> int:
    try:
        event = json.load(sys.stdin)
        path = Path(event["tool_input"]["file_path"])
    except (ValueError, KeyError, TypeError) as error:
        print(f"The formatter could not read its input: {error}",
              file=sys.stderr)
        return 1
    if path.suffix not in FORMATTED or not path.is_file():
        return 0
    with path.open(encoding="utf-8", newline="") as file:
        text = file.read()
    new = formatted(text)
    if new != text:
        with path.open("w", encoding="utf-8", newline="") as file:
            file.write(new)
    return 0


if __name__ == "__main__":
    sys.exit(main())

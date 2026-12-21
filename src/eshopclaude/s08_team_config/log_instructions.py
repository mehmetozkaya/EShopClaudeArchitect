"""The hook of a scripted run: it writes down each instruction file.

Claude Code starts this script for the event InstructionsLoaded, each
time that it loads a CLAUDE.md or a rule file, and sends the event as
JSON on standard input. The script adds one line to the file that its
first argument names. The scripted run sets this hook in its own
configuration folder: it is not a file of the team.
"""

import json
import sys

FIELDS = (
    "file_path",
    "memory_type",
    "load_reason",
    "globs",
    "trigger_file_path",
    "parent_file_path",
)


def main() -> int:
    event = json.load(sys.stdin)
    line = {field: event.get(field) for field in FIELDS}
    with open(sys.argv[1], "a", encoding="utf-8") as log:
        log.write(json.dumps(line) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())

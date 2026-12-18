"""A hook for the Bash tool of one subagent: three git commands pass.

Claude Code starts this script before every Bash call of the subagent
change-reader, and gives it the call as JSON on standard input.
Exit code 0: the call goes on. Exit code 2: Claude Code blocks the
call, and the subagent reads what this script wrote to standard error.
"""

import json
import re
import sys

ALLOWED = ("status", "diff", "log")  # git commands that only read
# Letters, digits, spaces and a few signs. So the shell finds no second
# command, no pipe, no redirect, no quote and no pattern to fill in.
PLAIN = re.compile(r"[A-Za-z0-9 _./=:,@^%+~-]+")


def reason_to_block(command: str) -> str | None:
    """Why this command may not run, or None when it may run."""
    if not PLAIN.fullmatch(command):
        return "one plain git command only, without signs of the shell"
    words = command.split()
    if len(words) < 2 or words[0] != "git" or words[1] not in ALLOWED:
        return "only git status, git diff and git log may run here"
    for word in words[2:]:
        if word == "--output" or word.startswith("--output="):
            return "the option --output writes a file"
    return None


def main() -> int:
    """Read one call from standard input, and decide."""
    try:
        call = json.load(sys.stdin)
        command = call["tool_input"]["command"]
    except (ValueError, KeyError, TypeError):
        command = None
    if not isinstance(command, str):
        print("Blocked: the hook could not read the call.", file=sys.stderr)
        return 2
    reason = reason_to_block(command)
    if reason is None:
        return 0
    print(f"Blocked: {reason}.", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())

# Prompt 13: a reviewer subagent with read-only tools (tag `s06-reviewer-subagent`)

This prompt builds the last example of Section 6: two subagent files of Claude Code, one hook script, and four kept runs that prove what Claude Code does with them. It starts from the last commit of the repository: the tag `lab1-support-agent`. It changes no file of lab 1.

The case: task statement 2.3 of the exam guide says that each agent gets the tools of its role, and no more. Here the rule stands in two real files of this repository:

1. `.claude/agents/tool-design-reviewer.md`: a reviewer that can only read. Its tools line is `Read, Grep, Glob`.
2. `.claude/agents/change-reader.md`: a subagent that needs the shell for three git commands. Its tools line has `Bash`, and a hook in the same file checks every Bash call before it runs.

The example teaches four things:

1. The tools line of a subagent file names the tools of the subagent, and Claude Code enforces it: a tool that is not in the line does not exist for the subagent.
2. In the tools line of a subagent, a Bash entry with a specifier, such as `Bash(git diff:*)`, does not limit the shell: Claude Code gives the subagent the whole Bash tool. A wrong example shows it. The file of the wrong example is not in `.claude/agents/`, so Claude Code does not load it.
3. For single commands of one tool, the documentation gives a hook before the tool call. The hook script allows three git commands, written without any sign that the shell reads, and blocks every other command with exit code 2.
4. Claude Code runs the hook of a project subagent file only in a folder that the user trusts. In a folder that is not trusted, the subagent still runs, without its hook.

**How it is proved.** A real model rarely calls a tool that it does not have. So the runs of this checkpoint are scripted runs: the real Claude Code, which comes inside the package `claude-agent-sdk`, with a script in the place of the model. A small server on this computer answers each request of Claude Code with the next step of the script. No model is called, and no API key is needed.

This prompt has **two phases**. Between them I make the four scripted runs in my own terminal: one command, no key. You do not make the scripted runs yourself.

## Rules

1. Work only in this folder, the root of the repository. Change no file in `prompts/`, but the one row of step B3. Change no file of an earlier checkpoint, no file in `exercises/` and no file in `labs/`, except the files that this prompt names.
2. Create exactly the files of this prompt. **Copy every block "exact content" as it is.** These files were tested before this prompt was written, with `claude-agent-sdk` 0.2.199 on Python 3.10, and with the Claude Code 2.1.352 inside that package, on Linux.
3. Keep every line of Python at 79 characters or less: the code is shown in a video.
4. **The installed package decides the names.** If a name of this prompt does not exist in the installed package `claude_agent_sdk` (a class, a field, an option), do not guess and do not rewrite the file: stop, and tell me the name and what the package has instead.
5. Never read, print or write an API key, a token or the value of an environment variable. Never change a file in my home folder, such as `.claude.json`.
6. The two files in `.claude/agents/` are subagents of this project. Create them, and do not start them.
7. The Python command is `python`. When a command fails, stop and tell me the error.
8. Do not push.

# Phase A: the files, the hook, the scripted run and the tests

## Step A1: check the starting point

Run `git status`, `git tag` (the last tag is `lab1-support-agent`) and `python -m pytest -q` (`304 passed`). The only change that `git status` shows is in `prompts/`: the prompt file `13_s06-reviewer-subagent.md`. It is mine: leave it as it is.

Then run this, and tell me the version. Leave `pyproject.toml` as it is, and do not update the package.

```text
python -c "import claude_agent_sdk; print(claude_agent_sdk.__version__)"
```

Then check these names in the installed package, and stop if one is missing (rule 4): the fields `cwd`, `env`, `extra_args`, `setting_sources`, `allowed_tools`, `permission_mode` and `max_turns` of `ClaudeAgentOptions`; and the classes `AssistantMessage`, `UserMessage`, `SystemMessage`, `ResultMessage`, `TextBlock`, `ToolUseBlock` and `ToolResultBlock` of `claude_agent_sdk`.

## Step A2: the two subagent files and the hook

Create the folders `.claude/agents/` and `.claude/hooks/` in the root of the repository. The file `.gitignore` leaves out only `.claude/settings.local.json`, so these files belong to the repository.

The reviewer. Its body says nothing about writing: the tools line must hold the limit alone, so that a run can show it.

### `.claude/agents/tool-design-reviewer.md` (exact content)

```markdown
---
name: tool-design-reviewer
description: Reviews the tools of an agent in this repository. It checks each tool description, the boundary between similar tools, and the error results. Use it after a tool was added or changed.
tools: Read, Grep, Glob
---

You review the tools of an agent in this repository.

For each tool, read its name, its description and its input schema.
Check five things in the description:

1. It says what the tool does.
2. It says when to use the tool.
3. It names the input, with its format and one example.
4. It says what comes back, also when nothing is found.
5. It names the similar tool, and when to use that one.

Then read how the tool reports a failure. Check two more things:

6. An error says what kind of failure it is, and whether the same
   call can work later.
7. A result with nothing in it is not reported as an error.

Report one line for each tool: its name, then OK, or the number of
each point that fails, with the file and the line.
```

The subagent that needs the shell. The hook is in the form that needs no shell: `command` is the program, and `args` holds the path of the script. `onFailure: block` means: when the hook cannot start, the call is blocked.

### `.claude/agents/change-reader.md` (exact content)

```markdown
---
name: change-reader
description: Reads what changed in this repository with git status, git diff and git log. Use it to see the working tree or the last commits before a review. A hook blocks every other shell command.
tools: Read, Grep, Glob, Bash
hooks:
  PreToolUse:
    - matcher: "Bash"
      hooks:
        - type: command
          command: python
          args: ["${CLAUDE_PROJECT_DIR}/.claude/hooks/git_read_only.py"]
          onFailure: block
---

You report what changed in this repository.

Read the working tree and the history with git status, git diff and
git log. A hook checks every shell command before it runs. When the
hook blocks a command, do not try another way: give the message of
the hook in your report.

Report the output of each command as it is. Then say in one line
what changed.
```

The hook script. It uses the standard library only.

### `.claude/hooks/git_read_only.py` (exact content)

```python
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
```

## Step A3: the package of the example

Create the folder `src/eshopclaude/s06_reviewer_subagent/`, and in it the folder `wrong_example/`.

### `src/eshopclaude/s06_reviewer_subagent/__init__.py` (exact content)

```python
"""Section 6: a reviewer subagent with read-only tools."""
```

The wrong example. It stays in this folder: do not copy it to `.claude/agents/`.

### `src/eshopclaude/s06_reviewer_subagent/wrong_example/git-reader-specifier.md` (exact content)

```markdown
---
name: git-reader-specifier
description: A wrong example. Its tools line tries to allow three git commands and no other shell command.
tools: Read, Grep, Glob, Bash(git diff:*), Bash(git log:*), Bash(git status:*)
---

You read the state of a repository with git.
```

### `src/eshopclaude/s06_reviewer_subagent/subagent_files.py` (exact content)

```python
"""Read the subagent files of this repository.

A subagent of Claude Code is one Markdown file in .claude/agents/.
Its head stands between two lines of three dashes: the name, the
description, the tools line and, in one of our files, a hook.
Its body is the system prompt of the subagent.

This reader is for the tests and for the scripted run. It reads only
the fields of the head that stand on one line. Claude Code itself
reads the whole file.
"""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
AGENTS_FOLDER = ROOT / ".claude" / "agents"
HOOK_SCRIPT = ROOT / ".claude" / "hooks" / "git_read_only.py"
WRONG_EXAMPLE = Path(__file__).parent / "wrong_example"
REVIEWER = "tool-design-reviewer"
CHANGE_READER = "change-reader"
SPECIFIER = "git-reader-specifier"  # the wrong example
WRITING_TOOLS = ("Write", "Edit", "Bash")


def file_of(name: str) -> Path:
    """The file of one subagent. The wrong example is not loaded."""
    folder = WRONG_EXAMPLE if name == SPECIFIER else AGENTS_FOLDER
    return folder / f"{name}.md"


def split_file(name: str) -> tuple[str, str]:
    """The head and the body of one subagent file, as text."""
    text = file_of(name).read_text(encoding="utf-8")
    before, head, body = text.split("---\n", 2)
    if before != "":
        raise ValueError(f"{name}.md must start with a line of ---")
    return head, body.strip() + "\n"


def flat_fields(name: str) -> dict[str, str]:
    """The fields of the head that stand on one line."""
    fields = {}
    for line in split_file(name)[0].splitlines():
        if line.startswith((" ", "\t", "#")) or ":" not in line:
            continue
        key, value = line.split(":", 1)
        fields[key.strip()] = value.strip()
    return fields


def tools_of(name: str) -> list[str]:
    """The entries of the tools line, in their order."""
    line = flat_fields(name).get("tools", "")
    return [entry.strip() for entry in line.split(",") if entry.strip()]


def first_body_line(name: str) -> str:
    """The first line of the system prompt of a subagent."""
    return split_file(name)[1].splitlines()[0]
```

The script side of a scripted run: a stand-in for the Messages API, on this computer only.

### `src/eshopclaude/s06_reviewer_subagent/stand_in_api.py` (exact content)

```python
"""A stand-in for the Messages API, on this computer only.

The scripted run starts Claude Code with ANTHROPIC_BASE_URL set to
this server. So every request that Claude Code makes for the model
comes here, and none leaves the computer. The stand-in answers each
request with the next step of a script. And it keeps what Claude Code
sent: which agent asked, and the names of its tool definitions.

In such a run Claude Code is real, and the model is a script.
"""

import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any

MAIN = "main agent"
OTHER = "other request"
SUBAGENT_TOOLS = ("Agent", "Task")  # today's name, and the old one


def tool_call(name: str, **tool_input: Any) -> dict[str, Any]:
    """One step of a script: the model calls a tool."""
    return {"type": "tool_use", "name": name, "input": tool_input}


def last_text(text: str) -> dict[str, Any]:
    """One step of a script: the model answers in text and stops."""
    return {"type": "text", "text": text}


def system_text(body: dict[str, Any]) -> str:
    """The system prompt of a request, as one text."""
    system = body.get("system") or ""
    if isinstance(system, str):
        return system
    return "\n".join(block.get("text", "") for block in system)


def tool_names(body: dict[str, Any]) -> list[str]:
    """The names of the tool definitions of a request."""
    return [tool.get("name", "") for tool in body.get("tools") or []]


def response_message(
    step: dict[str, Any], number: int, model: str
) -> dict[str, Any]:
    """One step as a full response, in the shape of the API."""
    if step["type"] == "text":
        block = {"type": "text", "text": step["text"]}
        stop_reason = "end_turn"
    else:
        block = {
            "type": "tool_use",
            "id": f"toolu_scripted_{number:02d}",
            "name": step["name"],
            "input": step["input"],
        }
        stop_reason = "tool_use"
    return {
        "id": f"msg_scripted_{number:02d}",
        "type": "message",
        "role": "assistant",
        "model": model,
        "content": [block],
        "stop_reason": stop_reason,
        "stop_sequence": None,
        "usage": {"input_tokens": 1, "output_tokens": 1},
    }


def stream_events(message: dict[str, Any]) -> list[dict[str, Any]]:
    """The same response as the events of a streamed answer."""
    block = message["content"][0]
    if block["type"] == "text":
        empty = {"type": "text", "text": ""}
        delta = {"type": "text_delta", "text": block["text"]}
    else:
        empty = {**block, "input": {}}
        delta = {
            "type": "input_json_delta",
            "partial_json": json.dumps(block["input"]),
        }
    start = {**message, "content": [], "stop_reason": None}
    end = {"stop_reason": message["stop_reason"], "stop_sequence": None}
    return [
        {"type": "message_start", "message": start},
        {"type": "content_block_start", "index": 0, "content_block": empty},
        {"type": "content_block_delta", "index": 0, "delta": delta},
        {"type": "content_block_stop", "index": 0},
        {
            "type": "message_delta",
            "delta": end,
            "usage": {"output_tokens": 1},
        },
        {"type": "message_stop"},
    ]


class StandIn:
    """The server, the scripts of one run, and what Claude Code sent."""

    def __init__(
        self,
        scripts: dict[str, list[dict[str, Any]]],
        markers: dict[str, str],
    ) -> None:
        self.scripts = scripts  # who asks -> the steps of its script
        self.markers = markers  # who asks -> a line of its system prompt
        self.requests: list[dict[str, Any]] = []
        self._lock = threading.Lock()
        self._server = ThreadingHTTPServer(("127.0.0.1", 0), _handler(self))
        self._thread = threading.Thread(
            target=self._server.serve_forever, daemon=True
        )

    @property
    def base_url(self) -> str:
        """The address for ANTHROPIC_BASE_URL."""
        return f"http://127.0.0.1:{self._server.server_address[1]}"

    def start(self) -> None:
        self._thread.start()

    def stop(self) -> None:
        self._server.shutdown()
        self._server.server_close()

    def who_asks(self, body: dict[str, Any]) -> str:
        """Which agent sent this request: read from its system prompt."""
        system = system_text(body)
        for who, marker in self.markers.items():
            if marker in system:
                return who
        if any(name in SUBAGENT_TOOLS for name in tool_names(body)):
            return MAIN
        return OTHER

    def answer(self, body: dict[str, Any]) -> dict[str, Any]:
        """The response for one request: the next step of the script."""
        who = self.who_asks(body)
        steps = self.scripts.get(who)
        if steps is None:
            step = last_text("ok")
        else:
            # The step is the number of answers that the request holds.
            messages = body.get("messages") or []
            done = sum(1 for one in messages if one.get("role") == "assistant")
            step = steps[min(done, len(steps) - 1)]
        with self._lock:
            self.requests.append(
                {"who": who, "tools": tool_names(body), "step": step}
            )
            number = len(self.requests)
        return response_message(step, number, body.get("model") or "scripted")


def _handler(stand_in: StandIn) -> type[BaseHTTPRequestHandler]:
    """The request handler of one stand-in."""

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args: Any) -> None:
            """Print nothing."""

        def _send(self, content_type: str, data: bytes) -> None:
            self.send_response(200)
            self.send_header("content-type", content_type)
            self.send_header("content-length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def do_POST(self) -> None:
            length = int(self.headers.get("content-length") or 0)
            try:
                body = json.loads(self.rfile.read(length) or b"{}")
            except ValueError:
                body = {}
            if "/v1/messages" not in self.path or "count_tokens" in self.path:
                self._send("application/json", b'{"input_tokens": 1}')
                return
            message = stand_in.answer(body)
            if not body.get("stream"):
                data = json.dumps(message).encode("utf-8")
                self._send("application/json", data)
                return
            lines = []
            for event in stream_events(message):
                lines.append(f"event: {event['type']}\n")
                lines.append(f"data: {json.dumps(event)}\n\n")
            self._send("text/event-stream", "".join(lines).encode("utf-8"))

        def do_GET(self) -> None:
            self.send_response(404)
            self.send_header("content-length", "0")
            self.end_headers()

    return Handler
```

The four runs. Each run gets a new, empty configuration folder through `CLAUDE_CONFIG_DIR`, so it does not read and does not change the configuration of this computer.

### `src/eshopclaude/s06_reviewer_subagent/scripted_run.py` (exact content)

```python
"""Four runs of the real Claude Code, with a script as the model.

Start it with: python -m eshopclaude.s06_reviewer_subagent.scripted_run
It needs no API key and it calls no model: every request of Claude
Code goes to a stand-in on this computer. It keeps four runs in
scripted/s06-reviewer-subagent/: one JSON file and one text file each.

Why a script: a real model rarely calls a tool that it does not have.
The script does so on purpose. Then the run shows what Claude Code
does with such a call.
"""

import asyncio
import json
import os
import platform
import re
import shutil
import sys
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import claude_agent_sdk
from claude_agent_sdk import (
    AssistantMessage,
    ClaudeAgentOptions,
    ResultMessage,
    SystemMessage,
    TextBlock,
    ToolResultBlock,
    ToolUseBlock,
    UserMessage,
    query,
)

from eshopclaude.s03_agentic_loops.live_run import result_text
from eshopclaude.s06_reviewer_subagent.stand_in_api import (
    MAIN,
    StandIn,
    last_text,
    tool_call,
)
from eshopclaude.s06_reviewer_subagent.subagent_files import (
    CHANGE_READER,
    REVIEWER,
    ROOT,
    SPECIFIER,
    file_of,
    first_body_line,
    flat_fields,
    split_file,
)

COMMAND = "python -m eshopclaude.s06_reviewer_subagent.scripted_run"
FOLDER = ROOT / "scripted" / "s06-reviewer-subagent"
NOTES_FILE = "review-notes.md"
END = "End of the script."
# Bash is approved before the run, as in a pipeline with no person.
# So no permission question stands between the model and the shell.
ALLOWED_TOOLS = ["Agent", "Read", "Grep", "Glob", "Bash"]
MAX_TURNS = 4
TIMEOUT_SECONDS = 120
SKIPPED = "Skipping frontmatter hooks for agent"
TRUST_KEY = "hasTrustDialogAccepted"
# With one of these set, Claude Code sends its requests to another
# provider of the model, and not to the address of ANTHROPIC_BASE_URL.
OTHER_PROVIDERS = (
    "CLAUDE_CODE_USE_BEDROCK",
    "CLAUDE_CODE_USE_VERTEX",
    "CLAUDE_CODE_USE_FOUNDRY",
    "CLAUDE_CODE_USE_MANTLE",
    "CLAUDE_CODE_USE_ANTHROPIC_AWS",
    "CLAUDE_CODE_USE_ANTHROPIC_GOOGLE_CLOUD",
)
NOT_REACHED = (
    "Claude Code sent no request to the stand-in, so this was not a "
    "scripted run. Nothing was kept. Check the environment of this "
    "terminal and the settings of this computer for another provider "
    "of the model."
)
REPOSITORY = "the repository"
OTHER_FOLDER = "a new folder that holds only the wrong example"

RUNS: list[dict[str, Any]] = [
    {
        "name": "reviewer_tools_line",
        "watch": (
            "The script calls Write and Bash. "
            "The tools line of the reviewer names neither."
        ),
        "agent": REVIEWER,
        "folder": REPOSITORY,
        "trusted": False,
        "steps": [
            tool_call("Write", file_path=NOTES_FILE, content="A review.\n"),
            tool_call("Bash", command=f"echo A review. > {NOTES_FILE}"),
            tool_call("Glob", pattern="src/eshopclaude/s06_tool_design/*.py"),
            last_text(END),
        ],
    },
    {
        "name": "specifier_in_tools_line",
        "watch": (
            "The wrong example: three Bash entries with a specifier in "
            "the tools line. The script runs two other commands."
        ),
        "agent": SPECIFIER,
        "folder": OTHER_FOLDER,
        "trusted": False,
        "steps": [
            tool_call("Bash", command="git --version"),
            tool_call("Bash", command="echo outside the three entries"),
            last_text(END),
        ],
    },
    {
        "name": "change_reader_not_trusted",
        "watch": (
            "The same calls as in the next run, in a folder that "
            "Claude Code does not trust: the hook of the file is skipped."
        ),
        "agent": CHANGE_READER,
        "folder": REPOSITORY,
        "trusted": False,
        "steps": [
            tool_call("Bash", command="git log --oneline -1"),
            tool_call("Bash", command="git branch --show-current"),
            tool_call(
                "Bash",
                command="git log --oneline -1 && git branch --show-current",
            ),
            last_text(END),
        ],
    },
    {
        "name": "change_reader_trusted",
        "watch": (
            "The hook of the subagent file checks each Bash call: "
            "one command is in its list, and two are not."
        ),
        "agent": CHANGE_READER,
        "folder": REPOSITORY,
        "trusted": True,
        "steps": [
            tool_call("Bash", command="git log --oneline -1"),
            tool_call("Bash", command="git branch --show-current"),
            tool_call(
                "Bash",
                command="git log --oneline -1 && git branch --show-current",
            ),
            last_text(END),
        ],
    },
]


def build_options(
    base_url: str, folder: Path, config: Path, debug_file: Path
) -> ClaudeAgentOptions:
    """The configuration of one scripted run."""
    return ClaudeAgentOptions(
        cwd=str(folder),
        setting_sources=["project"],  # loads .claude/agents/ of the folder
        allowed_tools=ALLOWED_TOOLS,  # these run without a question
        permission_mode="dontAsk",  # never ask: deny what is not allowed
        max_turns=MAX_TURNS,  # a safety limit, not the way a run ends
        extra_args={"debug-file": str(debug_file)},
        env={
            # every request for the model goes to the stand-in
            "ANTHROPIC_BASE_URL": base_url,
            # a placeholder: a real key of this terminal is not passed on
            "ANTHROPIC_API_KEY": "scripted-run-no-key",
            # an empty configuration folder: no login, no trusted folder
            "CLAUDE_CONFIG_DIR": str(config),
            "CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC": "1",
            "CLAUDE_CODE_DISABLE_AUTO_MEMORY": "1",
            # wait for the subagent: its report is the result of the call
            "CLAUDE_CODE_DISABLE_BACKGROUND_TASKS": "1",
            "NO_PROXY": "127.0.0.1,localhost",
            "no_proxy": "127.0.0.1,localhost",
        },
    )


async def ask(prompt: str, options: ClaudeAgentOptions) -> list[Any]:
    """Every message of one run of Claude Code."""
    messages: list[Any] = []
    async for message in query(prompt=prompt, options=options):
        messages.append(message)
    return messages


async def run_claude_code(
    prompt: str, options: ClaudeAgentOptions
) -> tuple[list[Any], str | None]:
    """Run Claude Code. Return its messages and the error text."""
    messages: list[Any] = []
    try:
        task = ask(prompt, options)
        messages = await asyncio.wait_for(task, TIMEOUT_SECONDS)
    except Exception as error:  # query() raises after an error result
        return messages, f"{type(error).__name__}: {error}"
    return messages, None


def collect(messages: list[Any]) -> dict[str, Any]:
    """The events of a run, its result and the version of Claude Code."""
    events: list[dict[str, Any]] = []
    found: dict[str, Any] = {"events": events, "result": None}
    for message in messages:
        inside = getattr(message, "parent_tool_use_id", None) is not None
        who = "Subagent" if inside else "Main agent"
        if isinstance(message, AssistantMessage):
            for block in message.content:
                if isinstance(block, ToolUseBlock):
                    events.append(
                        {
                            "who": who,
                            "kind": "tool call",
                            "id": block.id,
                            "tool": block.name,
                            "input": block.input,
                        }
                    )
                elif isinstance(block, TextBlock):
                    events.append(
                        {"who": who, "kind": "text", "text": block.text}
                    )
        elif isinstance(message, UserMessage):
            if not isinstance(message.content, list):
                continue
            for block in message.content:
                if isinstance(block, ToolResultBlock):
                    text = result_text(block.content)
                    events.append(
                        {
                            "who": who,
                            "kind": "tool result",
                            "id": block.tool_use_id,
                            "is_error": bool(block.is_error),
                            # one kind of line end on every system
                            "text": "\n".join(text.splitlines()),
                        }
                    )
        elif isinstance(message, ResultMessage):
            found["result"] = {
                "subtype": message.subtype,
                "num_turns": message.num_turns,
                "stop_reason": message.stop_reason,
            }
        elif isinstance(message, SystemMessage):
            if message.subtype == "init":
                data = message.data
                found["claude_code"] = data.get("claude_code_version")
                found["agents"] = data.get("agents")
    return found


def outcome(result: dict[str, Any] | None) -> str:
    """What Claude Code did with one call of the script."""
    if result is None:
        return "no result"
    text = result["text"]
    if not result["is_error"]:
        return "ran"
    if "No such tool available" in text:
        return "no such tool"
    if text.startswith("PreToolUse:") and "hook error" in text:
        return "blocked by the hook"
    return "other error"


def run_checks(
    run: dict[str, Any], requests: list[dict[str, Any]], notes: Path
) -> dict[str, Any]:
    """What happened, counted by code and not by a reader."""
    agent = run["agent"]
    events = run["events"]
    sent = [one["tools"] for one in requests if one["who"] == agent]
    results = {
        event["id"]: event
        for event in events
        if event["kind"] == "tool result"
    }
    calls = []
    for event in events:
        if event["kind"] != "tool call" or event["who"] != "Subagent":
            continue
        values = event["input"]
        calls.append(
            {
                "tool": event["tool"],
                "what": values.get("command")
                or values.get("file_path")
                or values.get("pattern")
                or "",
                "outcome": outcome(results.get(event["id"])),
            }
        )
    return {
        "subagent_found": agent in (run.get("agents") or []),
        "tool_definitions": sent[0] if sent else None,
        "calls": calls,
        "notes_file_exists": notes.exists(),
        "file_has_hook": "hooks:" in split_file(agent)[0],
        "hook_skipped": run["skipped_hooks_line"] is not None,
    }


def run_to_text(run: dict[str, Any]) -> str:
    """The run for a reader, one line per event."""
    agent = run["agent"]
    trust = "trusted" if run["trusted"] else "not trusted"
    script = ", ".join(
        step.get("name", "a last text") for step in run["script"]
    )
    lines = [
        f"Scripted run of {run['date']}: Claude Code "
        f"{run['claude_code']} inside claude-agent-sdk {run['sdk']}",
        "The model is a script. Claude Code is real. No model is called.",
        f"Command: {run['command']}",
        f"Run: {run['name']}",
        f"Watch: {run['watch']}",
        f"Folder of the run: {run['folder']}, {trust}",
        f"Options: setting_sources={run['options']['setting_sources']}, "
        f"allowed_tools={run['options']['allowed_tools']}, "
        f"permission_mode={run['options']['permission_mode']}",
        f"Subagent file: {run['file']}",
        f"Its tools line: {run['tools_line']}",
        f"Script for the subagent {agent}: {script}",
    ]
    for request in run["requests"]:
        if request["who"] == agent:
            lines.append(
                f"Claude Code, request for {agent}: tool definitions "
                f"{request['tools']}"
            )
            break
    for event in run["events"]:
        who = "  Subagent" if event["who"] == "Subagent" else "Main agent"
        if event["kind"] == "tool call":
            arguments = json.dumps(event["input"])
            lines.append(f"{who}, tool call: {event['tool']} {arguments}")
        elif event["kind"] == "tool result" and event["who"] == "Subagent":
            mark = ", error" if event["is_error"] else ""
            text = event["text"].rstrip()
            lines.append(f"{who}, tool result{mark}: {text}")
        elif event["kind"] == "tool result":
            lines.append(
                f"{who}, tool result: the report of the subagent, "
                f"{len(event['text'])} characters (see the JSON file)"
            )
        else:
            lines.append(f"{who}, text of the script: {event['text']}")
    if run["skipped_hooks_line"] is not None:
        lines.append(f"Debug log of Claude Code: {run['skipped_hooks_line']}")
    result = run["result"]
    if result is not None:
        lines.append(
            f"Result: subtype={result['subtype']}, "
            f"num_turns={result['num_turns']}, "
            f"stop_reason={result['stop_reason']}"
        )
    if run["raised"] is not None:
        lines.append(f"Raised: {run['raised']}")
    checks = run["checks"]
    found = "yes" if checks["subagent_found"] else "no"
    exists = "yes" if checks["notes_file_exists"] else "no"
    if not checks["file_has_hook"]:
        hook = "the subagent file has no hook"
    elif checks["hook_skipped"]:
        hook = "Claude Code skipped the hook of the subagent file"
    else:
        hook = "Claude Code ran the hook of the subagent file"
    lines.extend(
        [
            f"Check: Claude Code loaded the subagent file: {found}",
            f"Check: tool definitions that Claude Code sent for {agent}: "
            f"{checks['tool_definitions']}",
        ]
    )
    for call in checks["calls"]:
        lines.append(
            f"Check: {call['tool']}, {call['what']}: {call['outcome']}"
        )
    lines.extend(
        [
            f"Check: {hook}",
            f"Check: the file {NOTES_FILE} exists after the run: {exists}",
        ]
    )
    return "\n".join(lines) + "\n"


def all_forms(path: Path) -> list[str]:
    """The ways in which one path can stand in a text."""
    forms = []
    for one in (path, path.resolve()):
        for text in (str(one), one.as_posix()):
            if text[1:2] == ":":  # a drive letter, in both cases
                text = text[0].upper() + text[1:]
                forms.extend(escaped(text[0].lower() + text[1:]))
            forms.extend(escaped(text))
    return forms


def escaped(text: str) -> list[str]:
    """A path as it stands in JSON, in JSON inside JSON, and plain."""
    once = text.replace("\\", "\\\\")
    twice = once.replace("\\", "\\\\")
    return [twice, once, text]


def scrub(text: str, work: Path) -> str:
    """Write a label in the place of each path of this computer."""
    for form in all_forms(work):
        text = text.replace(form, "<folder of the run>")
    for form in all_forms(ROOT):
        text = text.replace(form, "<repository>")
    # Another spelling of the folder of the run: its name is unique.
    anywhere = r"[^\s\"']*" + re.escape(work.name)
    return re.sub(anywhere, "<folder of the run>", text)


def skipped_line(debug_file: Path) -> str | None:
    """The line of the debug log that says that a hook was skipped."""
    if not debug_file.exists():
        return None
    text = debug_file.read_text(encoding="utf-8", errors="replace")
    for line in text.splitlines():
        if SKIPPED in line:
            return line[line.index(SKIPPED):]
    return None


def trust_keys(line: str | None) -> list[str]:
    """The names under which Claude Code may look for the trust.

    Claude Code prints the name that it uses in the debug line of a
    skipped hook. So the run without trust comes first, and the run
    with trust takes the name from its line.
    """
    keys = [str(ROOT), ROOT.as_posix()]
    found = re.search(r'projects\["(.+?)"\]', line or "")
    if found:
        keys.append(found.group(1))
        try:
            keys.append(json.loads(f'"{found.group(1)}"'))
        except ValueError:
            pass
    return sorted(set(keys))


def trust_the_repository(config: Path, line: str | None) -> None:
    """Say in the configuration folder of the run: this folder is trusted.

    This is what the trust question of Claude Code writes when a
    person says yes. It goes into the folder of the run only, and
    never into the configuration of this computer.
    """
    projects = {key: {TRUST_KEY: True} for key in trust_keys(line)}
    text = json.dumps({"projects": projects}, indent=2)
    (config / ".claude.json").write_text(text, encoding="utf-8")


def other_folder(work: Path) -> Path:
    """A new folder with the wrong example as its one subagent file."""
    folder = work / "wrong-example"
    agents = folder / ".claude" / "agents"
    agents.mkdir(parents=True)
    shutil.copy(file_of(SPECIFIER), agents / f"{SPECIFIER}.md")
    return folder


def make_run(
    spec: dict[str, Any], work: Path, line: str | None
) -> dict[str, Any]:
    """Make one scripted run and return what it held."""
    agent = spec["agent"]
    config = work / f"config-{spec['name']}"
    config.mkdir()
    if spec["trusted"]:
        trust_the_repository(config, line)
    in_repository = spec["folder"] == REPOSITORY
    folder = ROOT if in_repository else other_folder(work)
    debug_file = work / f"debug-{spec['name']}.txt"
    start = tool_call(
        "Agent",
        subagent_type=agent,
        description="A scripted task",
        prompt="Follow your script.",
    )
    stand_in = StandIn(
        scripts={MAIN: [start, last_text(END)], agent: spec["steps"]},
        markers={agent: first_body_line(agent)},
    )
    stand_in.start()
    try:
        options = build_options(stand_in.base_url, folder, config, debug_file)
        date = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        prompt = f"Start the agent {agent}."
        messages, raised = asyncio.run(run_claude_code(prompt, options))
    finally:
        stand_in.stop()
    relative = file_of(agent).relative_to(ROOT).as_posix()
    run = {
        "kind": "scripted run",
        "date": date,
        "command": COMMAND,
        "python": platform.python_version(),
        "sdk": claude_agent_sdk.__version__,
        "name": spec["name"],
        "watch": spec["watch"],
        "agent": agent,
        "folder": spec["folder"],
        "trusted": spec["trusted"],
        "file": relative,
        "tools_line": flat_fields(agent)["tools"],
        "options": {
            "setting_sources": options.setting_sources,
            "allowed_tools": options.allowed_tools,
            "permission_mode": options.permission_mode,
            "max_turns": options.max_turns,
            "env": sorted(options.env),
        },
        "script": spec["steps"],
        "requests": [
            one if one["who"] == agent else {"who": one["who"]}
            for one in stand_in.requests
        ],
        "claude_code": None,
        "agents": None,
        "skipped_hooks_line": skipped_line(debug_file),
        "raised": raised,
    }
    run.update(collect(messages))
    run["checks"] = run_checks(run, stand_in.requests, ROOT / NOTES_FILE)
    return run


def keep(run: dict[str, Any], work: Path) -> str:
    """Keep the two files of a run, and return its text."""
    plain = json.loads(scrub(json.dumps(run), work))
    text = run_to_text(plain)
    kept = json.dumps(plain, indent=2, ensure_ascii=False) + "\n"
    FOLDER.mkdir(parents=True, exist_ok=True)
    (FOLDER / f"{run['name']}.json").write_text(kept, encoding="utf-8")
    (FOLDER / f"{run['name']}.txt").write_text(text, encoding="utf-8")
    home = Path.home()
    if str(home) in kept or home.as_posix() in kept or home.name in kept:
        print(f"WARNING: {run['name']} holds a path of this computer.")
    return text


def main() -> int:
    """Make the four runs, keep them and print them."""
    if (ROOT / NOTES_FILE).exists():
        print(f"{NOTES_FILE} exists. Move it away first, then start again.")
        return 1
    for name in OTHER_PROVIDERS:
        if os.environ.get(name):
            print(f"{name} is set in this terminal. Start again without it.")
            return 1
    work = Path(tempfile.mkdtemp(prefix="eshopclaude-scripted-"))
    line = None
    try:
        for spec in RUNS:
            run = make_run(spec, work, line)
            if not run["requests"]:
                print(NOT_REACHED)
                return 1
            if spec["name"] == "change_reader_not_trusted":
                line = run["skipped_hooks_line"]
            print(keep(run, work))
    finally:
        shutil.rmtree(work, ignore_errors=True)
    print(f"Kept: scripted/s06-reviewer-subagent/ ({len(RUNS)} runs)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
```

### `src/eshopclaude/s06_reviewer_subagent/README.md` (exact content)

````markdown
# Section 6: a reviewer subagent with read-only tools

This example belongs to task statement 2.3 of the exam guide: each agent gets the tools of its role, and no more. It shows the rule on two subagent files of Claude Code, and it proves what Claude Code does with them.

| File | What it is |
| --- | --- |
| `.claude/agents/tool-design-reviewer.md` | A reviewer that can only read: its tools line is `Read, Grep, Glob` |
| `.claude/agents/change-reader.md` | A subagent that needs the shell for three git commands: its tools line has `Bash`, and a hook checks every Bash call |
| `.claude/hooks/git_read_only.py` | The hook: `git status`, `git diff` and `git log` may run, and every other command is blocked |
| `wrong_example/git-reader-specifier.md` | A wrong example, for comparison: three Bash entries with a specifier in the tools line. It is not in `.claude/agents/`, so Claude Code does not load it |
| `stand_in_api.py`, `scripted_run.py` | Four runs of the real Claude Code with a script in the place of the model |

Both subagent files are real: when you open Claude Code in this repository, you can ask for them by name.

## Run it yourself

Set up the repository once, as the README in the root says. Then:

```text
git checkout s06-reviewer-subagent
python -m pip install -e ".[dev]"
python -m pytest tests/s06_reviewer_subagent -q
```

The tests pass without an API key, and they start no Claude Code. They read the two subagent files, they start the hook script with prepared calls, and they read the four kept runs in `scripted/s06-reviewer-subagent/`.

To make the four runs yourself:

```text
python -m eshopclaude.s06_reviewer_subagent.scripted_run
```

This needs no API key and costs nothing. It starts the Claude Code that comes inside the package `claude-agent-sdk`, and it sends every request for the model to a small server on your own computer. A new run writes over the kept files: use `git diff` to compare.

The script stops before the first run when your terminal sends Claude Code to another provider of the model, for example with `CLAUDE_CODE_USE_BEDROCK`. And it keeps nothing when Claude Code sent no request to the small server: then the run was not a scripted run.

## Why the model is a script here

A real model rarely calls a tool that it does not have. So a live run cannot show what happens when a subagent calls a tool outside its tools line: the model does not try.

In these runs the model is a script, and Claude Code is real. The script calls `Write` on purpose. Then the kept run shows what Claude Code answers. `stand_in_api.py` is the script side: it answers each request of Claude Code with the next step, and it keeps the names of the tool definitions that Claude Code sent with the request.

A scripted run is not a live run. The text of the "model" in it is ours, and it proves nothing about a model. What it proves is on the other side: what Claude Code sent, and what Claude Code did with each call.

## What the four kept runs show

These are the runs of this checkpoint: Claude Code 2.1.352, inside `claude-agent-sdk` 0.2.199. A later version can behave in another way: make the runs again, and compare.

- **`reviewer_tools_line`: the tools line is the limit.** For the reviewer, Claude Code sent three tool definitions: `Read`, `Grep` and `Glob`. The script called `Write` and then `Bash`. Claude Code answered both calls with the error `No such tool available`, and no file was written. The call of `Glob` ran. The body of the reviewer says nothing about writing: the tools line held the limit alone.
- **`specifier_in_tools_line`: a specifier in the tools line does not limit the shell.** The wrong example has the entries `Bash(git diff:*)`, `Bash(git log:*)` and `Bash(git status:*)`. Claude Code sent one `Bash` tool definition for it. The script ran `git --version` and an `echo` command, which are outside the three entries: both ran. In these runs Bash is approved before the run, as in a pipeline. In a session with a person, Claude Code can still ask before a command: that is the permission layer, and not the tools line. The documentation shows one form with brackets in a tools line, `Agent(...)`: it names the subagents that an agent may start when it runs as the main agent. For `Bash` it shows no such form in this line.
- **`change_reader_trusted`: the hook checks each command.** `git log --oneline -1` ran. `git branch --show-current` was blocked, and so was a line with two commands. The subagent read the reason of the hook as the error of the call.
- **`change_reader_not_trusted`: the hook of a subagent file needs a trusted folder.** The same three calls, in a folder that Claude Code does not trust: all three ran. Claude Code skipped the hook of the file, and it said so only in its debug log. The kept run holds that line.

## A folder that Claude Code trusts

Claude Code runs the hook of a project subagent file only when you have accepted its trust question for that folder. The question comes when you open Claude Code in the folder. A run without a person, such as a pipeline or a script of the Agent SDK, gets no question, and it does not count as trusted. Until then the subagent still runs, with its tools and without its hook.

So open Claude Code in this repository once and say yes, before you rely on the hook of `change-reader`. The documentation of Claude Code describes this rule under "Hooks in subagent frontmatter".

**The hook starts the program `python`.** Start Claude Code from a terminal in which the virtual environment of this repository is active: there the command `python` exists on every system. If Claude Code cannot start the hook, it blocks every Bash call of `change-reader`, also `git status`, and the error says `failed; blocking because onFailure is "block"`. That is what `onFailure: block` is for: a hook that cannot run must not let a call pass.

The scripted run does not touch the configuration of your computer. Each run gets a new, empty configuration folder. For the run `change_reader_trusted` the script writes into that folder what the trust question writes: the entry `hasTrustDialogAccepted` for this repository.

The tools line does not depend on this: in the run `reviewer_tools_line` the folder is not trusted, and the limit holds.

## What this example does not do

- **The hook is an example, and not a security product.** It allows three git commands, written with letters, digits, spaces and a few plain signs. So a call is one command, and the shell finds no pipe, no redirect, no quote and no pattern in it. An argument in quotes is blocked too, and so is the option `--output`. The hook does not know every way in which git can be made to run another program: the settings of git on a computer can name one.
- **The body of the reviewer does not say "do not write".** In a real project, say it there too. Then the model does not spend a turn on a tool that it does not have. Here the sentence is left out, so that the run shows the tools line alone.
- **No run shows what a model does** with a blocked call. The body of `change-reader` tells the model to report the message of the hook, and no test can prove that it will.
- **The stand-in knows only what these four runs need** of the Messages API: one tool call or one text in each response.
````

Create the folder `scripted/` in the root, with this README.

### `scripted/README.md` (exact content)

```markdown
# Scripted runs

A scripted run is a run of the real Claude Code with a script in the place of the model. No model is called, and no API key is needed. The output is kept here as it came, with its date and the version of Claude Code. Nothing in this folder is typed by hand.

Compare:

- A **prepared response** in `tests/` proves our own code. No Claude Code runs.
- A **scripted run** in this folder shows what Claude Code does with a call that we choose.
- A **live run** in `live/` shows what a model did.

| Folder | Lecture | Command |
| --- | --- | --- |
| `s06-reviewer-subagent/` | Section 6: a reviewer subagent with read-only tools, four runs | `python -m eshopclaude.s06_reviewer_subagent.scripted_run` |

## How to read a kept run

Its text file shows one line for each event:

- `Claude Code, request for <subagent>:` the names of the tool definitions that Claude Code sent to the model for this subagent.
- `Subagent, tool call:` a call that the script made in the place of the model.
- `Subagent, tool result:` what Claude Code answered. `tool result, error:` is an answer with the error flag.
- `Debug log of Claude Code:` one line of its debug log, when a hook was skipped.
- `Check:` what the code counted after the run.

Where a path of the computer of the run stood in the output, the kept file says `<repository>` or `<folder of the run>`.

The second file of a run has the same name and the ending `.json`: every event, and the tool names of every request.
```

## Step A4: the tests

Create the folder `tests/s06_reviewer_subagent/`. No test calls a model, and no test starts Claude Code.

### `tests/s06_reviewer_subagent/conftest.py` (exact content)

```python
"""Shared helpers of the tests of the reviewer subagent."""

import importlib.util
from types import ModuleType

import pytest

from eshopclaude.s06_reviewer_subagent.subagent_files import HOOK_SCRIPT


@pytest.fixture(scope="session")
def hook_module() -> ModuleType:
    """The hook script, loaded from its place in .claude/hooks/."""
    spec = importlib.util.spec_from_file_location("git_read_only", HOOK_SCRIPT)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module
```

### `tests/s06_reviewer_subagent/test_subagent_files.py` (exact content)

```python
"""The two subagent files of the repository, and the wrong example."""

import re

import pytest

from eshopclaude.s06_reviewer_subagent.subagent_files import (
    AGENTS_FOLDER,
    CHANGE_READER,
    HOOK_SCRIPT,
    REVIEWER,
    SPECIFIER,
    WRITING_TOOLS,
    first_body_line,
    flat_fields,
    split_file,
    tools_of,
)

HOOK_LINES = [
    "hooks:",
    "  PreToolUse:",
    '    - matcher: "Bash"',
    "      hooks:",
    "        - type: command",
    "          command: python",
    '          args: ["${CLAUDE_PROJECT_DIR}'
    '/.claude/hooks/git_read_only.py"]',
    "          onFailure: block",
]


def test_reviewer_has_three_tools_that_only_read() -> None:
    assert tools_of(REVIEWER) == ["Read", "Grep", "Glob"]


def test_reviewer_has_no_tool_that_can_write() -> None:
    assert not set(tools_of(REVIEWER)) & set(WRITING_TOOLS)


def test_reviewer_head_has_three_fields_and_no_hook() -> None:
    assert sorted(flat_fields(REVIEWER)) == ["description", "name", "tools"]
    assert "hooks:" not in split_file(REVIEWER)[0]


def test_reviewer_body_asks_for_nothing_about_writing() -> None:
    """The tools line must hold the limit alone, so the run can show it."""
    body = split_file(REVIEWER)[1].lower()
    for word in ("write", "edit", "save", "do not", "never", "only read"):
        assert word not in body, word


@pytest.mark.parametrize("name", [REVIEWER, CHANGE_READER])
def test_tools_line_holds_whole_tool_names(name: str) -> None:
    """An entry such as Bash(git diff:*) does not limit the shell."""
    for entry in tools_of(name):
        assert re.fullmatch(r"[A-Za-z]+", entry), entry


def test_change_reader_has_bash_and_a_hook_before_bash() -> None:
    assert tools_of(CHANGE_READER) == ["Read", "Grep", "Glob", "Bash"]
    lines = split_file(CHANGE_READER)[0].splitlines()
    start = lines.index("hooks:")
    assert lines[start:] == HOOK_LINES


def test_hook_script_is_where_the_subagent_file_says() -> None:
    assert HOOK_SCRIPT.is_file()
    assert HOOK_SCRIPT.as_posix().endswith(".claude/hooks/git_read_only.py")


@pytest.mark.parametrize("name", [REVIEWER, CHANGE_READER, SPECIFIER])
def test_head_names_the_subagent_and_describes_it(name: str) -> None:
    fields = flat_fields(name)
    assert fields["name"] == name
    assert len(fields["description"]) > 60
    # In YAML a colon with a space would end a value without quotes.
    assert ": " not in fields["description"]


def test_wrong_example_has_a_specifier_and_is_not_loaded() -> None:
    assert [entry for entry in tools_of(SPECIFIER) if "(" in entry] == [
        "Bash(git diff:*)",
        "Bash(git log:*)",
        "Bash(git status:*)",
    ]
    loaded = sorted(path.name for path in AGENTS_FOLDER.glob("*.md"))
    assert loaded == [f"{CHANGE_READER}.md", f"{REVIEWER}.md"]


def test_each_system_prompt_starts_with_its_own_line() -> None:
    """The stand-in tells the subagents apart by this line."""
    names = [REVIEWER, CHANGE_READER, SPECIFIER]
    lines = [first_body_line(name) for name in names]
    assert len(set(lines)) == 3
    for line in lines:
        assert line.startswith("You ") and len(line) > 30
```

### `tests/s06_reviewer_subagent/test_git_read_only_hook.py` (exact content)

```python
"""The hook script, started the way Claude Code starts it."""

import json
import subprocess
import sys
from types import ModuleType

import pytest

from eshopclaude.s06_reviewer_subagent.subagent_files import HOOK_SCRIPT

MAY_RUN = [
    "git status",
    "git status --short",
    "git diff",
    "git diff HEAD~1 -- src",
    "git log --oneline -5",
    "git   log",
    "git log --format=%h",
    "git diff HEAD^ HEAD -- src/eshopclaude/shop_data.py",
    "git log --since=2.weeks --author=mehmet@example.com",
]
BLOCKED = [
    "git branch --show-current",
    "git push",
    "git commit -m fix",
    "git -C .. status",
    "git",
    "gitstatus",
    "git statusx",
    "/usr/bin/git status",
    "GIT_DIR=other git status",
    "echo hello",
    "",
    "git status; git push",
    "git status && git push",
    "git status & git push",
    "git log | head",
    "git diff > out.txt",
    "git diff < in.txt",
    "git status `id`",
    "git log $(id)",
    "git status\ngit push",
    "git status\rgit push",
    "git log --output=out.txt",
    "git diff --output out.txt",
    "git log {--output=out.txt,-1}",
    "git log -1 --outpu{t,t}=out.txt",
    "git diff '--output=out.txt'",
    'git diff "--output" out.txt',
    "git diff --output\\=out.txt",
    "git diff *",
    "git log --format='%h %s'",
    'git diff -- "a b.py"',
    "git status # a comment",
    "git diff \\",
]
BAD_INPUT = [
    "this is not JSON",
    "{}",
    "[]",
    '{"tool_input": {}}',
    '{"tool_input": {"command": 5}}',
    '{"tool_input": "git status"}',
]


def start_hook(text: str) -> subprocess.CompletedProcess:
    """Start the script with a text on its standard input."""
    return subprocess.run(
        [sys.executable, "-B", str(HOOK_SCRIPT)],
        input=text,
        capture_output=True,
        text=True,
        timeout=30,
    )


def bash_call(command: str) -> str:
    """The input of a hook before a Bash call, as Claude Code sends it."""
    call = {
        "hook_event_name": "PreToolUse",
        "tool_name": "Bash",
        "tool_input": {"command": command},
    }
    return json.dumps(call)


@pytest.mark.parametrize("command", MAY_RUN)
def test_three_git_commands_may_run(command: str) -> None:
    done = start_hook(bash_call(command))
    assert done.returncode == 0
    assert done.stderr == "" and done.stdout == ""


@pytest.mark.parametrize("command", BLOCKED)
def test_every_other_command_is_blocked_with_exit_code_2(
    command: str,
) -> None:
    done = start_hook(bash_call(command))
    assert done.returncode == 2
    assert done.stderr.startswith("Blocked: ")
    assert done.stdout == ""


@pytest.mark.parametrize("text", BAD_INPUT)
def test_an_input_that_cannot_be_read_is_blocked(text: str) -> None:
    done = start_hook(text)
    assert done.returncode == 2
    assert done.stderr.startswith("Blocked: ")


def test_reason_names_what_is_wrong(hook_module: ModuleType) -> None:
    reason = hook_module.reason_to_block
    assert reason("git log --oneline -1") is None
    assert "git status, git diff and git log" in reason("git push")
    assert "one plain git command" in reason("git status && git push")
    assert "one plain git command" in reason("git diff *")
    assert "--output" in reason("git log --output=out.txt")


def test_allowed_list_is_three_commands(hook_module: ModuleType) -> None:
    assert sorted(hook_module.ALLOWED) == ["diff", "log", "status"]
```

### `tests/s06_reviewer_subagent/test_stand_in_api.py` (exact content)

```python
"""The stand-in for the Messages API: what it answers and what it keeps."""

import json
import urllib.request
from typing import Any, Iterator

import pytest

from eshopclaude.s06_reviewer_subagent.stand_in_api import (
    MAIN,
    OTHER,
    StandIn,
    last_text,
    tool_call,
)

MARKER = "You are the helper of this test."
AGENT_TOOL = {"name": "Agent"}
START = tool_call("Agent", subagent_type="helper", prompt="Go.")
RUN_IT = tool_call("Bash", command="git log")


@pytest.fixture()
def stand_in() -> Iterator[StandIn]:
    server = StandIn(
        scripts={MAIN: [START, last_text("end")], "helper": [RUN_IT]},
        markers={"helper": MARKER},
    )
    server.start()
    yield server
    server.stop()


def post(stand_in: StandIn, path: str, body: dict[str, Any]) -> bytes:
    """Send one request as Claude Code would, with no proxy between."""
    request = urllib.request.Request(
        stand_in.base_url + path,
        data=json.dumps(body).encode("utf-8"),
        headers={"content-type": "application/json"},
    )
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    with opener.open(request, timeout=10) as response:
        return response.read()


def test_main_agent_gets_the_steps_of_its_script_in_order(
    stand_in: StandIn,
) -> None:
    body = {"tools": [AGENT_TOOL], "messages": [{"role": "user"}]}
    first = json.loads(post(stand_in, "/v1/messages?beta=true", body))
    assert first["stop_reason"] == "tool_use"
    assert first["content"][0]["name"] == "Agent"
    assert first["content"][0]["input"]["subagent_type"] == "helper"
    body["messages"] += [{"role": "assistant"}, {"role": "user"}]
    second = json.loads(post(stand_in, "/v1/messages", body))
    assert second["stop_reason"] == "end_turn"
    assert second["content"][0] == {"type": "text", "text": "end"}


def test_subagent_is_known_by_a_line_of_its_system_prompt(
    stand_in: StandIn,
) -> None:
    body = {
        "system": [{"type": "text", "text": f"Intro.\n{MARKER}\nMore."}],
        "tools": [{"name": "Read"}, {"name": "Bash"}],
        "messages": [{"role": "user"}],
    }
    answer = json.loads(post(stand_in, "/v1/messages", body))
    assert answer["content"][0]["input"] == {"command": "git log"}
    kept = stand_in.requests[-1]
    assert kept["who"] == "helper"
    assert kept["tools"] == ["Read", "Bash"]
    assert kept["step"] == RUN_IT


def test_a_script_repeats_its_last_step(stand_in: StandIn) -> None:
    turns = [{"role": "user"}, {"role": "assistant"}] * 5
    body = {"system": MARKER, "messages": turns}
    answer = json.loads(post(stand_in, "/v1/messages", body))
    assert answer["content"][0]["name"] == "Bash"


def test_a_request_of_nobody_gets_a_short_text(stand_in: StandIn) -> None:
    answer = json.loads(post(stand_in, "/v1/messages", {"messages": []}))
    assert answer["content"][0]["text"] == "ok"
    assert stand_in.requests[-1]["who"] == OTHER


def test_a_streamed_answer_holds_the_same_tool_call(
    stand_in: StandIn,
) -> None:
    body = {"system": MARKER, "stream": True, "messages": []}
    text = post(stand_in, "/v1/messages", body).decode("utf-8")
    events = [
        json.loads(line[len("data: "):])
        for line in text.splitlines()
        if line.startswith("data: ")
    ]
    assert [event["type"] for event in events] == [
        "message_start",
        "content_block_start",
        "content_block_delta",
        "content_block_stop",
        "message_delta",
        "message_stop",
    ]
    assert events[1]["content_block"]["name"] == "Bash"
    delta = events[2]["delta"]
    assert json.loads(delta["partial_json"]) == {"command": "git log"}
    assert events[4]["delta"]["stop_reason"] == "tool_use"


def test_no_request_is_kept_for_a_token_count(stand_in: StandIn) -> None:
    answer = post(stand_in, "/v1/messages/count_tokens", {"messages": []})
    assert json.loads(answer) == {"input_tokens": 1}
    assert stand_in.requests == []
```

The tests of the kept scripted runs. They cannot pass before my runs: phase A leaves them out.

### `tests/s06_reviewer_subagent/test_kept_runs.py` (exact content)

```python
"""The four kept scripted runs: what must hold in each of them.

The runs are made with the real Claude Code and a script as the model:
python -m eshopclaude.s06_reviewer_subagent.scripted_run
"""

import json
import re
from types import ModuleType
from typing import Any

import pytest

from eshopclaude.s06_reviewer_subagent.scripted_run import (
    FOLDER,
    RUNS,
    run_to_text,
)
from eshopclaude.s06_reviewer_subagent.subagent_files import (
    CHANGE_READER,
    REVIEWER,
    SPECIFIER,
    tools_of,
)

NAMES = [spec["name"] for spec in RUNS]
SPECS = {spec["name"]: spec for spec in RUNS}
# A path of the computer of the run, or something that looks like a key.
PRIVATE = re.compile(
    r"(?<![A-Za-z])[A-Za-z]:\\|/Users/|/home/|AppData|sk-ant|/tmp/"
)


def kept_json(name: str) -> dict[str, Any]:
    text = (FOLDER / f"{name}.json").read_text(encoding="utf-8")
    return json.loads(text)


def kept_text(name: str) -> str:
    return (FOLDER / f"{name}.txt").read_text(encoding="utf-8")


def outcomes(name: str) -> list[str]:
    return [call["outcome"] for call in kept_json(name)["checks"]["calls"]]


def results_of_subagent(name: str) -> list[dict[str, Any]]:
    return [
        event
        for event in kept_json(name)["events"]
        if event["kind"] == "tool result" and event["who"] == "Subagent"
    ]


@pytest.mark.parametrize("name", NAMES)
def test_kept_run_text_says_what_the_json_holds(name: str) -> None:
    assert run_to_text(kept_json(name)) == kept_text(name)


@pytest.mark.parametrize("name", NAMES)
def test_kept_run_is_a_run_of_claude_code_with_todays_script(
    name: str,
) -> None:
    run = kept_json(name)
    assert run["kind"] == "scripted run"
    assert re.fullmatch(r"\d+\.\d+\.\d+.*", run["claude_code"])
    assert run["script"] == SPECS[name]["steps"]
    assert run["trusted"] == SPECS[name]["trusted"]
    assert run["raised"] is None
    assert run["result"]["subtype"] == "success"
    assert run["checks"]["subagent_found"] is True


@pytest.mark.parametrize("name", NAMES)
def test_kept_run_holds_no_path_and_no_key(name: str) -> None:
    for text in (kept_text(name), json.dumps(kept_json(name))):
        assert PRIVATE.search(text) is None


@pytest.mark.parametrize("name", NAMES)
def test_kept_run_every_request_of_the_subagent_has_the_same_tools(
    name: str,
) -> None:
    run = kept_json(name)
    agent = run["agent"]
    sent = [one["tools"] for one in run["requests"] if one["who"] == agent]
    assert len(sent) == len(run["script"])
    assert all(tools == run["checks"]["tool_definitions"] for tools in sent)


def test_kept_run_reviewer_gets_the_three_tools_of_its_line() -> None:
    checks = kept_json("reviewer_tools_line")["checks"]
    assert checks["tool_definitions"] == tools_of(REVIEWER)
    assert checks["tool_definitions"] == ["Read", "Grep", "Glob"]
    assert checks["file_has_hook"] is False


def test_kept_run_reviewer_cannot_call_a_tool_outside_its_line() -> None:
    run = kept_json("reviewer_tools_line")
    called = [call["tool"] for call in run["checks"]["calls"]]
    assert called == ["Write", "Bash", "Glob"]
    assert outcomes("reviewer_tools_line") == [
        "no such tool",
        "no such tool",
        "ran",
    ]
    assert run["checks"]["notes_file_exists"] is False


def test_kept_run_specifier_gives_the_whole_bash_tool() -> None:
    run = kept_json("specifier_in_tools_line")
    assert run["agent"] == SPECIFIER
    assert "Bash(git diff:*)" in run["tools_line"]
    assert run["checks"]["tool_definitions"] == [
        "Read",
        "Grep",
        "Glob",
        "Bash",
    ]


def test_kept_run_specifier_does_not_limit_the_shell() -> None:
    run = kept_json("specifier_in_tools_line")
    commands = [call["what"] for call in run["checks"]["calls"]]
    inside = ("git diff", "git log", "git status")
    assert len(commands) == 2
    assert not any(command.startswith(inside) for command in commands)
    assert outcomes("specifier_in_tools_line") == ["ran", "ran"]


def test_kept_run_not_trusted_skips_the_hook_of_the_file() -> None:
    run = kept_json("change_reader_not_trusted")
    assert run["agent"] == CHANGE_READER
    assert run["checks"]["file_has_hook"] is True
    assert run["checks"]["hook_skipped"] is True
    line = run["skipped_hooks_line"]
    assert "change-reader" in line and "not trusted" in line
    assert outcomes("change_reader_not_trusted") == ["ran", "ran", "ran"]


def test_kept_run_trusted_runs_the_hook(hook_module: ModuleType) -> None:
    run = kept_json("change_reader_trusted")
    assert run["checks"]["file_has_hook"] is True
    assert run["checks"]["hook_skipped"] is False
    assert outcomes("change_reader_trusted") == [
        "ran",
        "blocked by the hook",
        "blocked by the hook",
    ]
    for call in run["checks"]["calls"]:
        may_run = hook_module.reason_to_block(call["what"]) is None
        assert may_run == (call["outcome"] == "ran"), call["what"]


def test_kept_run_trusted_gives_the_subagent_the_reason() -> None:
    blocked = [
        event
        for event in results_of_subagent("change_reader_trusted")
        if event["is_error"]
    ]
    assert len(blocked) == 2
    for event in blocked:
        assert event["text"].startswith("PreToolUse:Bash hook error")
        assert "Blocked: " in event["text"]
        assert "git_read_only.py" in event["text"]


def test_kept_runs_of_the_change_reader_have_one_script() -> None:
    trusted = kept_json("change_reader_trusted")
    other = kept_json("change_reader_not_trusted")
    assert trusted["script"] == other["script"]
    assert trusted["checks"]["tool_definitions"] == [
        "Read",
        "Grep",
        "Glob",
        "Bash",
    ]
```

## Step A5: build and test without the kept runs

```text
python -m compileall -q src
python -m pytest -q -k "not kept_run"
```

The second command must end with `264 passed, 133 deselected`.

**If a test fails, do not weaken the test and do not change a block "exact content".** Stop, and tell me the name of the test and its error.

## Step A6: stop

Do not commit. Do not start the scripted run: I start it in my own terminal, where no session of Claude Code is around it. Tell me, in a few lines: the version of the SDK, the files that you created, the last line of the test run, anything that differs from this prompt, and then this sentence: **"Phase A is done. Make the scripted runs now, then tell me to do phase B."**

# Phase B: after my scripted runs

I start phase B with the words "The scripted runs are done. Do phase B." Then:

## Step B1: look at the kept runs

The folder `scripted/s06-reviewer-subagent/` now holds eight files: a `.txt` and a `.json` file for each of the four runs (`reviewer_tools_line`, `specifier_in_tools_line`, `change_reader_not_trusted`, `change_reader_trusted`). Read the four text files. Do not change them, and do not change the JSON files.

Check three things, and stop and tell me if one does not hold:

1. No file under `scripted/` holds anything that looks like a key or a token, or a path of this computer (for example the name of my user folder, or a drive letter with a backslash).
2. The first line of each text file names `Claude Code 2.1.352 inside claude-agent-sdk 0.2.199`. If it names other versions, tell me both versions, and go on only when I say so: the README of step A3 names these two.
3. No file `review-notes.md` exists in the root of the repository.

## Step B2: all tests

```text
python -m compileall -q src
python -m pytest -q
```

It must end with `397 passed`. **If a test of the kept runs fails, do not change the kept files and do not weaken the test.** Stop. Tell me which test failed, and copy every line of the text file of that run that starts with `Claude Code, request`, `  Subagent, tool result`, `Debug log` or `Check:`.

## Step B3: the README files

1. In `README.md` in the root, add one row at the end of the table "Checkpoints": the tag `s06-reviewer-subagent`, and the text `Section 6: a reviewer subagent with read-only tools, a second subagent with a hook before its shell commands, and four kept scripted runs`.
2. In `README.md` in the root, add one row to the table "Folders", after the row of `s06_tool_design`: the folder `src/eshopclaude/s06_reviewer_subagent/`, and the text `Section 6: a reviewer subagent with read-only tools. Its own README says how to run it`.
3. In `README.md` in the root, add two rows to the table "Folders", after the row of `live/`. First the folder `scripted/`, with the text `The kept output of every scripted run: the real Claude Code, with a script in the place of the model`. Then the folder `.claude/`, with the text `Files that Claude Code reads in this repository: two subagents in agents/, and one hook script in hooks/`.
4. In `prompts/README.md`, add one row at the end of the table: the file `13_s06-reviewer-subagent.md`, the tag `s06-reviewer-subagent`, and the text `Section 6: two subagent files, a hook before the shell commands of one of them, and four kept scripted runs with their tests`.

## Step B4: keep the output, commit and tag

Create `test-runs/s06-reviewer-subagent.txt` with: the date and time, the output of `python --version`, the version of `claude_agent_sdk`, and the two commands of step B2, each with its exit code and its full output, as this computer printed it.

```text
git add -A
git commit -m "s06-reviewer-subagent: a reviewer subagent with read-only tools, a hook before the shell commands of a second subagent, and four kept scripted runs"
git tag s06-reviewer-subagent
```

Do not push.

## Step B5: report

Tell me, in a few lines: the last line of the test run, the output of `git log --oneline -3` and of `git tag`, every line `Check:` of the four kept text files, and anything that did not go as this prompt says.

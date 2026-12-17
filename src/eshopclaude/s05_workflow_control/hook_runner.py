"""Stands in for the SDK in a test: one tool call, with its hooks.

The SDK runs a tool call in this order: the hooks before the call,
the tool, the hooks after the call. This class does the same with
the hooks of our options and the tools of our server. It calls no
model. The kept live runs show the hooks inside a real run.
"""

import asyncio
import re
from dataclasses import dataclass
from typing import Any

from claude_agent_sdk import ClaudeAgentOptions

from eshopclaude.s03_agentic_loops.sdk_tools import SERVER_NAME
from eshopclaude.s05_workflow_control.result_format import result_data

EXACT_NAMES = re.compile(r"[A-Za-z0-9_\- ,|]+")
# Our own text for a hook that failed. The SDK has a text of its own.
HOOK_FAILED = 'A hook failed, and its matcher says on_failure="block".'


def matches(matcher: str | None, tool_name: str) -> bool:
    """True when a matcher of a hook covers this tool name.

    The rules are those of the hooks reference. A matcher that is
    left out covers every tool. Letters, digits, _ - , | and spaces
    mean exact names. Any other character makes the matcher a
    regular expression.
    """
    if matcher in (None, "", "*"):
        return True
    if EXACT_NAMES.fullmatch(matcher):
        names = [name.strip() for name in re.split(r"[|,]", matcher)]
        return tool_name in names
    return re.search(matcher, tool_name) is not None


@dataclass
class CallOutcome:
    """What one tool call led to."""

    denied: bool
    reason: str | None  # why a hook denied the call
    data: Any  # what the model would read, as JSON data
    raw: Any = None  # what the tool returned, before the hooks
    changed: bool = False  # True when a hook replaced the result


class HookRunner:
    """Runs tool calls of one session through the hooks of the options."""

    def __init__(
        self,
        options: ClaudeAgentOptions,
        tools: list[Any],
        session_id: str = "session-1",
    ) -> None:
        """Keep the hooks of the options and the tools, by full name."""
        self.hooks = options.hooks or {}
        self.tools = {
            f"mcp__{SERVER_NAME}__{tool.name}": tool for tool in tools
        }
        self.session_id = session_id
        self.calls = 0

    def call(self, name: str, tool_input: dict[str, Any]) -> CallOutcome:
        """One tool call, by the short name of the tool."""
        return asyncio.run(self._call(name, tool_input))

    async def _call(
        self, name: str, tool_input: dict[str, Any]
    ) -> CallOutcome:
        full_name = f"mcp__{SERVER_NAME}__{name}"
        self.calls += 1
        hook_input = {
            "session_id": self.session_id,
            "hook_event_name": "PreToolUse",
            "tool_name": full_name,
            "tool_input": dict(tool_input),
            "tool_use_id": f"toolu_{self.calls:02d}",
        }
        for output in await self._run("PreToolUse", hook_input):
            specific = output.get("hookSpecificOutput", {})
            if specific.get("permissionDecision") == "deny":
                reason = specific.get("permissionDecisionReason")
                return CallOutcome(True, reason, None)
        result = await self.tools[full_name].handler(dict(tool_input))
        content = result["content"]
        raw = result_data(content)
        hook_input["hook_event_name"] = "PostToolUse"
        hook_input["tool_response"] = content
        changed = False
        for output in await self._run("PostToolUse", hook_input):
            specific = output.get("hookSpecificOutput", {})
            if "updatedToolOutput" in specific:
                content = specific["updatedToolOutput"]
                changed = True
        return CallOutcome(False, None, result_data(content), raw, changed)

    async def _run(
        self, event: str, hook_input: dict[str, Any]
    ) -> list[dict[str, Any]]:
        """The outputs of every hook that matches this tool call."""
        outputs = []
        for matcher in self.hooks.get(event, []):
            if not matches(matcher.matcher, hook_input["tool_name"]):
                continue
            for hook in matcher.hooks:
                try:
                    output = await hook(
                        dict(hook_input),
                        hook_input["tool_use_id"],
                        {"signal": None},
                    )
                except Exception:
                    # The documented rule of on_failure, imitated here.
                    # No kept run of this section shows it in the SDK.
                    if matcher.on_failure != "block":
                        continue  # without it, the call goes ahead
                    output = {
                        "hookSpecificOutput": {
                            "hookEventName": event,
                            "permissionDecision": "deny",
                            "permissionDecisionReason": HOOK_FAILED,
                        }
                    }
                outputs.append(output)
        return outputs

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

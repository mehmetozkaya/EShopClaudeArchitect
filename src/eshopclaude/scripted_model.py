"""The model as a script: prepared responses in the shape of the API."""

import copy
import json
from pathlib import Path
from types import SimpleNamespace
from typing import Any


def to_message(data: dict[str, Any]) -> SimpleNamespace:
    """Turn one response in the JSON shape of the API into an object."""
    content = []
    for block in data["content"]:
        if block["type"] == "tool_use":
            content.append(
                SimpleNamespace(
                    type="tool_use",
                    id=block["id"],
                    name=block["name"],
                    input=dict(block["input"]),
                )
            )
        else:
            # a real answer can also hold thinking, which has no text
            content.append(
                SimpleNamespace(type=block["type"], text=block.get("text", ""))
            )
    return SimpleNamespace(
        id=data["id"],
        type=data["type"],
        role=data["role"],
        model=data["model"],
        content=content,
        stop_reason=data["stop_reason"],
        stop_sequence=data["stop_sequence"],
        usage=SimpleNamespace(**data["usage"]),
    )


class ScriptedModel:
    """Stands in for the model in a test, with prepared responses."""

    def __init__(self, responses: list[dict[str, Any]]) -> None:
        """Keep the prepared responses, in their order."""
        self.responses = list(responses)
        self.requests: list[dict[str, Any]] = []

    def create(self, **request: Any) -> SimpleNamespace:
        """Store the request and return the next prepared response."""
        self.requests.append(copy.deepcopy(request))
        if len(self.requests) > len(self.responses):
            raise RuntimeError("The script has no response left.")
        return to_message(self.responses[len(self.requests) - 1])

    @classmethod
    def load(cls, path: str | Path) -> "ScriptedModel":
        """Read a JSON file with a list of prepared responses."""
        text = Path(path).read_text(encoding="utf-8")
        return cls(json.loads(text))

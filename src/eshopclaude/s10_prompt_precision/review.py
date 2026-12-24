"""One review request: a system prompt of ours, and one change.

Both requests of this example are the same, but for the system
prompt. So a difference between the two answers has two possible
reasons only: the prompt, and the chance in every answer of a model.
"""

import json
import re
from pathlib import Path
from typing import Any

from eshopclaude.settings import MODEL

HERE = Path(__file__).parent
CHANGE = HERE / "change"
CHANGED_FILES = (
    "services/basket/vouchers.py",
    "services/basket/tests/test_vouchers.py",
)
PROMPT_FILES = {
    "first_prompt": "prompts/first_review.md",
    "second_prompt": "prompts/second_review.md",
}
SEVERITIES = ("important", "nit")
MAX_TOKENS = 16000  # the thinking of the model counts toward this limit
QUESTION = (
    "Review this change of the Basket service of EShopClaude. Both files "
    "are new. Start each finding on a new line with its file and its "
    "line number, in the form file:line.\n\n"
)
# A finding starts with its place. A model can put signs of Markdown,
# the number of a list, or a word such as "Location:" before it.
SIGNS = r"[\s#>*`|\-\d.:)(\[\]]*"
PLACE = re.compile(
    rf"^{SIGNS}(?:[A-Za-z]+[:*`|\-)\]]{SIGNS})?"
    r"((?:[\w.-]+/)*[\w-]+\.py)[`*]*(?::|,? lines? )(\d+)"
)
FIELD = re.compile(
    r"^[\s*\-]*(category|severity|issue|(?:suggested )?fix)[\s*]*:[\s*]*(.*)$",
    re.IGNORECASE,
)
NO_FINDINGS = "no findings"


def system_prompt(name: str) -> str:
    """The text of one of the two prompt files."""
    return (HERE / PROMPT_FILES[name]).read_text(encoding="utf-8")


def numbered(path: str) -> str:
    """One file of the change, with a number before each line."""
    text = (CHANGE / path).read_text(encoding="utf-8")
    lines = text.splitlines()
    return "\n".join(
        f"{number:3d} {line}".rstrip()
        for number, line in enumerate(lines, start=1)
    )


def change_text() -> str:
    """The change, as the model gets it."""
    files = [
        f'<file path="{path}">\n{numbered(path)}\n</file>'
        for path in CHANGED_FILES
    ]
    return "<change>\n" + "\n".join(files) + "\n</change>"


def review_request(name: str) -> dict[str, Any]:
    """The request to the Messages API: only the system prompt differs."""
    return {
        "model": MODEL,
        "max_tokens": MAX_TOKENS,
        "system": system_prompt(name),
        "messages": [{"role": "user", "content": QUESTION + change_text()}],
    }


def full_path(path: str) -> str:
    """The path of a changed file, also when only its name is given."""
    for one in CHANGED_FILES:
        if one == path or one.endswith("/" + path):
            return one
    return path


def findings_of(answer: str) -> list[dict[str, Any]]:
    """The findings of an answer: each one starts with its place."""
    findings: list[dict[str, Any]] = []
    for line in answer.splitlines():
        field = FIELD.match(line)
        place = None if field else PLACE.match(line)
        if place:
            findings.append(
                {
                    "file": full_path(place.group(1)),
                    "line": int(place.group(2)),
                    "fields": {},
                    "text": line.strip(),
                }
            )
        elif findings:
            if field:
                name = field.group(1).lower().replace("suggested ", "")
                findings[-1]["fields"][name] = field.group(2)
            findings[-1]["text"] += "\n" + line.rstrip()
    for finding in findings:
        finding["text"] = finding["text"].rstrip()
    return findings


def severity_of(finding: dict[str, Any]) -> str:
    """The severity that a finding names in a field of its own."""
    words = re.findall(r"[A-Za-z]+", finding["fields"].get("severity", ""))
    return words[0].lower() if words else ""


def says_no_findings(answer: str) -> bool:
    """The answer says itself that there is no finding."""
    return answer.strip(" .*`\n").lower() == NO_FINDINGS


def known_problems() -> list[dict[str, Any]]:
    """The four problems that we put into the change."""
    path = HERE / "known_problems.json"
    return json.loads(path.read_text(encoding="utf-8"))

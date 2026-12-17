# Prompt 06: the prompt of a subagent, with findings and sources (tag `s04-context-passing`)

This prompt builds the second example of Section 4. It starts from the tag `s04-coordinator`.

The case: the research has six findings about three suppliers. Now a subagent writes the report. A subagent does not get the conversation of the coordinator: the prompt of the call is the only thing that reaches it.

The example teaches three things:

1. The complete findings go into the prompt. A prompt that only points at them ("use what we found") gives the subagent nothing.
2. Each finding keeps its content (a claim and an excerpt) apart from its source (a document, a section and a date), so the report can name the source of every fact.
3. A good task for a subagent has an objective, an output format, guidance on its sources, and boundaries.

This prompt has **two phases**. Between them I make two live runs with my API key, in my own terminal. You never need the key, and you never make a live run yourself.

## Rules

1. Work only in this folder, the root of the repository. Change no file in `prompts/`, but the one row of the last step. Change no file of an earlier checkpoint and no file in `exercises/`, except the files that this prompt names.
2. Create exactly the files of this prompt. **Copy every block "exact content" as it is.** These files were tested before this prompt was written, with `claude-agent-sdk` 0.2.198 on Python 3.10.
3. Keep every line of Python at 79 characters or less: the code is shown in a video.
4. **The installed package decides the names.** If a name of this prompt does not exist in the installed package `claude_agent_sdk` (a class, a field, an option), do not guess and do not rewrite the file: stop, and tell me the name and what the package has instead.
5. Never read, print or write an API key, a token or the value of an environment variable. A live run script may only test whether `ANTHROPIC_API_KEY` is set.
6. The Python command is `python`. When a command fails, stop and tell me the error.
7. Do not push.

# Phase A: the data, the code and its tests

## Step A1: check the starting point

Run `git status`, `git tag` (it lists `s00-start`, `s03-loop`, `s03-sdk-agent` and `s04-coordinator`) and `python -m pytest -q` (`54 passed`). The only changes that `git status` shows are in `prompts/`: the prompt files `06_s04-context-passing.md` and `07_ce02-subagent-prompt.md`. They are mine: leave them as they are.

## Step A2: the findings as data

### `data/research_findings.json` (exact content)

```json
[
  {
    "id": "F1",
    "claim": "Alder sells the AP-Dock 8 at 41.00 USD per unit, for an order of 200 units or more.",
    "excerpt": "AP-Dock 8: 41.00 USD per unit, for an order of 200 units or more.",
    "document": "alder_offer.md",
    "section": "2. Prices",
    "date": "2026-10-02"
  },
  {
    "id": "F2",
    "claim": "Alder delivers 21 days after the order.",
    "excerpt": "Lead time: 21 days after the order, from our warehouse in Hamburg.",
    "document": "alder_offer.md",
    "section": "3. Delivery",
    "date": "2026-10-02"
  },
  {
    "id": "F3",
    "claim": "Lotus Port sells the LP-D10 at 33.50 USD per unit, with a minimum order of 500 units.",
    "excerpt": "| LP-D10 | 10 | 33.50 USD | 500 units |",
    "document": "lotus_port_price_list.md",
    "section": "1. Docking stations",
    "date": "2026-09-15"
  },
  {
    "id": "F4",
    "claim": "Lotus Port delivers in 45 days by sea freight, and customs and local transport are not included.",
    "excerpt": "Lead time: 45 days by sea freight to a port in the European Union.",
    "document": "lotus_port_price_list.md",
    "section": "2. Delivery",
    "date": "2026-09-15"
  },
  {
    "id": "F5",
    "claim": "Harbor Dock sells the HD-11 Pro at 46.00 USD per unit, with no minimum order, and 5 percent off for 50 units or more.",
    "excerpt": "No minimum order. An order of 50 units or more gets 5 percent off.",
    "document": "harbor_dock_terms.md",
    "section": "1. Products and prices",
    "date": "2026-11-10"
  },
  {
    "id": "F6",
    "claim": "Harbor Dock delivers 10 days after the order.",
    "excerpt": "Lead time: 10 days after the order.",
    "document": "harbor_dock_terms.md",
    "section": "2. Delivery",
    "date": "2026-11-10"
  }
]
```

### `src/eshopclaude/s04_coordinators/findings.py` (exact content)

```python
"""The findings of the research, as data.

A finding has its content (a claim and an excerpt) and its source
(a document, a section and the date of the document).
"""

import json
from dataclasses import dataclass

from eshopclaude.shop_data import DATA_DIR


@dataclass(frozen=True)
class Finding:
    """One finding: what was found, and where it is from."""

    id: str
    claim: str
    excerpt: str
    document: str
    section: str
    date: str


def load_findings() -> list[Finding]:
    """Return the findings from research_findings.json."""
    path = DATA_DIR / "research_findings.json"
    records = json.loads(path.read_text(encoding="utf-8"))
    return [Finding(**record) for record in records]
```

## Step A3: the prompt of the subagent

### `src/eshopclaude/s04_coordinators/subagent_prompt.py` (exact content)

```python
"""The prompt of a subagent: the only thing that reaches it.

A subagent does not get the conversation of the coordinator. So the
prompt carries the task and the complete findings, and it keeps the
content of each finding apart from its source.
"""

import json
from typing import Any

from claude_agent_sdk import ClaudeAgentOptions

from eshopclaude.s04_coordinators.findings import Finding

REPORT_WRITER_PROMPT = """\
You write short reports for the EShopClaude catalog team.
You have no tools. You know only what your prompt holds.
Never invent a supplier, a price or a source.
"""

# The weak prompt points at the findings. It does not hold them.
WEAK_PROMPT = (
    "Recommend one supplier of USB-C docking stations for a first "
    "order of 100 units. Use what we found about the three suppliers."
)

TASK = """\
Objective: recommend one supplier of USB-C docking stations for a
first order of 100 units, and say why in at most 100 words.

Output format: first the recommendation. Then a list "Sources" with
one line for each finding that you used: its id, its document, its
section and its date.

Sources: use only the findings below. Each finding has its content
(a claim and an excerpt) and, apart from it, its source.

Boundaries: add no fact that is not in the findings. If the findings
cannot answer the question, say what is missing.
"""

FINDINGS_HEAD = "FINDINGS (JSON):"


def finding_to_dict(finding: Finding) -> dict[str, Any]:
    """One finding for the prompt: content apart from metadata."""
    return {
        "id": finding.id,
        "claim": finding.claim,
        "excerpt": finding.excerpt,
        "source": {
            "document": finding.document,
            "section": finding.section,
            "date": finding.date,
        },
    }


def build_subagent_prompt(findings: list[Finding]) -> str:
    """The full prompt: the task, then every finding with its source."""
    data = [finding_to_dict(finding) for finding in findings]
    block = json.dumps(data, indent=2, ensure_ascii=False)
    return f"{TASK}\n{FINDINGS_HEAD}\n{block}\n"


def findings_in_prompt(prompt: str) -> list[Any]:
    """The findings that a prompt holds, read back from its text."""
    _, head, block = prompt.partition(FINDINGS_HEAD)
    if not head:
        return []
    try:
        data = json.loads(block)
    except json.JSONDecodeError:
        return []
    return data if isinstance(data, list) else []


def missing_from_prompt(prompt: str, findings: list[Finding]) -> list[str]:
    """The ids of the findings that are not complete in the prompt."""
    present = findings_in_prompt(prompt)
    return [
        finding.id
        for finding in findings
        if finding_to_dict(finding) not in present
    ]


def build_writer_options() -> ClaudeAgentOptions:
    """A new context for the report writer: only its two prompts."""
    return ClaudeAgentOptions(
        system_prompt=REPORT_WRITER_PROMPT,  # its own system prompt
        tools=[],  # no tool: it works only from its prompt
        allowed_tools=[],
        permission_mode="dontAsk",
        max_turns=2,  # a safety limit: one answer is enough
        setting_sources=[],  # no settings, no CLAUDE.md of this computer
    )
```

## Step A4: the live run script

I start it with `python -m eshopclaude.s04_coordinators.prompt_live_run`. It calls the real model twice, so it costs a little money. You do not run it.

### `src/eshopclaude/s04_coordinators/prompt_live_run.py` (exact content)

```python
"""Two live runs of the report writer: a weak prompt, a full prompt.

Start it with: python -m eshopclaude.s04_coordinators.prompt_live_run
It calls the real model, so it costs a little money. It keeps two
runs in live/s04-context-passing/: one JSON and one text file each.

Each run starts the report writer with a new context, its own system
prompt and one prompt string. No settings file and no CLAUDE.md file
of the computer is loaded, so nothing else reaches it.
"""

import asyncio
import json
import os
import platform
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import claude_agent_sdk
from claude_agent_sdk import ResultMessage, SystemMessage, query

from eshopclaude.s03_agentic_loops.live_run import (
    NO_KEY,
    event_lines,
    reported_model,
)
from eshopclaude.s04_coordinators.findings import Finding, load_findings
from eshopclaude.s04_coordinators.live_run import indent, message_to_dict
from eshopclaude.s04_coordinators.subagent_prompt import (
    WEAK_PROMPT,
    build_subagent_prompt,
    build_writer_options,
    findings_in_prompt,
    missing_from_prompt,
)

COMMAND = "python -m eshopclaude.s04_coordinators.prompt_live_run"
ROOT = Path(__file__).resolve().parents[3]
FOLDER = ROOT / "live" / "s04-context-passing"


async def run_writer(prompt: str) -> tuple[list[Any], str | None]:
    """Run the report writer. Return its messages and the error text."""
    messages: list[Any] = []
    try:
        options = build_writer_options()
        async for message in query(prompt=prompt, options=options):
            messages.append(message)
    except Exception as error:  # query() raises after an error result
        return messages, str(error)
    return messages, None


def answer_of(messages: list[Any]) -> str:
    """The text of the result message, or an empty text."""
    for message in reversed(messages):
        if isinstance(message, ResultMessage):
            return message.result or ""
    return ""


def run_checks(
    prompt: str, answer: str, findings: list[Finding]
) -> dict[str, Any]:
    """What the prompt held and what the answer names, counted by code."""
    documents = sorted({finding.document for finding in findings})
    return {
        "findings_in_prompt": len(findings_in_prompt(prompt)),
        "missing_from_prompt": missing_from_prompt(prompt, findings),
        "documents_named_in_answer": [
            name for name in documents if name in answer
        ],
        "findings_named_in_answer": [
            finding.id for finding in findings if finding.id in answer
        ],
    }


def run_to_text(run: dict[str, Any], messages: list[Any]) -> str:
    """The run for a reader."""
    options = run["options"]
    checks = run["checks"]
    lines = [
        f"Live run of {run['date']}, model {run['model']}, "
        f"claude-agent-sdk {run['sdk']}",
        f"Command: {run['command']}",
        f"Options: tools={options['tools']}, "
        f"permission_mode={options['permission_mode']}, "
        f"max_turns={options['max_turns']}",
        f"Prompt ({run['prompt_name']}):",
    ]
    lines.extend(indent(run["prompt"]))
    for message in messages:
        lines.extend(event_lines(message))
    if run["raised"] is not None:
        lines.append(f"Raised: {run['raised']}")
    lines.extend(
        [
            f"Check: findings in the prompt: "
            f"{checks['findings_in_prompt']} of {run['findings']}",
            f"Check: documents that the answer names: "
            f"{checks['documents_named_in_answer']}",
            f"Check: findings that the answer names: "
            f"{checks['findings_named_in_answer']}",
        ]
    )
    return "\n".join(lines) + "\n"


def make_run(name: str, prompt_name: str, prompt: str) -> str:
    """Make one live run, keep its two files, return its text."""
    date = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    findings = load_findings()
    options = build_writer_options()
    messages, raised = asyncio.run(run_writer(prompt))
    first_init = next(
        (
            index
            for index, message in enumerate(messages)
            if isinstance(message, SystemMessage)
            and message.subtype == "init"
        ),
        None,
    )
    run = {
        "kind": "live run",
        "date": date,
        "command": COMMAND,
        "python": platform.python_version(),
        "sdk": claude_agent_sdk.__version__,
        "prompt_name": prompt_name,
        "prompt": prompt,
        "findings": len(findings),
        "options": {
            "tools": options.tools,
            "allowed_tools": options.allowed_tools,
            "permission_mode": options.permission_mode,
            "max_turns": options.max_turns,
            "system_prompt": options.system_prompt,
        },
        "model": reported_model(messages),
        "checks": run_checks(prompt, answer_of(messages), findings),
        "messages": [
            message_to_dict(message, index == first_init)
            for index, message in enumerate(messages)
        ],
        "raised": raised,
    }
    text = run_to_text(run, messages)
    kept = json.dumps(run, indent=2, ensure_ascii=False) + "\n"
    FOLDER.mkdir(parents=True, exist_ok=True)
    (FOLDER / f"{name}.json").write_text(kept, encoding="utf-8")
    (FOLDER / f"{name}.txt").write_text(text, encoding="utf-8")
    home = str(Path.home())
    if home in kept or home.replace("\\", "\\\\") in kept:
        print("WARNING: a kept file holds a path of this computer.")
    return text


def main() -> int:
    """Make the two runs and print them."""
    if not os.environ.get("ANTHROPIC_API_KEY"):
        print(NO_KEY)
        return 1
    full_prompt = build_subagent_prompt(load_findings())
    print(make_run("weak_prompt", "the weak prompt", WEAK_PROMPT))
    print(make_run("full_prompt", "the full prompt", full_prompt))
    print("Kept: live/s04-context-passing/ (2 runs)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
```

In `live/README.md`, add this row at the end of the table:

```text
| `s04-context-passing/` | Section 4: the prompt of a subagent, weak and full | `python -m eshopclaude.s04_coordinators.prompt_live_run` |
```

## Step A5: the tests

### `tests/s04_coordinators/test_subagent_prompt.py` (exact content)

```python
"""Tests of the findings and of the subagent prompt. No model call."""

import json

from eshopclaude.s04_coordinators.findings import load_findings
from eshopclaude.s04_coordinators.research_tools import document_head
from eshopclaude.s04_coordinators.subagent_prompt import (
    FINDINGS_HEAD,
    REPORT_WRITER_PROMPT,
    TASK,
    WEAK_PROMPT,
    build_subagent_prompt,
    build_writer_options,
    findings_in_prompt,
    missing_from_prompt,
)
from eshopclaude.shop_data import load_supplier_document

ALL_IDS = ["F1", "F2", "F3", "F4", "F5", "F6"]


def test_six_findings_each_with_content_and_source():
    findings = load_findings()
    assert [finding.id for finding in findings] == ALL_IDS
    for finding in findings:
        assert finding.claim and finding.excerpt
        assert finding.document and finding.section and finding.date


def test_every_excerpt_stands_word_for_word_in_its_document():
    for finding in load_findings():
        text = load_supplier_document(finding.document)
        assert finding.excerpt in text
        assert finding.date == document_head(finding.document)["date"]


def test_the_full_prompt_holds_every_finding_with_its_source():
    findings = load_findings()
    prompt = build_subagent_prompt(findings)
    assert missing_from_prompt(prompt, findings) == []


def test_the_prompt_keeps_content_apart_from_metadata():
    prompt = build_subagent_prompt(load_findings())
    for item in findings_in_prompt(prompt):
        assert sorted(item) == ["claim", "excerpt", "id", "source"]
        assert sorted(item["source"]) == ["date", "document", "section"]


def test_a_finding_that_is_left_out_is_reported():
    findings = load_findings()
    without_f3 = [finding for finding in findings if finding.id != "F3"]
    prompt = build_subagent_prompt(without_f3)
    assert missing_from_prompt(prompt, findings) == ["F3"]


def test_a_finding_that_lost_its_source_is_reported():
    findings = load_findings()
    items = findings_in_prompt(build_subagent_prompt(findings))
    del items[1]["source"]
    prompt = f"{TASK}\n{FINDINGS_HEAD}\n{json.dumps(items)}\n"
    assert missing_from_prompt(prompt, findings) == ["F2"]


def test_the_weak_prompt_holds_no_finding():
    findings = load_findings()
    assert findings_in_prompt(WEAK_PROMPT) == []
    assert missing_from_prompt(WEAK_PROMPT, findings) == ALL_IDS


def test_the_task_has_its_four_parts():
    for part in ["Objective:", "Output format:", "Sources:", "Boundaries:"]:
        assert part in TASK


def test_the_report_writer_has_no_tool_and_its_own_system_prompt():
    options = build_writer_options()
    assert options.tools == []
    assert options.allowed_tools == []
    assert options.system_prompt == REPORT_WRITER_PROMPT
    assert options.max_turns == 2
    assert options.setting_sources == []
```

### `tests/s04_coordinators/test_kept_prompt_runs.py` (exact content)

```python
"""Tests of the two kept live runs in live/s04-context-passing/.

They read what a real model did. They call no model, and they say
nothing about the words of an answer.
"""

import json
from pathlib import Path
from typing import Any

from eshopclaude.s04_coordinators.findings import load_findings
from eshopclaude.s04_coordinators.subagent_prompt import (
    WEAK_PROMPT,
    build_subagent_prompt,
    missing_from_prompt,
)

FOLDER = (
    Path(__file__).resolve().parents[2] / "live" / "s04-context-passing"
)


def load(name: str) -> dict[str, Any]:
    """One kept run."""
    return json.loads((FOLDER / name).read_text(encoding="utf-8"))


def last_result(run: dict[str, Any]) -> dict[str, Any]:
    """The last message of the run with the type ResultMessage."""
    results = [
        message
        for message in run["messages"]
        if message["type"] == "ResultMessage"
    ]
    assert results, "The run has no ResultMessage."
    return results[-1]


def test_kept_run_of_each_prompt_names_date_model_and_command():
    for name in ["weak_prompt.json", "full_prompt.json"]:
        run = load(name)
        assert run["kind"] == "live run"
        assert run["date"] and run["model"] and run["command"]


def test_kept_run_of_each_prompt_ends_with_a_success_result():
    for name in ["weak_prompt.json", "full_prompt.json"]:
        run = load(name)
        assert last_result(run)["subtype"] == "success"
        assert last_result(run)["result"]
        assert run["raised"] is None


def test_kept_run_of_the_weak_prompt_got_no_finding():
    run = load("weak_prompt.json")
    assert run["prompt"] == WEAK_PROMPT
    assert run["checks"]["findings_in_prompt"] == 0


def test_kept_run_of_the_full_prompt_got_every_finding():
    run = load("full_prompt.json")
    findings = load_findings()
    assert run["prompt"] == build_subagent_prompt(findings)
    assert missing_from_prompt(run["prompt"], findings) == []
    assert run["checks"]["findings_in_prompt"] == 6
```

## Step A6: build and test, without the kept runs

```text
python -m compileall -q src
python -m pytest -q -k "not kept_run"
```

The second command must end with `50 passed, 17 deselected`.

## Step A7: stop

Do not commit. Tell me, in a few lines: the files that you created, the last line of the test run, anything that differs from this prompt, and then this sentence: **"Phase A is done. Make the live run now, then tell me to do phase B."**

# Phase B: after my live runs

I start phase B with the words "The live run is done. Do phase B." Then:

## Step B1: look at the kept runs

Read the two text files in `live/s04-context-passing/`. Do not change them, and do not change the JSON files. Check that no file under `live/s04-context-passing/` holds anything that looks like a key or a token (for example a string that starts with `sk-`), or a path of this computer. If one does, stop and tell me.

## Step B2: all tests

```text
python -m compileall -q src
python -m pytest -q
```

It must end with `67 passed`. **If a test of the kept runs fails, do not change the kept files and do not weaken the test.** Stop, and tell me which test failed and what the kept run shows instead.

## Step B3: the README files

Add the part below at the end of `src/eshopclaude/s04_coordinators/README.md`. Then add, as its last lines, one text block (three backticks, the word `text`) with these lines, copied as they are: the line `weak_prompt.txt:`, then every line of `live/s04-context-passing/weak_prompt.txt` that starts with `Check:`; then the line `full_prompt.txt:`, then every line of `full_prompt.txt` that starts with `Check:`.

````markdown
## The prompt of a subagent

- `findings.py`: the findings of the research as data. A finding has its content (a claim and an excerpt) and its source (a document, a section and a date). The six findings are in `data/research_findings.json`. Each excerpt stands word for word in its supplier document.
- `subagent_prompt.py`: `build_subagent_prompt` writes the task and every finding into one prompt, with the content apart from the source. `missing_from_prompt` names each finding that is not complete in a prompt.
- `prompt_live_run.py`: two live runs of the report writer, one with a weak prompt and one with the full prompt. Their kept output is in `live/s04-context-passing/`.

Each run starts the report writer with a new context, its own system prompt and one prompt string: what the call of a coordinator gives a subagent. No settings file and no CLAUDE.md file of the computer is loaded. The run does not go through a coordinator, so the only thing that differs between the two runs is the prompt.

```text
git checkout s04-context-passing
python -m pytest tests/s04_coordinators -q
```

Read the two kept runs in `live/s04-context-passing/`: `weak_prompt.txt` and `full_prompt.txt`. The last lines of each run are checks that the code counted:
````

After that text block, add this part at the end of the same file (exact content). It was written from the two kept runs of this checkpoint, after the runs were made.

````markdown

## What the two kept runs show, as they came

- With the weak prompt, the report writer made no recommendation. It said that the findings were not in what it received, that it had no supplier names and no prices, and that it would not invent any. Then it listed what it needs.
- With the full prompt, it recommended Harbor Dock: the only supplier whose terms fit a first order of 100 units. The price of Alder holds only from 200 units, and Lotus Port needs at least 500 units.
- Its list "Sources" names four findings, each with its document, its section and its date, as the task asks.
- It also saw a gap in our own data. The claim of the finding F5 names a price of 46.00 USD, and the excerpt of F5 does not show that price. The answer says so, and asks to confirm the price in the document. This is what an excerpt is for: a reader can check a claim against the words of its source.
- The price of 43.70 USD with the discount is the model's own calculation, and the answer says that too.
- The system messages with the subtype `thinking_tokens` are messages of the SDK. Their content is not kept.
````

In the root `README.md`:

- Change the line that you added for the research case to:

```text
- **The course also adds the research case:** three supplier documents in `data/suppliers/`, and six findings from them in `data/research_findings.json`. The suppliers are invented for this course.
```

- Add one row at the end of the table "Checkpoints":

```text
| `s04-context-passing` | Section 4: the prompt of a subagent with the complete findings and their sources, and two kept live runs |
```

In `prompts/README.md`, add this row at the end of the table:

```text
| `06_s04-context-passing.md` | `s04-context-passing` | Section 4: the findings as data, the prompt of a subagent with every finding and its source, and two kept live runs |
```

## Step B4: keep the output, commit and tag

Create `test-runs/s04-context-passing.txt` with: the date and time, the output of `python --version`, the version of `claude_agent_sdk`, and the two commands of step B2 with their exit codes and their full output, as this computer printed it.

The prompt file 07 belongs to the next commit, so it stays out of this one:

```text
git add -A
git reset -q -- prompts/07_ce02-subagent-prompt.md
git commit -m "s04-context-passing: the prompt of a subagent with findings and sources, and two kept live runs"
git tag s04-context-passing
```

Do not push.

## Step B5: report

Tell me, in a few lines: the last line of the test run, the output of `git log --oneline -3` and of `git tag`, the lines of the two kept runs that start with `Result:` and with `Check:`, and anything that did not go as this prompt says.

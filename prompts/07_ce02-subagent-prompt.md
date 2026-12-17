# Prompt 07: the coding exercise CE02, "Write the subagent's prompt"

This prompt builds the second coding exercise of the course. A student solves it in the browser, in a Udemy coding exercise, after the lecture on the prompt of a subagent. It starts from the tag `s04-context-passing`. It sets no tag.

A Udemy coding exercise for Python has three files: the file that the student gets (`exercise.py`), the solution, and an evaluation file with unit tests of the `unittest` framework. The evaluation file imports from `exercise`. Only the standard library is used, and nothing is read from a file or from the network.

## Rules

1. Work only in this folder, the root of the repository. Create exactly the files of this prompt. Change no other file, except the README rows of step 4.
2. Copy the blocks "exact content" as they are. These files were tested before this prompt was written, on Python 3.10.
3. Standard library only. The three Python files of the exercise must run on Python 3.10.
4. Keep every line of Python at 79 characters or less.
5. The Python command is `python`. When a command fails, stop and tell me the error.
6. Do not push.

## Step 1: check the starting point

Run `git status`, `git tag` (it lists `s00-start`, `s03-loop`, `s03-sdk-agent`, `s04-coordinator` and `s04-context-passing`) and `python -m pytest -q` (`67 passed`). The only change that `git status` shows is the prompt file `prompts/07_ce02-subagent-prompt.md`. It is mine: leave it as it is, and commit it with your work.

## Step 2: the files of the exercise

Create the folder `exercises/ce02_write_the_subagent_prompt/` with four files.

### `exercises/ce02_write_the_subagent_prompt/exercise.py` (exact content)

```python
"""Coding exercise: write the subagent's prompt.

Complete the function build_subagent_prompt at the end of this file.
No model is called here: the tests read the prompt that you build.
"""

import json

OBJECTIVE = (
    "Recommend one supplier of USB-C docking stations for a first "
    "order of 100 units, and say why."
)
FINDINGS_HEAD = "FINDINGS (JSON):"
FINDINGS = [
    {
        "id": "F1",
        "claim": "Alder needs an order of 200 units or more.",
        "excerpt": "Minimum order: 200 units.",
        "document": "alder_offer.md",
        "section": "2. Prices",
        "date": "2026-10-02",
    },
    {
        "id": "F2",
        "claim": "Lotus Port needs an order of 500 units or more.",
        "excerpt": "| LP-D10 | 10 | 33.50 USD | 500 units |",
        "document": "lotus_port_price_list.md",
        "section": "1. Docking stations",
        "date": "2026-09-15",
    },
    {
        "id": "F3",
        "claim": "Harbor Dock has no minimum order.",
        "excerpt": "No minimum order.",
        "document": "harbor_dock_terms.md",
        "section": "1. Products and prices",
        "date": "2026-11-10",
    },
]


def build_subagent_prompt(objective, findings):
    """Return the prompt for the subagent that writes the report.

    The subagent starts with an empty context. It does not see the
    conversation of the coordinator. It sees only this prompt.

    findings is a list of dictionaries. Each one has the keys "id",
    "claim", "excerpt", "document", "section" and "date".

    Return one string with three parts, each on a new line:
    the objective, the line FINDINGS_HEAD, and the findings as JSON.
    """
    # TODO 1: start the prompt with the objective.
    # TODO 2: add the line FINDINGS_HEAD.
    # TODO 3: add EVERY finding, as one JSON list (json.dumps).
    #         Keep the content apart from the source. Each finding
    #         becomes a dictionary with the keys "id", "claim",
    #         "excerpt" and "source". The value of "source" is a
    #         dictionary with "document", "section" and "date".
    return "Write the report from what we found about the suppliers."
```

### `exercises/ce02_write_the_subagent_prompt/solution.py` (exact content)

```python
"""Coding exercise: write the subagent's prompt. The solution.

The prompt is the only thing that reaches a subagent. So it holds
the objective and every finding, each with its source.
"""

import json

OBJECTIVE = (
    "Recommend one supplier of USB-C docking stations for a first "
    "order of 100 units, and say why."
)
FINDINGS_HEAD = "FINDINGS (JSON):"
FINDINGS = [
    {
        "id": "F1",
        "claim": "Alder needs an order of 200 units or more.",
        "excerpt": "Minimum order: 200 units.",
        "document": "alder_offer.md",
        "section": "2. Prices",
        "date": "2026-10-02",
    },
    {
        "id": "F2",
        "claim": "Lotus Port needs an order of 500 units or more.",
        "excerpt": "| LP-D10 | 10 | 33.50 USD | 500 units |",
        "document": "lotus_port_price_list.md",
        "section": "1. Docking stations",
        "date": "2026-09-15",
    },
    {
        "id": "F3",
        "claim": "Harbor Dock has no minimum order.",
        "excerpt": "No minimum order.",
        "document": "harbor_dock_terms.md",
        "section": "1. Products and prices",
        "date": "2026-11-10",
    },
]


def build_subagent_prompt(objective, findings):
    """Return the prompt for the subagent that writes the report.

    The subagent starts with an empty context. It does not see the
    conversation of the coordinator. It sees only this prompt.

    findings is a list of dictionaries. Each one has the keys "id",
    "claim", "excerpt", "document", "section" and "date".

    Return one string with three parts, each on a new line:
    the objective, the line FINDINGS_HEAD, and the findings as JSON.
    """
    items = []
    for finding in findings:
        items.append(
            {
                "id": finding["id"],
                "claim": finding["claim"],
                "excerpt": finding["excerpt"],
                "source": {
                    "document": finding["document"],
                    "section": finding["section"],
                    "date": finding["date"],
                },
            }
        )
    block = json.dumps(items, indent=2)
    return objective + "\n" + FINDINGS_HEAD + "\n" + block
```

### `exercises/ce02_write_the_subagent_prompt/evaluate.py` (exact content)

```python
import copy
import json
from unittest import TestCase

from exercise import FINDINGS, FINDINGS_HEAD, OBJECTIVE, build_subagent_prompt

OTHER_OBJECTIVE = "Compare the warranty of the suppliers."
CONTENT_KEYS = ["claim", "excerpt", "id", "source"]
SOURCE_KEYS = ["date", "document", "section"]


def many_findings(count):
    """A longer list of findings, each from its own document."""
    return [
        {
            "id": "N" + str(number),
            "claim": "Claim number " + str(number) + ".",
            "excerpt": "Excerpt number " + str(number) + ".",
            "document": "document_" + str(number) + ".md",
            "section": str(number) + ". Section",
            "date": "2026-11-" + str(10 + number),
        }
        for number in range(1, count + 1)
    ]


class Evaluate(TestCase):
    def build(self, objective=OBJECTIVE, findings=None):
        if findings is None:
            findings = FINDINGS
        prompt = build_subagent_prompt(objective, copy.deepcopy(findings))
        self.assertIsInstance(
            prompt, str, "Return the prompt as one string."
        )
        return prompt

    def items(self, objective=OBJECTIVE, findings=None):
        prompt = self.build(objective, findings)
        self.assertIn(
            FINDINGS_HEAD,
            prompt,
            "Put the line FINDINGS_HEAD before the findings.",
        )
        block = prompt.split(FINDINGS_HEAD, 1)[1]
        try:
            items = json.loads(block)
        except ValueError:
            self.fail(
                "After the line FINDINGS_HEAD, the prompt must hold "
                "the findings as valid JSON and nothing else. "
                "Use json.dumps."
            )
        self.assertIsInstance(
            items, list, "The findings must be one JSON list."
        )
        return items

    def test_the_prompt_starts_with_the_objective(self):
        prompt = self.build()
        self.assertTrue(
            prompt.startswith(OBJECTIVE),
            "The subagent needs its task. Start the prompt with the "
            "objective.",
        )

    def test_the_objective_is_the_one_that_was_passed_in(self):
        prompt = self.build(objective=OTHER_OBJECTIVE)
        self.assertTrue(
            prompt.startswith(OTHER_OBJECTIVE),
            "Use the parameter objective, not the constant OBJECTIVE.",
        )

    def test_the_findings_come_after_the_head_as_json(self):
        self.items()

    def test_every_finding_is_in_the_prompt(self):
        ids = [item.get("id") for item in self.items()]
        self.assertEqual(
            ids,
            ["F1", "F2", "F3"],
            "The prompt must hold every finding, in the same order. "
            "A subagent does not see what the coordinator found: a "
            "finding that is not in the prompt does not exist for it.",
        )

    def test_a_long_list_of_findings_is_passed_in_full(self):
        findings = many_findings(12)
        ids = [item.get("id") for item in self.items(findings=findings)]
        self.assertEqual(
            ids,
            [finding["id"] for finding in findings],
            "Pass the complete findings, also when the list is long. "
            "Do not cut the list, and use the parameter findings.",
        )

    def test_the_claim_and_the_excerpt_are_unchanged(self):
        for item, finding in zip(self.items(), FINDINGS):
            self.assertEqual(
                item.get("claim"),
                finding["claim"],
                "Pass each claim as it is. Do not shorten it, and do "
                "not write its source into it.",
            )
            self.assertEqual(
                item.get("excerpt"),
                finding["excerpt"],
                "Pass each excerpt as it is.",
            )

    def test_each_finding_keeps_its_source(self):
        for item, finding in zip(self.items(), FINDINGS):
            self.assertEqual(
                item.get("source"),
                {
                    "document": finding["document"],
                    "section": finding["section"],
                    "date": finding["date"],
                },
                "Each finding needs its source: a dictionary "
                '"source" with "document", "section" and "date". '
                "Without it the report cannot say where a fact is from.",
            )

    def test_content_and_source_are_kept_apart(self):
        for item in self.items():
            self.assertEqual(
                sorted(item),
                CONTENT_KEYS,
                "A finding in the prompt has exactly four keys: "
                '"id", "claim", "excerpt" and "source". The document, '
                'the section and the date belong inside "source".',
            )
            self.assertEqual(
                sorted(item["source"]),
                SOURCE_KEYS,
                'The dictionary "source" has exactly three keys: '
                '"document", "section" and "date".',
            )

    def test_no_findings_gives_an_empty_list(self):
        self.assertEqual(
            self.items(findings=[]),
            [],
            "With no findings, the prompt still has the head and an "
            "empty JSON list. Then the subagent can see that nothing "
            "was found.",
        )

    def test_the_findings_of_the_caller_are_not_changed(self):
        findings = copy.deepcopy(FINDINGS)
        build_subagent_prompt(OBJECTIVE, findings)
        self.assertEqual(
            findings,
            FINDINGS,
            "Build new dictionaries for the prompt. Do not change the "
            "findings that the function gets.",
        )
```

### `exercises/ce02_write_the_subagent_prompt/README.md` (exact content)

````markdown
# CE02: Write the subagent's prompt

A coding exercise of the course, for the Udemy coding exercise tool. It follows the lecture "In Practice: The Subagent Prompt with Findings and Sources". Language: Python 3.10. Standard library only. No model is called, and no API key is needed.

| File | What it is in Udemy |
| --- | --- |
| `exercise.py` | The file that the student gets |
| `solution.py` | The solution file. In Udemy it has the name `exercise.py` too |
| `evaluate.py` | The evaluation file: ten unit tests, each with a message for the student |

## The texts for Udemy

**Title:** Write the subagent's prompt

**Learning objective:** Pass the complete findings to a subagent in its prompt, with the content of each finding kept apart from its source.

**Instructions:**

The research coordinator of the EShopClaude shop has three findings about suppliers. Now it starts a subagent that writes the report. A subagent starts with an empty context: it does not see the conversation of the coordinator. It sees only the prompt of the call. So the prompt must hold everything that the subagent needs.

Complete the function `build_subagent_prompt(objective, findings)`.

- `objective` is one string: the task of the subagent.
- `findings` is a list of dictionaries. Each one has the keys `id`, `claim`, `excerpt`, `document`, `section` and `date`.

The function returns one string with three parts, each on a new line:

1. The objective.
2. The line `FINDINGS (JSON):`. It is given as the constant `FINDINGS_HEAD`.
3. Every finding, as one JSON list. Nothing comes after the list.

In the JSON list, keep the content of a finding apart from its source. Each finding becomes a dictionary with four keys: `id`, `claim`, `excerpt` and `source`. The value of `source` is a dictionary with the keys `document`, `section` and `date`.

Do not change the findings that the function gets: build new dictionaries.

**Hints:**

1. `json.dumps(items, indent=2)` turns a list of dictionaries into text.
2. Use the parameters `objective` and `findings`. The constants `OBJECTIVE` and `FINDINGS` are only examples: the tests call your function with other values too.
3. Pass every finding, also when the list is long. A finding that is not in the prompt does not exist for the subagent.
4. `json.dumps(findings)` alone is not enough: it puts the document, the section and the date beside the claim. Build the dictionary `source` for each finding.

**Solution explanation:**

The prompt string is the only thing that passes from the coordinator to a subagent. So the solution writes the objective and the complete findings into it. A pointer such as "use what we found" gives the subagent nothing.

Each finding keeps its content, the claim and the excerpt, apart from its metadata, the document, the section and the date. The report writer can then name the source of every fact, and a reader can check it. When the source is mixed into the text of a claim, or left out, the attribution is lost at this handover, and no later step can bring it back.

## Check it here

```text
python -m pytest tests/exercises/test_ce02.py -q
```

The test runs the evaluation file against the solution, which must pass. It runs it against the file of the student, which must fail, and against three wrong solutions, which must fail too: findings without a source, findings with the source beside the claim, and a list that is cut after three findings.
````

## Step 3: prove the exercise with the test command

### `tests/exercises/test_ce02.py` (exact content)

```python
"""Prove the coding exercise CE02 with the test command of the repository.

The evaluation file runs against the solution, which must pass. It
runs against the file of the student and against three wrong
solutions, which must fail.
"""

import importlib.util
import sys
import unittest
from pathlib import Path

FOLDER = (
    Path(__file__).resolve().parents[2]
    / "exercises"
    / "ce02_write_the_subagent_prompt"
)
EVALUATE_MODULE = "ce02_evaluate"
TODO = "    # TODO 1:"
HEAD = '    head = objective + "\\n" + FINDINGS_HEAD + "\\n"\n'
SOURCE = (
    '"source": {"document": f["document"], '
    '"section": f["section"], "date": f["date"]}'
)
CONTENT = '"id": f["id"], "claim": f["claim"], "excerpt": f["excerpt"]'
WRONG_SOLUTIONS = {
    "without_a_source": (
        HEAD
        + "    items = [{" + CONTENT + "} for f in findings]\n"
        + "    return head + json.dumps(items)\n"
    ),
    "source_beside_the_claim": (
        HEAD + "    return head + json.dumps(findings)\n"
    ),
    "cut_after_three": (
        HEAD
        + "    items = [\n"
        + "        {" + CONTENT + ", " + SOURCE + "}\n"
        + "        for f in findings[:3]\n"
        + "    ]\n"
        + "    return head + json.dumps(items)\n"
    ),
}


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def run_evaluation(path):
    """Run evaluate.py with the file at path loaded as exercise."""
    try:
        _load("exercise", path)
        evaluate = _load(EVALUATE_MODULE, FOLDER / "evaluate.py")
        suite = unittest.defaultTestLoader.loadTestsFromTestCase(
            evaluate.Evaluate
        )
        result = unittest.TestResult()
        suite.run(result)
        return result
    finally:
        sys.modules.pop("exercise", None)
        sys.modules.pop(EVALUATE_MODULE, None)


def test_ce02_evaluation_passes_on_the_solution():
    result = run_evaluation(FOLDER / "solution.py")
    assert result.wasSuccessful(), result.failures + result.errors
    assert result.testsRun == 10


def test_ce02_evaluation_fails_on_the_exercise_file():
    result = run_evaluation(FOLDER / "exercise.py")
    assert not result.wasSuccessful()
    assert not result.errors, "Every failure must carry its message."


def test_ce02_evaluation_fails_on_three_wrong_solutions(tmp_path):
    given = (FOLDER / "exercise.py").read_text(encoding="utf-8")
    start = given.split(TODO)[0]
    for name, body in WRONG_SOLUTIONS.items():
        path = tmp_path / f"{name}.py"
        path.write_text(start + body, encoding="utf-8")
        result = run_evaluation(path)
        assert not result.wasSuccessful(), name
        assert not result.errors, name
```

```text
python -m compileall -q src
python -m pytest -q
```

It must end with `70 passed`.

## Step 4: the README rows

In `prompts/README.md`, add this row at the end of the table:

```text
| `07_ce02-subagent-prompt.md` | none | The coding exercise CE02, Write the subagent's prompt: the file of the student, the solution and the evaluation file |
```

## Step 5: keep the output and commit

Create `test-runs/ce02.txt` with: the date and time, the output of `python --version`, and the two commands of step 3 with their exit codes and their full output, as this computer printed it.

```text
git add -A
git commit -m "CE02: the coding exercise Write the subagent's prompt, with its solution and its evaluation file"
```

Set no tag. Do not push.

## Step 6: report

Tell me, in a few lines: the last line of the test run, the output of `git log --oneline -4` and of `git status --short`, and anything that did not go as this prompt says.

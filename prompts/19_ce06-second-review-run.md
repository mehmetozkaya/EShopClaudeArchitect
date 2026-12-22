# Prompt 19: the coding exercise CE06, The second review run

This prompt adds the coding exercise CE06 of the course. It follows the lecture on the headless review job, and it starts from the tag `s09-ci-review`. It has the form of the exercises CE01 to CE05: one file for the student, the solution, an evaluation file with `unittest`, a README with the texts for Udemy, and one test of the repository.

In the exercise the student completes one function: the prompt of a review that runs again after new commits. It holds the earlier findings, in their order, and the instruction to report only new or still-open issues.

## Rules

1. Work only in this folder, the root of the repository. Change no file in `prompts/`, but the one row of step 4. Change no file of an earlier checkpoint, except the files that this prompt names.
2. Create exactly the files of this prompt. **Copy every block "exact content" as it is.** These files were tested before this prompt was written, on Python 3.10 and 3.13.
3. The three files of the exercise use the standard library only: Udemy runs them on Python 3.10, with no package.
4. The Python command is `python`. When a command fails, stop and tell me the error.
5. Do not push, and set no tag: an exercise has no checkpoint.

## Step 1: check the starting point

Run `git status`, `git tag` (the last tag is `s09-ci-review`) and `python -m pytest -q` (`706 passed`). The only changes that `git status` shows are in `prompts/`: the two prompt files `19_ce06-second-review-run.md` and `20_lab2-team-setup.md`. They are mine.

## Step 2: the exercise

Create the folder `exercises/ce06_the_second_review_run/` with these four files.

### `exercises/ce06_the_second_review_run/exercise.py` (exact content)

```python
"""Coding exercise: the second review run.

A pipeline job asks Claude Code to review a pull request. After new
commits the job runs again. Without the findings of the last run in
its prompt, the review reports them all again, and the developers
start to ignore it. Complete the function review_prompt at the end of
this file. No model is called: the tests call your function.
"""

FIRST_PROMPT = (
    "Review this pull request. Report each problem that the change "
    "brings in as one finding, with its file, its line and the issue."
)
SECOND_INTRO = (
    "Review this pull request again: it has new commits. The last "
    "review reported these findings:"
)
SECOND_RULES = (
    "Report only a problem that is in the code now: a finding of the "
    "list that is still there gets the status still open, and a "
    "problem that is not in the list gets the status new. Do not "
    "report a finding that the new commits fixed."
)


def finding_line(number, finding):
    """One earlier finding as one line, for example:

    1. services/ordering/tools/refund_tool.py, line 13: No check.
    """
    return (
        str(number) + ". " + finding["file"] + ", line "
        + str(finding["line"]) + ": " + finding["issue"]
    )


def review_prompt(earlier):
    """The prompt of one run of the review.

    earlier is the list of the findings of the last run, in their
    order. Each finding is a dict with the keys "file", "line" and
    "issue". The list is empty for the first run.
    """
    # TODO 1: no earlier findings: return FIRST_PROMPT.
    # TODO 2: one line for each earlier finding, made by
    #         finding_line(number, finding), numbered from 1, in the
    #         order of the list.
    # TODO 3: return SECOND_INTRO, the lines, and SECOND_RULES, with an
    #         empty line between the three parts.
    return FIRST_PROMPT
```

### `exercises/ce06_the_second_review_run/solution.py` (exact content)

```python
"""Coding exercise: the second review run.

A pipeline job asks Claude Code to review a pull request. After new
commits the job runs again. Without the findings of the last run in
its prompt, the review reports them all again, and the developers
start to ignore it. Complete the function review_prompt at the end of
this file. No model is called: the tests call your function.
"""

FIRST_PROMPT = (
    "Review this pull request. Report each problem that the change "
    "brings in as one finding, with its file, its line and the issue."
)
SECOND_INTRO = (
    "Review this pull request again: it has new commits. The last "
    "review reported these findings:"
)
SECOND_RULES = (
    "Report only a problem that is in the code now: a finding of the "
    "list that is still there gets the status still open, and a "
    "problem that is not in the list gets the status new. Do not "
    "report a finding that the new commits fixed."
)


def finding_line(number, finding):
    """One earlier finding as one line, for example:

    1. services/ordering/tools/refund_tool.py, line 13: No check.
    """
    return (
        str(number) + ". " + finding["file"] + ", line "
        + str(finding["line"]) + ": " + finding["issue"]
    )


def review_prompt(earlier):
    """The prompt of one run of the review.

    earlier is the list of the findings of the last run, in their
    order. Each finding is a dict with the keys "file", "line" and
    "issue". The list is empty for the first run.
    """
    if not earlier:
        return FIRST_PROMPT
    lines = [
        finding_line(number, finding)
        for number, finding in enumerate(earlier, start=1)
    ]
    return SECOND_INTRO + "\n\n" + "\n".join(lines) + "\n\n" + SECOND_RULES
```

### `exercises/ce06_the_second_review_run/evaluate.py` (exact content)

```python
from unittest import TestCase

from exercise import (
    FIRST_PROMPT,
    SECOND_INTRO,
    SECOND_RULES,
    finding_line,
    review_prompt,
)

REFUND = "services/ordering/tools/refund_tool.py"
FINDINGS = [
    {"file": REFUND, "line": 13, "issue": "The refund is not checked."},
    {"file": REFUND, "line": 12, "issue": "The error has no category."},
    {"file": "services/catalog/search.py", "line": 7, "issue": "No limit."},
]


def lines_of(findings):
    return [finding_line(n, f) for n, f in enumerate(findings, start=1)]


class Evaluate(TestCase):
    def prompt(self, earlier):
        try:
            text = review_prompt(earlier)
        except Exception as error:
            self.fail(
                "Your function raised " + type(error).__name__ + ": "
                + str(error) + ". It gets a list of dicts with the keys "
                "file, line and issue, and an empty list for the first "
                "run."
            )
        self.assertIsInstance(
            text, str, "review_prompt returns the prompt, as one text."
        )
        return text

    def test_the_first_run_gets_the_first_prompt(self):
        self.assertEqual(
            self.prompt([]),
            FIRST_PROMPT,
            "The first run has no earlier findings: return "
            "FIRST_PROMPT as it is.",
        )

    def test_every_earlier_finding_is_in_the_prompt(self):
        text = self.prompt(FINDINGS)
        for line in lines_of(FINDINGS):
            self.assertIn(
                line,
                text,
                "Every earlier finding must be in the prompt, with its "
                "file, its line and its issue, made by finding_line. "
                "Missing: " + line,
            )

    def test_the_findings_keep_their_numbers_and_their_order(self):
        text = self.prompt(FINDINGS)
        places = [text.find(line) for line in lines_of(FINDINGS)]
        self.assertEqual(
            places,
            sorted(places),
            "Number the findings from 1, in the order of the list, so "
            "that the prompt and the last review agree.",
        )

    def test_the_rules_say_what_to_report(self):
        text = self.prompt(FINDINGS)
        self.assertIn(
            SECOND_RULES,
            text,
            "The earlier findings alone are not enough: the prompt must "
            "say to report only what is still open or new, and not a "
            "finding that the new commits fixed. Add SECOND_RULES.",
        )

    def test_the_prompt_starts_with_the_intro(self):
        text = self.prompt(FINDINGS)
        self.assertTrue(
            text.startswith(SECOND_INTRO),
            "A second run starts with SECOND_INTRO: it tells Claude "
            "that the pull request has new commits.",
        )

    def test_the_parts_are_in_order_with_empty_lines(self):
        expected = (
            SECOND_INTRO + "\n\n" + "\n".join(lines_of(FINDINGS))
            + "\n\n" + SECOND_RULES
        )
        self.assertEqual(
            self.prompt(FINDINGS),
            expected,
            "Return SECOND_INTRO, the lines of the findings, and "
            "SECOND_RULES, with an empty line between the three parts.",
        )

    def test_one_finding_is_enough_for_a_second_prompt(self):
        text = self.prompt(FINDINGS[:1])
        self.assertNotEqual(
            text,
            FIRST_PROMPT,
            "One earlier finding is enough: the run gets the second "
            "prompt, with that finding.",
        )
        self.assertIn(finding_line(1, FINDINGS[0]), text)
```

### `exercises/ce06_the_second_review_run/README.md` (exact content)

```markdown
# CE06: The second review run

A coding exercise of the course, for the Udemy coding exercise tool. It follows the lecture "In Practice: A Headless Review Job with a Schema and Limits". Language: Python 3.10. Standard library only. No model is called, and no API key is needed.

| File | What it is in Udemy |
| --- | --- |
| `exercise.py` | The file that the student gets |
| `solution.py` | The solution file. In Udemy it has the name `exercise.py` too |
| `evaluate.py` | The evaluation file: seven unit tests, each with a message for the student |

## The texts for Udemy

**Title:** The second review run

**Learning objective:** Build the prompt of a review that runs again after new commits, so that it holds the earlier findings and reports only new or still-open issues.

**Instructions:**

A pipeline job asks Claude Code to review every pull request, and it posts the findings as comments. When the developers push new commits, the job runs again. A run that knows nothing of the last run reports every problem again, also the ones that are already fixed, and the developers start to ignore the review.

The fix is in the context of the second run: its prompt holds the findings of the last run, and it says what to report: only a problem that is still in the code, or a new one.

Complete the function `review_prompt(earlier)`.

- `earlier` is the list of the findings of the last run, in their order. Each finding is a dict with the keys `"file"`, `"line"` and `"issue"`. For the first run the list is empty.
- The texts `FIRST_PROMPT`, `SECOND_INTRO` and `SECOND_RULES` and the function `finding_line(number, finding)` are given.

The rules of the function:

1. No earlier findings: return `FIRST_PROMPT`.
2. Otherwise make one line for each finding with `finding_line(number, finding)`, numbered from 1, in the order of the list.
3. Return `SECOND_INTRO`, the lines, and `SECOND_RULES`, with an empty line between the three parts.

How this exercise differs from the code of the lecture: the job of the lecture reads the findings of the last review back from the pull request, and each line also names the severity. Here the list is given, and a line has the file, the line and the issue only.

**Hints:**

1. `if not earlier:` is true for an empty list.
2. `enumerate(earlier, start=1)` gives each finding with its number.
3. `"\n".join(lines)` puts the lines one under the other. Two line ends make an empty line.
4. Keep every finding: a finding that you leave out is reported again as new.
5. Do not forget `SECOND_RULES`. The findings alone do not tell Claude what to report.

**Solution explanation:**

The solution returns `FIRST_PROMPT` when the list is empty. Otherwise it makes one line for each earlier finding, with its number, its file, its line and its issue, and it puts them between `SECOND_INTRO` and `SECOND_RULES`.

Each part has a job. The lines tell Claude what the last run reported, so it can see which findings are still in the code. The rules tell it what to do with them: report a finding again only when it is still open, report a new problem as new, and leave out what the new commits fixed. This is how a review that runs after every commit avoids duplicate comments.
```

## Step 3: the test of the repository

### `tests/exercises/test_ce06.py` (exact content)

```python
"""Prove the coding exercise CE06 with the test command of the repository.

The evaluation file runs against the solution, which must pass. It
runs against the file of the student and against seven wrong
solutions, which must fail.
"""

import importlib.util
import sys
import unittest
from pathlib import Path

FOLDER = (
    Path(__file__).resolve().parents[2]
    / "exercises"
    / "ce06_the_second_review_run"
)
EVALUATE_MODULE = "ce06_evaluate"
TODO = "    # TODO 1:"
LINES = (
    "    lines = [\n"
    "        finding_line(number, finding)\n"
    "        for number, finding in enumerate(earlier, start=1)\n"
    "    ]\n"
)
FIRST = "    if not earlier:\n        return FIRST_PROMPT\n"
WRONG_SOLUTIONS = {
    "only_the_count": (
        FIRST
        + "    count = str(len(earlier)) + ' findings'\n"
        + "    return SECOND_INTRO + '\\n\\n' + count + '\\n\\n'"
        + " + SECOND_RULES\n"
    ),
    "only_the_last_finding": (
        FIRST
        + "    last = finding_line(1, earlier[-1])\n"
        + "    return SECOND_INTRO + '\\n\\n' + last + '\\n\\n'"
        + " + SECOND_RULES\n"
    ),
    "no_rules": (
        FIRST
        + LINES
        + "    return SECOND_INTRO + '\\n\\n' + '\\n'.join(lines)\n"
    ),
    "the_issues_only": (
        FIRST
        + "    lines = [finding['issue'] for finding in earlier]\n"
        + "    return SECOND_INTRO + '\\n\\n' + '\\n'.join(lines)"
        + " + '\\n\\n' + SECOND_RULES\n"
    ),
    "always_the_second_prompt": (
        LINES
        + "    return SECOND_INTRO + '\\n\\n' + '\\n'.join(lines)"
        + " + '\\n\\n' + SECOND_RULES\n"
    ),
    "the_last_finding_first": (
        FIRST
        + "    lines = [\n"
        + "        finding_line(number, finding)\n"
        + "        for number, finding in enumerate(earlier, start=1)\n"
        + "    ][::-1]\n"
        + "    return SECOND_INTRO + '\\n\\n' + '\\n'.join(lines)"
        + " + '\\n\\n' + SECOND_RULES\n"
    ),
    "the_findings_after_the_first_prompt": (
        FIRST
        + LINES
        + "    return FIRST_PROMPT + '\\n\\n' + '\\n'.join(lines)\n"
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


def test_ce06_evaluation_passes_on_the_solution():
    result = run_evaluation(FOLDER / "solution.py")
    assert result.wasSuccessful(), result.failures + result.errors
    assert result.testsRun == 7


def test_ce06_evaluation_fails_on_the_exercise_file():
    result = run_evaluation(FOLDER / "exercise.py")
    assert not result.wasSuccessful()
    assert len(result.failures) == 5
    assert not result.errors, "Every failure must carry its message."


def test_ce06_evaluation_fails_on_seven_wrong_solutions(tmp_path):
    given = (FOLDER / "exercise.py").read_text(encoding="utf-8")
    start = given.split(TODO)[0]
    assert len(WRONG_SOLUTIONS) == 7
    for name, body in WRONG_SOLUTIONS.items():
        path = tmp_path / f"{name}.py"
        path.write_text(start + body, encoding="utf-8")
        result = run_evaluation(path)
        assert not result.wasSuccessful(), name
        assert not result.errors, name


def test_ce06_solution_is_the_exercise_with_the_todos_done():
    given = (FOLDER / "exercise.py").read_text(encoding="utf-8")
    solution = (FOLDER / "solution.py").read_text(encoding="utf-8")
    assert solution.startswith(given.split(TODO)[0])
    assert "TODO" not in solution
```

```text
python -m compileall -q src
python -m pytest -q
```

The second command must end with `710 passed`. **If a test fails, do not weaken it and do not change a block "exact content".** Stop, and tell me the name of the test and its error.

## Step 4: the README files

1. In `prompts/README.md`, add one row to the table, right after the row of `18_s09-ci-review.md`:

```text
| `19_ce06-second-review-run.md` | none | The coding exercise CE06, The second review run: the file of the student, the solution and the evaluation file |
```

## Step 5: keep the output and commit

Create `test-runs/ce06.txt` with: the date and time, the output of `python --version`, and the command `python -m pytest tests/exercises/test_ce06.py -q` with its exit code and its full output.

The prompt file 20 belongs to the next commit:

```text
git add -A
git reset -q -- prompts/20_lab2-team-setup.md
git commit -m "CE06: the coding exercise The second review run, with its solution and its evaluation file"
```

Set no tag. Do not push.

## Step 6: report

Tell me, in a few lines: the last line of the test run, the output of `git log --oneline -2`, and anything that did not go as this prompt says.

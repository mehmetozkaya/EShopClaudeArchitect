# Prompt 25: the coding exercise CE07, Which category do we switch off?

This prompt adds the coding exercise CE07 of the course. It follows the lecture on the two review prompts, and it starts from the tag `s10-review-prompt`. It has the form of the exercises on `main`: one file for the student with one TODO, the solution, an evaluation file with `unittest`, a README with the texts for Udemy, and one test of the repository.

In the exercise the student completes one function. It gets labeled findings of a review job, and it returns the categories that are wrong more often than they are right. The student decides which findings count.

## Rules

1. Work only in this folder, the root of the repository, on the branch `main`. Change no file in `prompts/`, but the one row of step 4. Change no file of an earlier checkpoint, except the files that this prompt names.
2. Create exactly the files of this prompt. **Copy every block "exact content" as it is.** These files were tested before this prompt was written, on Python 3.10, 3.11, 3.13 and 3.14.
3. The three files of the exercise use the standard library only: Udemy runs them on Python 3.10, with no package.
4. The Python command is `python`. When a command fails, stop and tell me the error. If `pytest` ends with a `PermissionError` of the Windows temp folder after the tests passed, run the same command again with `--basetemp` and a scratch folder outside the repository, and tell me.
5. If a test fails, do not weaken it and do not change a block. Stop, and tell me the name of the test and its error.
6. Do not push, and set no tag: an exercise has no checkpoint.

## Step 1: check the starting point

Run `git status --short`, `git describe --tags` (`s10-review-prompt`) and `python -m pytest -q` (`844 passed`). The only new file is my prompt file `prompts/25_ce07-which-category.md`.

## Step 2: the exercise

Create the folder `exercises/ce07_which_category_do_we_switch_off/` with these four files.

### `exercises/ce07_which_category_do_we_switch_off/exercise.py` (exact content)

```python
"""Coding exercise: which category do we switch off?

A review job writes findings into every pull request of a shop. The
developers begin to ignore all of them, because some categories are
wrong most of the time. Find these categories, so that the team can
switch them off for a time and write a better prompt for them.
Complete the function categories_to_switch_off at the end of this
file. No model is called: the tests call your function.
"""

# With fewer decisions than this, a category says too little.
MIN_DECISIONS = 5


def count_labels(findings, category):
    """How many findings of one category have each label.

    For example: {"accepted": 2, "dismissed": 5, "open": 1}
    """
    counts = {"accepted": 0, "dismissed": 0, "open": 0}
    for finding in findings:
        if finding["category"] == category:
            counts[finding["label"]] += 1
    return counts


def categories_to_switch_off(findings):
    """The categories that are wrong more often than they are right.

    findings is a list of dicts with the keys "category" and "label".
    The label is one of three words:

    accepted: the developer agreed, and fixed the code.
    dismissed: the finding was a false positive.
    open: nobody has looked at the finding yet.

    Return a list with the names of the categories, in the order of
    the alphabet. It is empty when no category must go.
    """
    # TODO: decide for each category. Which findings count, and when is
    #       a category wrong more often than right?
    return []
```

### `exercises/ce07_which_category_do_we_switch_off/solution.py` (exact content)

```python
"""Coding exercise: which category do we switch off?

A review job writes findings into every pull request of a shop. The
developers begin to ignore all of them, because some categories are
wrong most of the time. Find these categories, so that the team can
switch them off for a time and write a better prompt for them.
Complete the function categories_to_switch_off at the end of this
file. No model is called: the tests call your function.
"""

# With fewer decisions than this, a category says too little.
MIN_DECISIONS = 5


def count_labels(findings, category):
    """How many findings of one category have each label.

    For example: {"accepted": 2, "dismissed": 5, "open": 1}
    """
    counts = {"accepted": 0, "dismissed": 0, "open": 0}
    for finding in findings:
        if finding["category"] == category:
            counts[finding["label"]] += 1
    return counts


def categories_to_switch_off(findings):
    """The categories that are wrong more often than they are right.

    findings is a list of dicts with the keys "category" and "label".
    The label is one of three words:

    accepted: the developer agreed, and fixed the code.
    dismissed: the finding was a false positive.
    open: nobody has looked at the finding yet.

    Return a list with the names of the categories, in the order of
    the alphabet. It is empty when no category must go.
    """
    names = sorted({finding["category"] for finding in findings})
    noisy = []
    for name in names:
        counts = count_labels(findings, name)
        decided = counts["accepted"] + counts["dismissed"]
        if decided < MIN_DECISIONS:
            continue
        if counts["dismissed"] / decided > 0.5:
            noisy.append(name)
    return noisy
```

### `exercises/ce07_which_category_do_we_switch_off/evaluate.py` (exact content)

```python
import copy
from unittest import TestCase

from exercise import categories_to_switch_off


def some(category, accepted=0, dismissed=0, not_seen=0):
    """Findings of one category, with their labels."""
    labels = (
        ["accepted"] * accepted
        + ["dismissed"] * dismissed
        + ["open"] * not_seen
    )
    return [{"category": category, "label": label} for label in labels]


class Evaluate(TestCase):
    longMessage = False  # a failed test shows only its message

    def decide(self, findings):
        try:
            names = categories_to_switch_off(copy.deepcopy(findings))
        except ZeroDivisionError:
            self.fail(
                "Your function divides by zero. A category can have "
                "open findings only, so nobody has decided about it "
                "yet. Check the number of decisions before you divide."
            )
        except Exception as error:
            self.fail(
                "Your function raised " + type(error).__name__ + ": "
                + str(error) + ". It gets a list of dicts with the keys "
                "category and label. The list can be empty."
            )
        self.assertIsInstance(
            names,
            list,
            "Return a list with the names of the categories, also when "
            "it is empty or has one name only.",
        )
        return names

    def test_a_category_that_is_mostly_wrong_is_switched_off(self):
        findings = some("comments", accepted=2, dismissed=8)
        findings += some("behavior", accepted=9, dismissed=1)
        self.assertEqual(
            self.decide(findings),
            ["comments"],
            "comments has 8 dismissed findings of 10, and behavior has "
            "1 of 10. Only comments is wrong more often than right: "
            'return ["comments"].',
        )

    def test_a_large_category_that_is_mostly_right_stays(self):
        findings = some("behavior", accepted=30, dismissed=9)
        findings += some("comments", accepted=1, dismissed=6)
        self.assertEqual(
            self.decide(findings),
            ["comments"],
            "behavior has more dismissed findings than comments, 9 and "
            "6. But 30 of its 39 findings are right. Compare the share "
            "inside each category, and not the number.",
        )

    def test_open_findings_do_not_make_a_category_look_better(self):
        findings = some("tests", accepted=2, dismissed=4, not_seen=10)
        self.assertEqual(
            self.decide(findings),
            ["tests"],
            "Nobody has looked at the 10 open findings of tests, so "
            "they are neither right nor wrong. Of the 6 decided "
            "findings, 4 are dismissed: tests must go.",
        )

    def test_open_findings_do_not_make_a_category_look_worse(self):
        findings = some("customer data", accepted=5, dismissed=1, not_seen=8)
        self.assertEqual(
            self.decide(findings),
            [],
            "An open finding is no false positive: nobody has looked at "
            "it yet. Of the 6 decided findings of customer data, 5 are "
            "right, so this category stays.",
        )

    def test_half_right_and_half_wrong_stays(self):
        findings = some("tests", accepted=4, dismissed=4)
        self.assertEqual(
            self.decide(findings),
            [],
            "4 findings are right and 4 are wrong. That is not more "
            "often wrong than right, so the category stays: use >, and "
            "not >=.",
        )

    def test_too_few_decisions_say_nothing(self):
        findings = some("customer data", dismissed=2, not_seen=6)
        self.assertEqual(
            self.decide(findings),
            [],
            "customer data has 2 decisions, and MIN_DECISIONS is 5. Two "
            "false positives are too few to judge a category, so it "
            "stays on. An open finding is no decision.",
        )

    def test_five_decisions_are_enough(self):
        findings = some("style", accepted=1, dismissed=4)
        self.assertEqual(
            self.decide(findings),
            ["style"],
            "style has exactly 5 decisions, and MIN_DECISIONS is 5. So "
            "it can be judged, and 4 of the 5 are dismissed.",
        )

    def test_two_noisy_categories_come_in_the_order_of_the_alphabet(self):
        findings = some("style", accepted=1, dismissed=11)
        findings += some("comments", accepted=2, dismissed=8)
        self.assertEqual(
            self.decide(findings),
            ["comments", "style"],
            "style and comments are both wrong more often than right. "
            "Return both names, each one time, in the order of the "
            'alphabet: ["comments", "style"].',
        )

    def test_without_a_decision_nothing_is_switched_off(self):
        for findings in ([], some("tests", not_seen=7)):
            self.assertEqual(
                self.decide(findings),
                [],
                "There is no finding, or nobody has decided about one "
                "yet. Then no category can be judged: return an empty "
                "list.",
            )
```

### `exercises/ce07_which_category_do_we_switch_off/README.md` (exact content)

````markdown
# CE07: Which category do we switch off?

A coding exercise of the course, for the Udemy coding exercise tool. It follows the lecture "In Practice: The Review Prompt Before and After". Language: Python 3.10. Standard library only. No model is called, and no API key is needed.

| File | What it is in Udemy |
| --- | --- |
| `exercise.py` | The file that the student gets |
| `solution.py` | The solution file. In Udemy it has the name `exercise.py` too |
| `evaluate.py` | The evaluation file: nine unit tests, each with a message for the student |

## The texts for Udemy

**Title:** Which category do we switch off?

**Learning objective:** Find the categories of an automated review that have too many false positives, from the decisions of the developers.

**Instructions:**

A review job writes findings into every pull request of the EShopClaude shop. Some categories are almost always right, and others are wrong most of the time. The noisy ones cost more than their own trust: the developers begin to ignore the good findings too. So the team switches a noisy category off for a time, and writes a better prompt for it.

The developers have given each finding a label:

- `accepted`: the developer agreed, and fixed the code.
- `dismissed`: the finding was a false positive.
- `open`: nobody has looked at the finding yet.

Complete the function `categories_to_switch_off(findings)`.

- `findings` is a list of dicts with the keys `"category"` and `"label"`.
- The function `count_labels(findings, category)` is given. It counts the three labels of one category.
- `MIN_DECISIONS` is given too. A category with fewer decisions than this number cannot be judged yet, so it stays on.

Return the names of the categories that are wrong more often than they are right, as a list, in the order of the alphabet. The list is empty when no category must go.

This text does not give you the formula: decide it yourself. Before you write code, answer two questions. Which category is the noisy one: the one with 9 dismissed findings of 39, or the one with 6 of 7? And what does an open finding say about the prompt?

How this exercise differs from the code of the lecture: the script of the lecture prints a table with every category, its share and its verdict. Here you return only the names of the noisy categories.

**Hints:**

1. `{finding["category"] for finding in findings}` is the set of the category names, each one time. `sorted(...)` puts them in the order of the alphabet.
2. A decision is an accepted or a dismissed finding. An open finding is no decision.
3. Check the number of decisions before you divide. A category can have open findings only.
4. "More often wrong than right" means more than half of the decisions. Exactly half is not more.

**Solution explanation:**

For each category, the solution counts the decisions: the accepted and the dismissed findings. With fewer than five decisions it goes on to the next category, because two false positives can be bad luck. Then it divides the dismissed findings by the decisions. A share above one half means that the category is wrong more often than right, so its name goes into the list.

The number of dismissed findings alone gives the wrong answer. A large category can have the most false positives and still be right most of the time. And an open finding belongs to neither side: if you count it, a noisy category looks better than it is.

To switch a category off is a step for a time, and it has a price: its few right findings are missing too. So the team writes explicit criteria for this category, tries the new prompt on labeled findings, and switches the category on again.

## Check your own answer here

Write your answer into `exercise.py` in this folder. Then run the evaluation file:

```text
cd exercises/ce07_which_category_do_we_switch_off
python -m unittest evaluate
```

You should see `Ran 9 tests` and `OK`. A test that fails shows one sentence or more that say what to change. To go back to the root of the repository: `cd ../..`.

The tests of the repository check something else: that our solution passes, and that the unsolved file fails. So `python -m pytest tests/exercises -q` fails after you have solved the exercise in this folder. That is no fault of your answer.

## What the tests of the repository prove

`tests/exercises/test_ce07.py` runs the evaluation file against the solution, which must pass. It runs it against the file of the student, which must fail, and against nine wrong solutions, which must fail too. Among them are the number of dismissed findings in the place of the share, open findings that count as right, open findings that count as wrong, and a division before the check of the decisions: each one gets the message that explains its fault. Two other right ways to write the function pass.
````

## Step 3: the test of the repository

### `tests/exercises/test_ce07.py` (exact content)

```python
"""Prove the coding exercise CE07 with the test command of the repository.

The evaluation file runs against the solution and against two other
right answers, which must pass. It runs against the file of the
student and against nine wrong solutions, which must fail.
"""

import importlib.util
import sys
import unittest
from pathlib import Path

import pytest

FOLDER = (
    Path(__file__).resolve().parents[2]
    / "exercises"
    / "ce07_which_category_do_we_switch_off"
)
EVALUATE_MODULE = "ce07_evaluate"
TODO = "    # TODO:"
NAMES = "    names = sorted({one['category'] for one in findings})\n"
START = (
    NAMES
    + "    noisy = []\n"
    + "    for name in names:\n"
    + "        counts = count_labels(findings, name)\n"
    + "        decided = counts['accepted'] + counts['dismissed']\n"
)
ENOUGH = "        if decided < MIN_DECISIONS:\n            continue\n"
ABOVE = (
    "        if counts['dismissed'] / decided > 0.5:\n"
    "            noisy.append(name)\n"
)
END = "    return noisy\n"
SOLUTION = START + ENOUGH + ABOVE + END
RIGHT_SOLUTIONS = {
    "more_dismissed_than_accepted": SOLUTION.replace(
        "counts['dismissed'] / decided > 0.5",
        "counts['dismissed'] > counts['accepted']",
    ),
    "one_expression": (
        "    counts = {\n"
        "        one['category']: count_labels(findings, one['category'])\n"
        "        for one in findings\n"
        "    }\n"
        "    return sorted(\n"
        "        name for name, one in counts.items()\n"
        "        if one['accepted'] + one['dismissed'] >= MIN_DECISIONS\n"
        "        and one['dismissed'] > one['accepted']\n"
        "    )\n"
    ),
}
WRONG_SOLUTIONS = {
    "the_most_dismissed": (
        NAMES
        + "    return [max(names, key=lambda name:"
        + " count_labels(findings, name)['dismissed'])] if names else []\n"
    ),
    "more_than_five_dismissed": SOLUTION.replace(
        "counts['dismissed'] / decided > 0.5",
        "counts['dismissed'] > MIN_DECISIONS",
    ),
    "open_counts_as_right": SOLUTION.replace(
        "counts['dismissed'] / decided > 0.5",
        "counts['dismissed'] / sum(counts.values()) > 0.5",
    ),
    "open_counts_as_wrong": SOLUTION.replace(
        "counts['dismissed'] / decided > 0.5",
        "1 - counts['accepted'] / sum(counts.values()) > 0.5",
    ),
    "half_is_enough": SOLUTION.replace("> 0.5", ">= 0.5"),
    "no_minimum": START + ABOVE + END,
    "the_minimum_is_not_enough": SOLUTION.replace(
        "decided < MIN", "decided <= MIN"
    ),
    "the_worst_first": SOLUTION.replace(
        "    return noisy\n", "    return sorted(noisy, reverse=True)\n"
    ),
    "the_share_of_all_findings": SOLUTION.replace(
        "counts['dismissed'] / decided > 0.5",
        "counts['dismissed'] / len(findings) > 0.5",
    ),
}
# The message that explains the fault of a wrong solution.
MESSAGES = {
    "the_most_dismissed": "Compare the share inside each category",
    "open_counts_as_right": "so they are neither right nor wrong",
    "open_counts_as_wrong": "An open finding is no false positive",
    "half_is_enough": "use >, and not >=",
    "no_minimum": "Check the number of decisions before you divide",
    "the_minimum_is_not_enough": "style has exactly 5 decisions",
    "the_worst_first": "in the order of the alphabet",
}
ONE_FAULT = (
    "open_counts_as_right",
    "open_counts_as_wrong",
    "half_is_enough",
    "the_minimum_is_not_enough",
    "the_worst_first",
)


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


def run_body(body, tmp_path):
    """Run the evaluation with a body in the place of the TODO."""
    given = (FOLDER / "exercise.py").read_text(encoding="utf-8")
    path = tmp_path / "exercise.py"
    path.write_text(given.split(TODO)[0] + body, encoding="utf-8")
    return run_evaluation(path)


def test_ce07_evaluation_passes_on_the_solution():
    result = run_evaluation(FOLDER / "solution.py")
    assert result.wasSuccessful(), result.failures + result.errors
    assert result.testsRun == 9


def test_ce07_evaluation_fails_on_the_exercise_file():
    result = run_evaluation(FOLDER / "exercise.py")
    assert not result.wasSuccessful()
    assert len(result.failures) == 5
    assert not result.errors, "Every failure must carry its message."


@pytest.mark.parametrize("name", sorted(RIGHT_SOLUTIONS))
def test_ce07_another_right_answer_passes(name, tmp_path):
    result = run_body(RIGHT_SOLUTIONS[name], tmp_path)
    assert result.wasSuccessful(), result.failures + result.errors


@pytest.mark.parametrize("name", sorted(WRONG_SOLUTIONS))
def test_ce07_a_wrong_solution_fails_with_its_message(name, tmp_path):
    result = run_body(WRONG_SOLUTIONS[name], tmp_path)
    assert result.failures and not result.errors
    shown = " ".join(text for _, text in result.failures)
    assert MESSAGES.get(name, "") in shown
    if name in ONE_FAULT:
        assert len(result.failures) == 1


def test_ce07_solution_is_the_exercise_with_the_todo_done():
    given = (FOLDER / "exercise.py").read_text(encoding="utf-8")
    solution = (FOLDER / "solution.py").read_text(encoding="utf-8")
    assert solution.startswith(given.split(TODO)[0])
    assert "TODO" not in solution
```

Run:

```text
python -m pytest tests/exercises/test_ce07.py -q
python -m pytest -q
```

The first command ends with `14 passed`, and the second one with `858 passed`.

## Step 4: the README files

1. In `prompts/README.md`, add one row at the end of the table, right after the row of `24_s10-review-prompt.md`:

```text
| `25_ce07-which-category.md` | none | The coding exercise CE07, Which category do we switch off?: the file of the student, the solution and the evaluation file |
```

2. In the root `README.md`, the number of the tests: write `858 passed` in the place of `844 passed`. It stands there one time.

## Step 5: keep the output, and commit

Two files change in the folder `test-runs/`.

1. Create `test-runs/ce07.txt` with: the date and time, the output of `python --version`, and the command `python -m pytest tests/exercises/test_ce07.py -q` with its full output and its exit code.
2. Write `test-runs/main.txt` new. The root `README.md` says that this file holds the output of the tests for `main`, and it still holds the older run with `765 passed`. Run the commands that stand in the file again, in the same order and as they stand there, and keep the same form: the date and time first, then each command with its full output and its exit code. Add one command, after the one for `mcp`: `python -c "import importlib.metadata as m; print(m.version('anthropic'))"`. The last line of the test run says `858 passed`.

Keep only the runs that passed, and write no path of this computer: write `"<scratch folder>"` after `--basetemp`.

```text
git add -A
git status --short
git commit -m "CE07: the coding exercise Which category do we switch off?, with its solution and its evaluation file"
```

Before the commit, `git status --short` lists the files of this prompt, `test-runs/ce07.txt`, `test-runs/main.txt`, the two README files and `prompts/25_ce07-which-category.md`. Set no tag. Do not push.

## Step 6: report

Tell me, in a few lines: the last line of both test runs, the output of `git log --oneline -3` and of `git status --short`, and anything that did not go as this prompt says.

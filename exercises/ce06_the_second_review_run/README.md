# CE06: The second review run

A coding exercise of the course, for the Udemy coding exercise tool. It follows the lecture "In Practice: A Headless Review Job with a Schema and Limits". Language: Python 3.10. Standard library only. No model is called, and no API key is needed.

| File | What it is in Udemy |
| --- | --- |
| `exercise.py` | The file that the student gets |
| `solution.py` | The solution file. In Udemy it has the name `exercise.py` too |
| `evaluate.py` | The evaluation file: seven unit tests, each with a message for the student |

## The texts for Udemy

**Title:** The second review run

**Learning objective:** Build the prompt of a review that runs again after new commits, so that it holds the earlier findings and one rule that says what to report.

**Instructions:**

A pipeline job asks Claude Code to review every pull request, and it posts the findings as comments. When the developers push new commits, the job runs again. A run that knows nothing of the last run reports every open problem a second time, as if it were new, and the developers start to ignore the review.

The fix is in the context of the second run: its prompt holds the findings of the last run, and one rule that says what to report. Then no old finding looks new, and no open problem is lost.

Complete the function `review_prompt(earlier)`.

- `earlier` is the list of the findings of the last run, in their order. Each finding is a dict with the keys `"file"`, `"line"` and `"issue"`. For the first run the list is empty.
- The texts `FIRST_PROMPT` and `SECOND_INTRO` and the function `finding_line(number, finding)` are given.
- Three rules are given too: `RULE_A`, `RULE_B` and `RULE_C`. Read them, and choose the one that the developers need.

What the function returns:

1. No earlier findings: `FIRST_PROMPT`.
2. Otherwise three parts, with an empty line between them: `SECOND_INTRO`, one line for each finding, and the rule that you chose. Make each line with `finding_line(number, finding)`, numbered from 1, in the order of the list.

How this exercise differs from the code of the lecture: the job of the lecture reads the findings of the last review back from the pull request, and each line also names the severity. Here the list is given, and a line has the file, the line and the issue only.

**Hints:**

1. `if not earlier:` is true for an empty list.
2. `enumerate(earlier, start=1)` gives each finding with its number.
3. `"\n".join(lines)` puts the lines one under the other. Two line ends make an empty line.
4. Keep every finding: a finding that you leave out is reported again as new.
5. Test each rule on two cases: a finding that is still in the code, and a small new problem that the last commit brought in. The right rule reports both.

**Solution explanation:**

The solution returns `FIRST_PROMPT` when the list is empty. Otherwise it makes one line for each earlier finding, with its number, its file, its line and its issue, and it puts them between `SECOND_INTRO` and `RULE_B`.

Each part has a job. The lines tell Claude what the last run reported, so it can see which findings are still in the code. The rule tells it what to do with them: a finding that is still there is reported as still open, a new problem as new, and what the new commits fixed is left out. With this status the job can post only the new findings as comments.

The other two rules sound careful, and each one loses problems. `RULE_A` stops the repetition, but a finding that is still in the code is never named again, and a small new problem is left out. `RULE_C` checks the old findings, and it never reports a problem that the new commits brought in.

The prompt asks, and it does not guarantee: the model decides which finding is new.

## Check your own answer here

Write your answer into `exercise.py` in this folder. Then run the evaluation file:

```text
cd exercises/ce06_the_second_review_run
python -m unittest evaluate
```

You should see `Ran 7 tests` and `OK`. A test that fails shows one sentence that says what to change. To go back to the root of the repository: `cd ../..`.

The tests of the repository check something else: that our solution passes, and that the unsolved file fails. So `python -m pytest tests/exercises -q` fails after you have solved the exercise in this folder. That is no fault of your answer.

## What the tests of the repository prove

`tests/exercises/test_ce06.py` runs the evaluation file against the solution, which must pass. It runs it against the file of the student, which must fail, and against ten wrong solutions, which must fail too. Among them are a prompt with `RULE_A`, a prompt with `RULE_C` and a prompt with all three rules: each one gets the message that explains its fault.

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

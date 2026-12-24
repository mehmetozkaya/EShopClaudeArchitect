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

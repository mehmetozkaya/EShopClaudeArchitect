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

## Check your own answer here

Write your answer into `exercise.py` in this folder. Then run the evaluation file:

```text
cd exercises/ce02_write_the_subagent_prompt
python -m unittest evaluate
```

You should see `Ran 10 tests` and `OK`. A test that fails shows one sentence that says what to change. To go back to the root of the repository: `cd ../..`.

The tests of the repository check something else: that our solution passes, and that the unsolved file fails. So `python -m pytest tests/exercises -q` fails after you have solved the exercise in this folder. That is no fault of your answer.

## What the tests of the repository prove

`tests/exercises/test_ce02.py` runs the evaluation file against the solution, which must pass. It runs it against the file of the student, which must fail, and against three wrong solutions, which must fail too: findings without a source, findings with the source beside the claim, and a list that is cut after three findings.

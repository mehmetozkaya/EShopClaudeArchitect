# Prompt 38: two sentences in the README of lab 4

This prompt changes two sentences in `labs/lab4/README.md`, in one commit on `main`. It sets no tag. It changes no code, no test and no kept run.

Both sentences are in the part "What the kept runs show, as they came", in the point "Our fixed format lost the empty search". They say what the kept runs show, but they give the wrong reason:

1. **Step 3.** The format has no place for an empty search. This is only half of the reason. Our own rule for the subagents in `src/eshopclaude/lab4_research_pipeline/agents.py` says: "An empty search is no failure."
2. **Step 5.** `web-searcher` did write "the page prints no price". The final report left these words out.

## Rules

1. Work only in this folder, the root of the repository, on the branch `main`. Change no file in `prompts/`, but the one row that this prompt names. Every tag stays where it is, and so do the kept runs in `live/`, `scripted/` and `labs/`.
2. **Copy every text as it is.** Each old text stands in its file one time. If it does not, do not guess: stop, and tell me. Change nothing around it. The new texts were tested before this prompt was written.
3. The Python command is `python`. When a command fails, stop and tell me the error.
4. **Every test command has `--basetemp "<scratch folder>"`.** Put a folder of your own in its place, outside the repository. The folder above it must exist, and pytest empties the folder itself. Run the whole suite as **one command in one pytest process**, and do not split it.
5. If a test fails, do not weaken it, and do not change a text. Stop, and tell me the name of the test and its error.
6. Never read, print or write an API key. Do not push, and set no tag.

## Step 1: check the starting point

Run `git branch --show-current` (`main`), `git status --short`, `git describe --tags` (`lab4-research`) and `python -m pytest -q --basetemp "<scratch folder>"` (`1703 passed`). The only new file is my prompt file `prompts/38_lab4-readme.md`.

## Step 2: the README of lab 4

1. In `labs/lab4/README.md`, in the place of this text, which stands there one time:

```text
and its report does not say so: the format has no field for it.
```

write:

```text
and its report does not say so: our own rule says that an empty search is no failure, and the format has no other list for it.
```

2. In `labs/lab4/README.md`, in the place of this text, which stands there one time:

```text
In step 5 it wrote none, and the reader does not learn that no web page printed a price.
```

write:

```text
In step 5 it wrote none. `web-searcher` had written "the page prints no price" into `basis`, and the final report leaves these words out. So the reader does not learn that no web page printed a price.
```

Both texts stand in the same line of the file. The rest of the line stays as it is.

## Step 3: the list of the prompts

In `prompts/README.md`, right after this text, which stands there one time:

```text
| `37_lab4-research.md` | `lab4-research` | Lab 4: a research pipeline in five written steps, with two subagents that report data, a gate for a claim without its source, a time limit for each source, a subagent that writes the report, the script of the live runs, five kept live runs and their tests |
```

add:

```text
| `38_lab4-readme.md` | none | On `main`: two sentences in the README of lab 4, on the reason for a lost empty search |
```

## Step 4: test

```text
python -m pytest tests/lab4_research_pipeline -q --basetemp "<scratch folder>"
python -m pytest -q --basetemp "<scratch folder>"
```

The first command ends with `189 passed`, and the second one with `1703 passed`.

## Step 5: keep the output, and commit

Write `test-runs/main.txt` new. The root `README.md` says that this file holds the output of the tests for `main`. Run the commands that stand in the file again, in the same order and as they stand there, and keep the same form: the date and time first, then each command with its full output and its exit code. The last test run ends with `1703 passed`. Write no path of this computer: write `"<scratch folder>"` after `--basetemp`.

```text
git add -A
git status --short
git commit -m "Lab 4: the README says why the empty search got lost: our own rule, and a report that left out the words of the subagent"
```

Before the commit, `git status --short` lists four files: `labs/lab4/README.md`, `prompts/38_lab4-readme.md`, `prompts/README.md` and `test-runs/main.txt`. Set no tag. Do not push.

## Step 6: report

Tell me, in a few lines: the last line of both test runs, the output of `git show --stat --oneline HEAD` and of `git status --short`, the last line of `git tag --sort=creatordate` (`lab4-research`), and anything that did not go as this prompt says.

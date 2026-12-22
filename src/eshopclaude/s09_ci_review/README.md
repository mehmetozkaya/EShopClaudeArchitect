# Section 9: a headless review job with a schema and limits

This example belongs to task statement 3.6 of the exam guide: Claude Code in a pipeline. The review job of the team runs Claude Code once for each push to a pull request, without the interactive mode. Claude Code returns the findings as data that follow a schema, and the job posts them as one review: a new finding on a line of the diff is an inline comment, and a finding that is still open is a line of the summary of the review. After new commits, the next run reads the findings of the last review back, and its prompt holds them and asks only for what is still open or new.

The model decides which finding is new, and plain code posts only the new ones as comments. So old comments stop coming back, but this is not a guarantee. When the model calls an old finding new, the job posts it on its line again. When a run leaves out a finding that is still open, the prompt of the next run does not hold it any more, because the job reads only its last review.

| File | What it is |
| --- | --- |
| `team-setup/.github/workflows/claude-review.yml` | The pipeline file of the team: one job with one command of Claude Code. In the repository of the team it sits in `.github/workflows/`; here it is an example, and no pipeline runs it |
| `team-setup/ci/review_job.py` | The helper of the job, standard library only: the command, the two prompts, the check of the schema, the review to post, and the findings of the last review read back from the pull request |
| `team-setup/ci/review-finding.schema.json` | The schema of a finding: file, line, severity, issue, suggested fix and status |
| `team-setup/REVIEW.md` | The instructions for a review, and for nothing else: what is important, what to always check, what not to report |
| `job.py` | Runs the command of the job the way the pipeline runs it, in a copy of `team-setup/` as a git repository |
| `pull_request/` | The two commits of the example pull request: a refund tool of the Ordering service |
| `scripted_run.py` | Three runs of the real Claude Code with the command of the job, without a model |
| `live_run.py` | Two runs with a real model: the first review, and the review after the second commit |

## Run it yourself

Set up the repository once, as the README in the root says. Then:

```text
git checkout s09-ci-review
python -m pip install -e ".[dev]"
python -m pytest tests/s09_ci_review -q
```

The tests pass without an API key, and they start no Claude Code. They check the command and the prompts of the job, the schema, the comments, the pipeline file, and the kept runs in `scripted/s09-ci-review/` and `live/s09-ci-review/`.

## The command of the job

```text
claude -p "$(cat prompt.txt)" \
  --output-format json \
  --json-schema "$(cat ci/review-finding.schema.json)" \
  --append-system-prompt-file REVIEW.md \
  --tools "Read,Grep,Glob" \
  --strict-mcp-config \
  --max-turns 10 \
  --max-budget-usd 2.00 \
  < pr.diff > review.json
```

The step before it writes the diff of the pull request to `pr.diff`, with `git diff "origin/<base branch>...HEAD"`, and stops the job when the diff is empty. Every step runs in `bash` with `-eo pipefail` (`defaults: run: shell: bash` in the pipeline file), so a command that fails stops the job: the review never runs on an empty input, and a failed run posts nothing.

- `-p` runs Claude Code without the interactive mode: it reads the prompt and the diff on standard input, prints the result and exits. Without it, the job waits for input.
- `--output-format json` prints one JSON object. With `--json-schema`, Claude Code checks the answer against the schema, and puts it in the field `structured_output`. A run that ends without a valid answer has no such field: the job checks it before it posts.
- `--append-system-prompt-file REVIEW.md` adds the review instructions of the team to the default system prompt. The managed Code Review of Anthropic reads `REVIEW.md` by itself; a job of your own passes it with this flag. The project context, the standards and the rules, comes from `CLAUDE.md` and `.claude/rules/`, which Claude Code loads as in any session. So the job does not use `--bare`, which would skip them.
- `--tools "Read,Grep,Glob"`: the review can read, and it has no tool to change a file or to run a command.
- `--strict-mcp-config` with no `--mcp-config`: no MCP server starts. Without it, `claude -p` starts the servers of `.mcp.json` with no question.
- `--max-turns` and `--max-budget-usd` let Claude Code itself stop a run that would go on or spend without bound. The budget is checked against an estimate, and a run can pass it a little: leave room.

## The steps of the job

1. **Check out** the pull request with its whole history (`fetch-depth: 0`): the diff needs the base branch.
2. **Take the rules of the review from the base branch:** `CLAUDE.md`, `REVIEW.md`, `.claude/` and `ci/`. So a pull request cannot change the rules, the settings or the helper of its own review. The managed Code Review also reads `REVIEW.md` from the base branch.
3. **Install Claude Code** with npm.
4. **Read the findings of the last review:** the reviews and the review comments of the pull request, with `gh api`. The helper takes the newest review that the job wrote (a review of a bot, with the hidden marker of the job), and the findings in its summary and in its inline comments. A comment of a person, or a marker that is not a valid finding, adds nothing.
5. **Review:** the command above, with the prompt of the first run, or of a later run with the findings of the last review.
6. **Post the review:** a new finding on a line of the diff is an inline comment; a finding that is still open, or on a line outside the diff, is a line of the summary. An inline comment of a review names a line of the diff of the pull request, so a finding on another line can only be in the summary.

## What the kept runs show

The scripted runs (`python -m eshopclaude.s09_ci_review.scripted_run`; no key, no model):

- **`findings_as_data`.** The request of Claude Code holds the tools Read, Grep and Glob, and the tool of the schema, and no tool that writes. The instructions of `REVIEW.md` and the `CLAUDE.md` of the team reached the model. The script first answers with a finding without a status: Claude Code sends it back as an error. Its second answer holds, and it is the `structured_output` of the result.
- **`turn_limit`.** The script reads the same file again and again. Claude Code stops the run at its limit, with the subtype `error_max_turns` and exit code 1, and the result has no findings.
- **`budget_limit`.** The stand-in reports many tokens for each answer. Claude Code stops the run with the subtype `error_max_budget_usd`, and the cost has passed the budget: the check comes after a request.

The live runs (`python -m eshopclaude.s09_ci_review.live_run`; an API key, a little money):

- **`first_review`.** The first commit adds a refund function. The model reviews the diff, and its findings are kept as they came.
- **`second_review`.** The second commit checks the refund against the payment, keeps a plain error, and logs the email of the customer. The script plays GitHub: the review of the first run comes back with its comments, and with a comment of a person that carries a marker of its own. The helper reads the findings of the first run back, without the one of the person, and the prompt holds each one. The kept file shows which findings came back as still open, which as new, and the review that the job would post: a still-open finding is not posted on its line again.

What a model finds is not planned: read the kept files. A later version of Claude Code can behave in another way: make the runs again, and compare.

## What this example does not do

- The pipeline file installs the newest version of Claude Code (`@latest`). In a real pipeline, pin the version, for example `@anthropic-ai/claude-code@2.1.355`, so that a new release cannot change the job.
- No pipeline ran the file `claude-review.yml`. The runs make the same command on a copy of `team-setup/`, with the diff of the example pull request.
- The job reads the findings of the last review back from the pull request: the first 100 reviews and the first 100 review comments. A longer pull request needs the next pages.
- The rules of the review come from the base branch, but a `CLAUDE.md` in a subfolder, and the pipeline file itself, come from the pull request. On the pull request that adds the job, the base branch has no `ci/` yet, and the job stops at step 2: review that pull request by hand. Protect `.github/`, `REVIEW.md` and `ci/` with code owners.
- The lines of a finding are lines of the merge commit that GitHub checks out. When the base branch changed the same file, a line can differ from the line of the pull request.
- On a pull request from a fork, GitHub passes no secret but `GITHUB_TOKEN` to the job, so the review cannot call the model there.
- The GitHub Action `claude-code-action` is the other way: it runs Claude Code in a workflow, and passes flags with `claude_args`. This example runs `claude -p` itself, so that every flag is in the file.

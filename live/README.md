# Live runs

A live run is one real call of a Claude model with the code of a lecture. Its output is kept here as it came, with its date, its model and its command. Nothing in this folder is typed by hand.

Compare: the tests of this repository use prepared responses, in `tests/`. A prepared response proves the code. Only a live run shows what a model did.

| Folder | Lecture | Command |
| --- | --- | --- |
| `s03-own-loop/` | Section 3: our own loop on the Messages API. It is on `main` only | `python -m eshopclaude.s03_agentic_loops.live_loop` |
| `s03-sdk-agent/` | Section 3: a first agent with the Agent SDK | `python -m eshopclaude.s03_agentic_loops.live_run` |
| `s04-coordinator/` | Section 4: a coordinator with two subagents | `python -m eshopclaude.s04_coordinators.live_run` |
| `s04-context-passing/` | Section 4: the prompt of a subagent, weak and full | `python -m eshopclaude.s04_coordinators.prompt_live_run` |
| `s05-hooks/` | Section 5: the refund gate and the hooks, with a wrong prompt and with a refund above the limit | `python -m eshopclaude.s05_workflow_control.live_run` |
| `s09-ci-review/` | Section 9: the review job, the first review and the review after a second commit | `python -m eshopclaude.s09_ci_review.live_run` |
| `s10-review-prompt/` | Section 10: one change, reviewed with a vague prompt and with a precise one | `python -m eshopclaude.s10_prompt_precision.live_run` |
| `s11-invoice-schema/` | Section 11: three supplier documents with a forced tool and with a strict tool, and the error of a model that refuses a forced tool | `python -m eshopclaude.s11_structured_output.live_run` |
| `s12-case-facts/` | Section 12: the last question of a long support conversation, without the case facts and with them | `python -m eshopclaude.s12_context_escalation.live_run` |
| `../labs/lab1/recorded/` | Lab 1: the support agent with escalation, eight runs | `python -m eshopclaude.lab1_support_agent.live_run` |
| `../labs/lab2/recorded/` | Lab 2: step 5, plan mode or direct execution, four runs | `python -m eshopclaude.lab2_team_setup.live_run` |
| `../labs/lab3/recorded/` | Lab 3: eight supplier documents in three steps, and one real batch of 100 documents | `python -m eshopclaude.lab3_invoice_pipeline.live_run` |

## Make a live run yourself

You do not need to: the kept runs are here. If you want to, you need an API key from the Claude Console. A live run is billed to that key.

Set the key in your terminal, for this terminal only, and start the run.

Windows (PowerShell):

```text
$env:ANTHROPIC_API_KEY = "your-api-key"
python -m eshopclaude.s03_agentic_loops.live_run
```

macOS and Linux:

```text
export ANTHROPIC_API_KEY=your-api-key
python -m eshopclaude.s03_agentic_loops.live_run
```

The run of our own loop needs one more package. Install it once: `python -m pip install -e ".[live]"`.

**To use another model,** set `ANTHROPIC_MODEL` in the same terminal, with the full name of the model, for example `claude-sonnet-5-6`. Claude Code and the Agent SDK read this variable, and so does our own loop: its default stands in `src/eshopclaude/settings.py`. A short name such as `opus` is an alias of Claude Code, so do not use it for our own loop.

Never write the key into a file of the repository. A new run writes over the kept files of its folder: use `git diff` to compare, and `git checkout live/` to get the kept runs back.
